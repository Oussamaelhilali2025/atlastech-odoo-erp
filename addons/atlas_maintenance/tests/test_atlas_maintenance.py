from datetime import timedelta

from odoo import fields
from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestAtlasMaintenance(TransactionCase):
    """Tests fonctionnels du module métier AtlasTech Maintenance."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create(
            {
                "name": "Client Test — Froid Industriel",
                "customer_rank": 1,
            }
        )
        cls.technician = cls.env["res.users"].create(
            {
                "name": "Technicien Test Atlas",
                "login": "technicien_test_atlas",
                "email": "technicien.test@atlastech.ma",
                "group_ids": [(6, 0, [cls.env.ref("base.group_user").id])],
            }
        )
        cls.part = cls.env["product.product"].create(
            {
                "name": "Filtre test Atlas",
                "type": "consu",
                "is_storable": True,
                "standard_price": 120.0,
                "list_price": 220.0,
            }
        )
        cls.service = cls.env["product.product"].create(
            {
                "name": "Contrat de maintenance test",
                "type": "service",
                "list_price": 18000.0,
            }
        )
        cls.stock_location = cls.env.ref("stock.stock_location_stock")
        cls.env["stock.quant"]._update_available_quantity(
            cls.part, cls.stock_location, 20
        )
        cls.equipment = cls.env["atlas.equipment"].create(
            {
                "name": "Chambre froide test",
                "partner_id": cls.partner.id,
                "serial_number": "TEST-CF-001",
            }
        )

    def _create_intervention(self, **values):
        defaults = {
            "name": "Intervention test",
            "equipment_id": self.equipment.id,
            "technician_id": self.technician.id,
            "intervention_type": "corrective",
            "request_date": fields.Datetime.now() - timedelta(hours=3),
            "planned_date": fields.Datetime.now() - timedelta(hours=2),
        }
        defaults.update(values)
        return self.env["atlas.intervention"].create(defaults)

    # ------------------------------------------------------------------
    # 1. Équipements
    # ------------------------------------------------------------------
    def test_01_equipment_reference_and_warranty(self):
        self.assertTrue(
            self.equipment.code.startswith("EQP/"),
            "La référence doit être générée par la séquence EQP/.",
        )
        self.assertEqual(self.equipment.state, "installed")

        with self.assertRaises(ValidationError):
            self.env["atlas.equipment"].create(
                {
                    "name": "Équipement invalide",
                    "partner_id": self.partner.id,
                    "installation_date": fields.Date.today(),
                    "warranty_end_date": fields.Date.today()
                    - timedelta(days=5),
                }
            )

    # ------------------------------------------------------------------
    # 2. Cycle de vie complet d'une intervention
    # ------------------------------------------------------------------
    def test_02_intervention_workflow_and_parts(self):
        intervention = self._create_intervention()
        intervention.write(
            {
                "line_ids": [
                    (0, 0, {"product_id": self.part.id, "quantity": 3})
                ]
            }
        )

        intervention.action_plan()
        self.assertEqual(intervention.state, "planned")

        intervention.action_start()
        self.assertEqual(intervention.state, "in_progress")

        intervention.write(
            {
                "diagnosis": "Filtre colmaté, perte de charge anormale.",
                "resolution": "Remplacement du filtre et contrôle des pressions.",
                "end_date": fields.Datetime.now(),
            }
        )
        intervention.action_done()

        self.assertEqual(intervention.state, "done")
        self.assertTrue(intervention.parts_consumed)
        self.assertAlmostEqual(intervention.parts_total, 360.0, places=2)
        self.assertGreater(intervention.total_cost, 0.0)
        self.assertEqual(intervention.equipment_id.state, "installed")

    # ------------------------------------------------------------------
    # 3. Blocage si le stock est insuffisant
    # ------------------------------------------------------------------
    def test_03_intervention_blocks_on_insufficient_stock(self):
        intervention = self._create_intervention(
            name="Intervention stock insuffisant"
        )
        intervention.write(
            {
                "line_ids": [
                    (0, 0, {"product_id": self.part.id, "quantity": 1000})
                ]
            }
        )
        intervention.action_plan()
        intervention.action_start()
        intervention.write(
            {
                "diagnosis": "Test de disponibilité.",
                "resolution": "Test de disponibilité.",
                "end_date": fields.Datetime.now(),
            }
        )

        with self.assertRaises(UserError):
            intervention.action_done()

        self.assertEqual(intervention.state, "in_progress")
        self.assertFalse(intervention.parts_consumed)

    # ------------------------------------------------------------------
    # 4. Contrainte : technicien obligatoire
    # ------------------------------------------------------------------
    def test_04_intervention_requires_technician(self):
        with self.assertRaises(ValidationError):
            self.env["atlas.intervention"].create(
                {
                    "name": "Intervention sans technicien",
                    "equipment_id": self.equipment.id,
                    "state": "planned",
                }
            )

    # ------------------------------------------------------------------
    # 5. Personnalisation de la vente : contrat + intervention
    # ------------------------------------------------------------------
    def test_05_sale_order_creates_intervention(self):
        order = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "equipment_id": self.equipment.id,
                "maintenance_type": "preventive",
                "is_maintenance_contract": True,
                "contract_start": fields.Date.today(),
                "contract_end": fields.Date.today() + timedelta(days=365),
                "order_line": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.service.id,
                            "product_uom_qty": 1,
                            "price_unit": 18000.0,
                        },
                    )
                ],
            }
        )
        order.action_confirm()
        self.assertEqual(order.state, "sale")

        action = order.action_create_intervention()
        intervention = self.env["atlas.intervention"].browse(
            action["res_id"]
        )
        self.assertEqual(intervention.sale_order_id, order)
        self.assertEqual(intervention.equipment_id, self.equipment)
        self.assertEqual(order.intervention_count, 1)

    # ------------------------------------------------------------------
    # 6. Contrainte : contrat sans équipement interdit
    # ------------------------------------------------------------------
    def test_06_contract_requires_equipment(self):
        with self.assertRaises(ValidationError):
            self.env["sale.order"].create(
                {
                    "partner_id": self.partner.id,
                    "is_maintenance_contract": True,
                }
            )

    # ------------------------------------------------------------------
    # 7. Sécurité : un technicien ne voit que ses interventions et
    #    les interventions non affectées
    # ------------------------------------------------------------------
    def test_07_technician_access_restriction(self):
        tech_group = self.env.ref("atlas_maintenance.group_atlas_technician")
        stock_user = self.env.ref("stock.group_stock_user")
        tech_a = self.env["res.users"].create(
            {
                "name": "Tech A Test",
                "login": "tech_a_test",
                "email": "tech.a@atlastech.ma",
                "group_ids": [(6, 0, [tech_group.id, stock_user.id])],
            }
        )
        tech_b = self.env["res.users"].create(
            {
                "name": "Tech B Test",
                "login": "tech_b_test",
                "email": "tech.b@atlastech.ma",
                "group_ids": [(6, 0, [tech_group.id, stock_user.id])],
            }
        )
        own_int = self._create_intervention(
            name="Intervention Tech A", technician_id=tech_a.id
        )
        other_int = self._create_intervention(
            name="Intervention Tech B", technician_id=tech_b.id
        )
        unassigned_int = self._create_intervention(
            name="Intervention non affectée", technician_id=False
        )

        visible_a = self.env["atlas.intervention"].with_user(tech_a).search(
            [("id", "in", [own_int.id, other_int.id, unassigned_int.id])]
        )
        self.assertIn(own_int, visible_a)
        self.assertIn(unassigned_int, visible_a)
        self.assertNotIn(other_int, visible_a)
