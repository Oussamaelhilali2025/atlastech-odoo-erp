from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class SaleOrder(models.Model):
    _inherit = "sale.order"

    equipment_id = fields.Many2one(
        "atlas.equipment",
        "Équipement concerné",
        domain="[('partner_id', '=', partner_id)]",
        tracking=True,
        help="Équipement client faisant l'objet de la prestation de maintenance.",
    )
    maintenance_type = fields.Selection(
        [
            ("preventive", "Maintenance préventive"),
            ("corrective", "Maintenance corrective"),
            ("installation", "Installation"),
            ("audit", "Audit technique"),
        ],
        string="Type de maintenance",
        tracking=True,
    )
    is_maintenance_contract = fields.Boolean(
        "Contrat de maintenance", tracking=True
    )
    contract_start = fields.Date("Début du contrat", tracking=True)
    contract_end = fields.Date("Fin du contrat", tracking=True)
    intervention_ids = fields.One2many(
        "atlas.intervention", "sale_order_id", "Interventions"
    )
    intervention_count = fields.Integer(
        "Nb interventions", compute="_compute_intervention_count"
    )

    @api.depends("intervention_ids")
    def _compute_intervention_count(self):
        for order in self:
            order.intervention_count = len(order.intervention_ids)

    @api.constrains("contract_start", "contract_end")
    def _check_contract_dates(self):
        for order in self:
            if (
                order.contract_start
                and order.contract_end
                and order.contract_end < order.contract_start
            ):
                raise ValidationError(
                    "La date de fin du contrat ne peut pas être antérieure "
                    "à sa date de début."
                )

    @api.constrains("is_maintenance_contract", "equipment_id")
    def _check_contract_equipment(self):
        for order in self:
            if order.is_maintenance_contract and not order.equipment_id:
                raise ValidationError(
                    "Un contrat de maintenance doit être associé à un "
                    "équipement client."
                )

    def action_create_intervention(self):
        self.ensure_one()
        if not self.equipment_id:
            raise UserError(
                "Veuillez sélectionner l'équipement concerné par "
                "l'intervention."
            )
        if self.state not in ("sale", "done"):
            raise UserError(
                "La commande doit être confirmée avant de créer une "
                "intervention."
            )
        existing = self.intervention_ids.filtered(
            lambda i: i.state not in ("cancelled",)
        )
        if existing:
            intervention = existing[0]
        else:
            intervention = self.env["atlas.intervention"].create(
                {
                    "name": f"{self.name} — {self.equipment_id.name}",
                    "equipment_id": self.equipment_id.id,
                    "requester_name": self.partner_id.name,
                    "intervention_type": self.maintenance_type or "corrective",
                    "description": (
                        f"Intervention générée depuis la commande {self.name}."
                    ),
                    "sale_order_id": self.id,
                    "priority": "1",
                }
            )
        return {
            "type": "ir.actions.act_window",
            "name": "Intervention de maintenance",
            "res_model": "atlas.intervention",
            "res_id": intervention.id,
            "view_mode": "form",
            "target": "current",
        }

    def action_view_interventions(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": f"Interventions — {self.name}",
            "res_model": "atlas.intervention",
            "view_mode": "list,form,calendar",
            "domain": [("sale_order_id", "=", self.id)],
            "context": {
                "default_sale_order_id": self.id,
                "default_equipment_id": self.equipment_id.id,
            },
        }
