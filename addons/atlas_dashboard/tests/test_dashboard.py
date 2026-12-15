from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestAtlasDashboard(TransactionCase):
    """Vérifie la structure et la cohérence des données du tableau de bord."""

    def test_01_dashboard_payload_structure(self):
        data = self.env["atlas.dashboard"].get_dashboard_data()

        self.assertGreaterEqual(
            len(data["kpis"]), 4, "Le tableau de bord doit exposer au moins 4 KPI."
        )
        keys = {kpi["key"] for kpi in data["kpis"]}
        self.assertTrue(
            {"revenue", "orders", "purchases", "open_interventions"} <= keys,
            "Les KPI ventes, achats et interventions doivent être présents.",
        )
        for kpi in data["kpis"]:
            self.assertIn("label", kpi)
            self.assertIn("value", kpi)
            self.assertIn("domain", kpi)

        self.assertIn("labels", data["sales_by_month"])
        self.assertIn("sales", data["sales_by_month"])
        self.assertIn("purchases", data["sales_by_month"])
        self.assertIn("values", data["sales_by_category"])
        self.assertIn("labels", data["interventions_by_state"])
        self.assertIn("values", data["interventions_by_state"])
        self.assertIn("alerts", data)
        self.assertIn("top_clients", data)
        self.assertIn("top_products", data)
        self.assertEqual(data["company"]["currency"], "MAD")

    def test_02_dashboard_period_filter(self):
        data = self.env["atlas.dashboard"].get_dashboard_data(
            "2026-01-01", "2026-12-31"
        )
        self.assertEqual(data["period"]["date_from"], "2026-01-01")
        self.assertEqual(data["period"]["date_to"], "2026-12-31")
        self.assertIsInstance(data["sales_by_month"]["labels"], list)
        self.assertIsInstance(data["sales_by_month"]["sales"], list)
        self.assertEqual(
            len(data["sales_by_month"]["labels"]),
            len(data["sales_by_month"]["sales"]),
        )

    def test_03_dashboard_reflects_new_sale_order(self):
        before = self.env["atlas.dashboard"].get_dashboard_data(
            "2026-01-01", "2026-12-31"
        )
        before_kpis = {kpi["key"]: kpi["value"] for kpi in before["kpis"]}

        partner = self.env["res.partner"].create(
            {"name": "Client KPI Test", "customer_rank": 1}
        )
        service = self.env["product.product"].create(
            {"name": "Service KPI Test", "type": "service", "list_price": 2500.0}
        )
        order = self.env["sale.order"].create(
            {
                "partner_id": partner.id,
                "date_order": "2026-06-15 10:00:00",
                "order_line": [
                    (
                        0,
                        0,
                        {
                            "product_id": service.id,
                            "product_uom_qty": 1,
                            "price_unit": 2500.0,
                        },
                    )
                ],
            }
        )
        order.action_confirm()
        order.write({"date_order": "2026-06-15 10:00:00"})

        after = self.env["atlas.dashboard"].get_dashboard_data(
            "2026-01-01", "2026-12-31"
        )
        after_kpis = {kpi["key"]: kpi["value"] for kpi in after["kpis"]}
        self.assertEqual(after_kpis["orders"], before_kpis["orders"] + 1)
        self.assertAlmostEqual(
            after_kpis["revenue"], before_kpis["revenue"] + 2500.0, places=2
        )
