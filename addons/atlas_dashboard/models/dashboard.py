from datetime import datetime, time, timedelta

from dateutil.relativedelta import relativedelta

from odoo import api, fields, models
from odoo.exceptions import AccessError

MONTHS_FR = [
    "janv.",
    "févr.",
    "mars",
    "avr.",
    "mai",
    "juin",
    "juil.",
    "août",
    "sept.",
    "oct.",
    "nov.",
    "déc.",
]


class AtlasDashboard(models.TransientModel):
    _name = "atlas.dashboard"
    _description = "Tableau de bord AtlasTech Maintenance"

    date_from = fields.Date("Du")
    date_to = fields.Date("Au")

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _safe_search(self, model, domain, **kwargs):
        try:
            return self.env[model].search(domain, **kwargs)
        except AccessError:
            return self.env[model].browse()

    def _normalize_period(self, date_from, date_to):
        today = fields.Date.context_today(self)
        date_from = fields.Date.to_date(date_from) if date_from else today.replace(day=1)
        date_to = fields.Date.to_date(date_to) if date_to else today
        if date_from > date_to:
            date_from, date_to = date_to, date_from
        return date_from, date_to

    def _previous_period(self, date_from, date_to):
        days = (date_to - date_from).days + 1
        prev_to = date_from - timedelta(days=1)
        prev_from = prev_to - timedelta(days=days - 1)
        return prev_from, prev_to

    def _period_strings(self, date_from, date_to):
        start_dt = datetime.combine(date_from, time.min)
        end_dt = datetime.combine(date_to, time.max)
        return (
            fields.Date.to_string(date_from),
            fields.Date.to_string(date_to),
            fields.Datetime.to_string(start_dt),
            fields.Datetime.to_string(end_dt),
        )

    def _delta(self, current, previous):
        if not previous:
            return None
        return round((current - previous) / previous * 100.0, 1)

    def _sales_domain(self, date_from, date_to):
        date_from_str, date_to_str, start_dt, end_dt = self._period_strings(
            date_from, date_to
        )
        return [
            ("state", "in", ["sale", "done"]),
            ("date_order", ">=", start_dt),
            ("date_order", "<=", end_dt),
        ]

    def _purchase_domain(self, date_from, date_to):
        date_from_str, date_to_str, start_dt, end_dt = self._period_strings(
            date_from, date_to
        )
        return [
            ("state", "in", ["purchase", "done"]),
            ("date_approve", ">=", start_dt),
            ("date_approve", "<=", end_dt),
        ]

    def _invoice_domain(self, date_from, date_to):
        date_from_str, date_to_str, start_dt, end_dt = self._period_strings(
            date_from, date_to
        )
        return [
            ("move_type", "=", "out_invoice"),
            ("state", "=", "posted"),
            ("invoice_date", ">=", date_from_str),
            ("invoice_date", "<=", date_to_str),
        ]

    # ------------------------------------------------------------------
    # Data access
    # ------------------------------------------------------------------
    def _get_sales_orders(self, date_from, date_to):
        domain = self._sales_domain(date_from, date_to)
        domain.append(("currency_id", "=", self.env.company.currency_id.id))
        return self._safe_search("sale.order", domain, order="date_order desc")

    def _get_purchase_orders(self, date_from, date_to):
        domain = self._purchase_domain(date_from, date_to)
        domain.append(("currency_id", "=", self.env.company.currency_id.id))
        return self._safe_search("purchase.order", domain, order="date_approve desc")

    def _get_invoices(self, date_from, date_to):
        domain = self._invoice_domain(date_from, date_to)
        domain.append(("currency_id", "=", self.env.company.currency_id.id))
        return self._safe_search("account.move", domain, order="invoice_date desc")

    def _get_sales_lines(self, orders):
        if not orders:
            return self.env["sale.order.line"].browse()
        return self._safe_search(
            "sale.order.line",
            [
                ("order_id", "in", orders.ids),
                ("display_type", "=", False),
                ("product_id", "!=", False),
            ],
        )

    def _get_purchase_lines(self, orders):
        if not orders:
            return self.env["purchase.order.line"].browse()
        return self._safe_search(
            "purchase.order.line",
            [
                ("order_id", "in", orders.ids),
                ("display_type", "=", False),
                ("product_id", "!=", False),
            ],
        )

    # ------------------------------------------------------------------
    # KPI computations
    # ------------------------------------------------------------------
    def _compute_sales_kpis(self, date_from, date_to):
        orders = self._get_sales_orders(date_from, date_to)
        revenue = sum(orders.mapped("amount_untaxed"))
        count = len(orders)
        partner_ids = list(set(orders.mapped("partner_id").ids))
        return {
            "orders": orders,
            "revenue": revenue,
            "count": count,
            "average": revenue / count if count else 0.0,
            "partner_ids": partner_ids,
        }

    def _compute_purchase_kpis(self, date_from, date_to):
        orders = self._get_purchase_orders(date_from, date_to)
        total = sum(orders.mapped("amount_untaxed"))
        return {
            "orders": orders,
            "total": total,
            "count": len(orders),
        }

    def _compute_invoice_kpis(self, date_from, date_to):
        invoices = self._get_invoices(date_from, date_to)
        total = sum(invoices.mapped("amount_untaxed"))
        return {
            "invoices": invoices,
            "total": total,
            "count": len(invoices),
        }

    def _compute_new_clients(self, date_from, date_to):
        date_from_str, date_to_str, start_dt, end_dt = self._period_strings(
            date_from, date_to
        )
        partners = self._safe_search(
            "res.partner",
            [
                ("customer_rank", ">", 0),
                ("create_date", ">=", start_dt),
                ("create_date", "<=", end_dt),
            ],
        )
        return len(partners)

    def _compute_intervention_kpis(self, date_from, date_to):
        date_from_str, date_to_str, start_dt, end_dt = self._period_strings(
            date_from, date_to
        )
        period_interventions = self._safe_search(
            "atlas.intervention",
            [
                ("request_date", ">=", start_dt),
                ("request_date", "<=", end_dt),
            ],
        )
        open_interventions = self._safe_search(
            "atlas.intervention",
            [("state", "in", ["draft", "planned", "in_progress"])],
        )
        now_str = fields.Datetime.to_string(fields.Datetime.now())
        late_interventions = open_interventions.filtered(
            lambda i: i.planned_date and fields.Datetime.to_string(i.planned_date) < now_str
        )
        done = period_interventions.filtered(lambda i: i.state == "done")
        countable = period_interventions.filtered(lambda i: i.state != "cancelled")
        closure_rate = (len(done) / len(countable) * 100.0) if countable else 0.0
        durations = [i.duration_hours for i in done if i.duration_hours]
        avg_delay = sum(durations) / len(durations) if durations else 0.0
        state_labels = dict(
            self.env["atlas.intervention"]._fields["state"].selection
        )
        state_counts = {key: 0 for key in state_labels}
        for intervention in period_interventions:
            state_counts[intervention.state] = (
                state_counts.get(intervention.state, 0) + 1
            )
        labels = []
        values = []
        for key, label in state_labels.items():
            if state_counts.get(key):
                labels.append(label)
                values.append(state_counts[key])
        return {
            "period_interventions": period_interventions,
            "open": len(open_interventions),
            "late": len(late_interventions),
            "done": len(done),
            "closure_rate": round(closure_rate, 1),
            "avg_delay": round(avg_delay, 1),
            "by_state": {"labels": labels, "values": values},
        }

    # ------------------------------------------------------------------
    # Charts and rankings
    # ------------------------------------------------------------------
    def _month_series(self, date_from, date_to, sales_orders, purchase_orders):
        series_start = date_from.replace(day=1)
        series_end = date_to.replace(day=1)
        months_count = (
            (series_end.year - series_start.year) * 12
            + (series_end.month - series_start.month)
            + 1
        )
        if months_count > 12:
            series_start = series_end - relativedelta(months=11)
        months = []
        current = series_start
        while current <= series_end:
            months.append((current.year, current.month))
            current = current + relativedelta(months=1)
        sales_map = {key: 0.0 for key in months}
        purchase_map = {key: 0.0 for key in months}
        for order in sales_orders:
            key = (order.date_order.year, order.date_order.month)
            if key in sales_map:
                sales_map[key] += order.amount_untaxed
        for order in purchase_orders:
            if not order.date_approve:
                continue
            key = (order.date_approve.year, order.date_approve.month)
            if key in purchase_map:
                purchase_map[key] += order.amount_untaxed
        return {
            "labels": [
                f"{MONTHS_FR[month - 1]} {str(year)[2:]}" for year, month in months
            ],
            "sales": [round(sales_map[key], 2) for key in months],
            "purchases": [round(purchase_map[key], 2) for key in months],
        }

    def _category_breakdown(self, sales_lines):
        categories = {}
        for line in sales_lines:
            category = line.product_id.categ_id.name or "Sans catégorie"
            categories[category] = (
                categories.get(category, 0.0) + line.price_subtotal
            )
        ordered = sorted(categories.items(), key=lambda item: item[1], reverse=True)
        if len(ordered) > 6:
            top = ordered[:5]
            other = sum(value for _label, value in ordered[5:])
            ordered = top + [("Autres", other)]
        return {
            "labels": [label for label, _value in ordered],
            "values": [round(value, 2) for _label, value in ordered],
        }

    def _top_products(self, sales_lines):
        products = {}
        for line in sales_lines:
            product = line.product_id
            key = product.id
            if key not in products:
                products[key] = {
                    "id": key,
                    "name": product.display_name,
                    "category": product.categ_id.name or "",
                    "qty": 0.0,
                    "amount": 0.0,
                }
            products[key]["qty"] += line.product_uom_qty
            products[key]["amount"] += line.price_subtotal
        result = sorted(
            products.values(), key=lambda item: item["amount"], reverse=True
        )[:5]
        for item in result:
            item["qty"] = round(item["qty"], 2)
            item["amount"] = round(item["amount"], 2)
        return result

    def _top_clients(self, sales_orders):
        clients = {}
        for order in sales_orders:
            partner = order.partner_id
            key = partner.id
            if key not in clients:
                clients[key] = {
                    "id": key,
                    "name": partner.display_name,
                    "orders": 0,
                    "amount": 0.0,
                }
            clients[key]["orders"] += 1
            clients[key]["amount"] += order.amount_untaxed
        result = sorted(
            clients.values(), key=lambda item: item["amount"], reverse=True
        )[:5]
        for item in result:
            item["amount"] = round(item["amount"], 2)
        return result

    def _top_suppliers(self, purchase_orders):
        suppliers = {}
        for order in purchase_orders:
            partner = order.partner_id
            key = partner.id
            if key not in suppliers:
                suppliers[key] = {
                    "id": key,
                    "name": partner.display_name,
                    "orders": 0,
                    "amount": 0.0,
                }
            suppliers[key]["orders"] += 1
            suppliers[key]["amount"] += order.amount_untaxed
        result = sorted(
            suppliers.values(), key=lambda item: item["amount"], reverse=True
        )[:5]
        for item in result:
            item["amount"] = round(item["amount"], 2)
        return result

    def _recent_orders(self, sales_orders):
        orders = sales_orders.sorted(key=lambda order: order.date_order, reverse=True)[:5]
        state_labels = {
            "draft": "Devis",
            "sent": "Devis envoyé",
            "sale": "Confirmée",
            "done": "Verrouillée",
            "cancel": "Annulée",
        }
        return [
            {
                "id": order.id,
                "name": order.name,
                "partner": order.partner_id.display_name,
                "date": fields.Datetime.to_string(order.date_order),
                "amount": round(order.amount_untaxed, 2),
                "state": order.state,
                "state_label": state_labels.get(order.state, order.state),
            }
            for order in orders
        ]

    def _recent_interventions(self):
        interventions = self._safe_search(
            "atlas.intervention", [], order="request_date desc", limit=5
        )
        state_labels = dict(
            self.env["atlas.intervention"]._fields["state"].selection
        )
        priority_labels = dict(
            self.env["atlas.intervention"]._fields["priority"].selection
        )
        return [
            {
                "id": intervention.id,
                "reference": intervention.reference,
                "name": intervention.name,
                "equipment": intervention.equipment_id.name,
                "partner": intervention.partner_id.display_name,
                "technician": intervention.technician_id.name or "Non affecté",
                "planned_date": fields.Datetime.to_string(intervention.planned_date)
                if intervention.planned_date
                else False,
                "state": intervention.state,
                "state_label": state_labels.get(intervention.state, intervention.state),
                "priority": intervention.priority,
                "priority_label": priority_labels.get(
                    intervention.priority, intervention.priority
                ),
            }
            for intervention in interventions
        ]

    # ------------------------------------------------------------------
    # Alerts
    # ------------------------------------------------------------------
    def _build_alerts(self):
        alerts = []
        today = fields.Date.context_today(self)
        today_str = fields.Date.to_string(today)
        now_str = fields.Datetime.to_string(fields.Datetime.now())

        # 1. Stock sous seuil
        orderpoints = self._safe_search(
            "stock.warehouse.orderpoint",
            [("trigger", "=", "auto")],
            limit=200,
        )
        orderpoints = orderpoints.filtered(
            lambda op: op.qty_to_order > 0 or op.qty_on_hand < op.product_min_qty
        ).sorted(
            key=lambda op: max(op.qty_to_order, op.product_min_qty - op.qty_on_hand),
            reverse=True,
        )[:20]
        products = orderpoints.product_id
        if products:
            details = [
                f"{product.display_name} ({product.qty_available:.0f} en stock)"
                for product in products[:3]
            ]
            alerts.append(
                {
                    "key": "stock",
                    "title": "Produits sous seuil",
                    "detail": ", ".join(details)
                    + ("…" if len(products) > 3 else ""),
                    "count": len(products),
                    "icon": "inventory_2",
                    "color": "warning",
                    "model": "product.product",
                    "domain": [["id", "in", products.ids]],
                }
            )

        # 2. Réceptions en attente
        pickings = self._safe_search(
            "stock.picking",
            [
                ("picking_type_id.code", "=", "incoming"),
                ("state", "in", ["confirmed", "assigned", "waiting"]),
            ],
            order="scheduled_date asc",
            limit=20,
        )
        if pickings:
            details = [
                f"{picking.name} — {picking.partner_id.name or 'Fournisseur'} "
                f"({picking.scheduled_date.strftime('%d/%m') if picking.scheduled_date else '—'})"
                for picking in pickings[:3]
            ]
            alerts.append(
                {
                    "key": "incoming",
                    "title": "Réceptions en attente",
                    "detail": ", ".join(details)
                    + ("…" if len(pickings) > 3 else ""),
                    "count": len(pickings),
                    "icon": "local_shipping",
                    "color": "info",
                    "model": "stock.picking",
                    "domain": [["id", "in", pickings.ids]],
                }
            )

        # 3. Interventions en retard
        late = self._safe_search(
            "atlas.intervention",
            [
                ("state", "in", ["draft", "planned", "in_progress"]),
                ("planned_date", "<", now_str),
            ],
            order="planned_date asc",
            limit=20,
        )
        if late:
            details = [
                f"{intervention.reference} — {intervention.equipment_id.name}"
                for intervention in late[:3]
            ]
            alerts.append(
                {
                    "key": "late_interventions",
                    "title": "Interventions en retard",
                    "detail": ", ".join(details)
                    + ("…" if len(late) > 3 else ""),
                    "count": len(late),
                    "icon": "warning",
                    "color": "danger",
                    "model": "atlas.intervention",
                    "domain": [["id", "in", late.ids]],
                }
            )

        # 4. Opportunités à relancer
        leads = self._safe_search(
            "crm.lead",
            [
                ("type", "=", "opportunity"),
                ("active", "=", True),
                ("probability", "<", 100),
                ("date_deadline", "!=", False),
                ("date_deadline", "<", today_str),
            ],
            order="date_deadline asc",
            limit=20,
        )
        if leads:
            details = [
                f"{lead.name} ({lead.expected_revenue:.0f} MAD)" for lead in leads[:3]
            ]
            alerts.append(
                {
                    "key": "leads",
                    "title": "Opportunités à relancer",
                    "detail": ", ".join(details)
                    + ("…" if len(leads) > 3 else ""),
                    "count": len(leads),
                    "icon": "assignment",
                    "color": "primary",
                    "model": "crm.lead",
                    "domain": [["id", "in", leads.ids]],
                }
            )

        # 5. Contrats de maintenance expirant sous 30 jours
        future_str = fields.Date.to_string(today + timedelta(days=30))
        contracts = self._safe_search(
            "sale.order",
            [
                ("is_maintenance_contract", "=", True),
                ("state", "in", ["sale", "done"]),
                ("contract_end", ">=", today_str),
                ("contract_end", "<=", future_str),
            ],
            order="contract_end asc",
            limit=20,
        )
        if contracts:
            details = [
                f"{order.name} — {order.partner_id.name} "
                f"({order.contract_end.strftime('%d/%m/%Y')})"
                for order in contracts[:3]
            ]
            alerts.append(
                {
                    "key": "contracts",
                    "title": "Contrats expirant sous 30 jours",
                    "detail": ", ".join(details)
                    + ("…" if len(contracts) > 3 else ""),
                    "count": len(contracts),
                    "icon": "edit_square",
                    "color": "warning",
                    "model": "sale.order",
                    "domain": [["id", "in", contracts.ids]],
                }
            )

        return alerts

    # ------------------------------------------------------------------
    # Public RPC
    # ------------------------------------------------------------------
    @api.model
    def get_dashboard_data(self, date_from=None, date_to=None):
        company = self.env.company
        date_from, date_to = self._normalize_period(date_from, date_to)
        prev_from, prev_to = self._previous_period(date_from, date_to)
        date_from_str, date_to_str, start_dt, end_dt = self._period_strings(
            date_from, date_to
        )

        current_sales = self._compute_sales_kpis(date_from, date_to)
        previous_sales = self._compute_sales_kpis(prev_from, prev_to)
        current_purchases = self._compute_purchase_kpis(date_from, date_to)
        previous_purchases = self._compute_purchase_kpis(prev_from, prev_to)
        current_invoices = self._compute_invoice_kpis(date_from, date_to)
        previous_invoices = self._compute_invoice_kpis(prev_from, prev_to)
        new_clients = self._compute_new_clients(date_from, date_to)
        interventions = self._compute_intervention_kpis(date_from, date_to)

        sales_lines = self._get_sales_lines(current_sales["orders"])
        category_breakdown = self._category_breakdown(sales_lines)
        top_products = self._top_products(sales_lines)
        top_clients = self._top_clients(current_sales["orders"])
        top_suppliers = self._top_suppliers(current_purchases["orders"])
        month_series = self._month_series(
            date_from,
            date_to,
            current_sales["orders"],
            current_purchases["orders"],
        )

        active_clients = len(current_sales["partner_ids"])
        partner_domain = (
            [["id", "in", current_sales["partner_ids"]]]
            if current_sales["partner_ids"]
            else [["id", "=", 0]]
        )

        kpis = [
            {
                "key": "revenue",
                "label": "Chiffre d'affaires",
                "value": round(current_sales["revenue"], 2),
                "type": "money",
                "delta": self._delta(
                    current_sales["revenue"], previous_sales["revenue"]
                ),
                "hint": "Commandes confirmées HT",
                "icon": "area_chart",
                "color": "primary",
                "model": "sale.order",
                "domain": self._sales_domain(date_from, date_to),
            },
            {
                "key": "orders",
                "label": "Commandes",
                "value": current_sales["count"],
                "type": "integer",
                "delta": self._delta(
                    current_sales["count"], previous_sales["count"]
                ),
                "hint": "Commandes confirmées sur la période",
                "icon": "shopping_cart",
                "color": "success",
                "model": "sale.order",
                "domain": self._sales_domain(date_from, date_to),
            },
            {
                "key": "average",
                "label": "Panier moyen",
                "value": round(current_sales["average"], 2),
                "type": "money",
                "delta": self._delta(
                    current_sales["average"], previous_sales["average"]
                ),
                "hint": "CA moyen par commande",
                "icon": "calculate",
                "color": "info",
                "model": "sale.order",
                "domain": self._sales_domain(date_from, date_to),
            },
            {
                "key": "purchases",
                "label": "Achats",
                "value": round(current_purchases["total"], 2),
                "type": "money",
                "delta": self._delta(
                    current_purchases["total"], previous_purchases["total"]
                ),
                "hint": "Bons de commande confirmés HT",
                "icon": "local_shipping",
                "color": "warning",
                "model": "purchase.order",
                "domain": self._purchase_domain(date_from, date_to),
            },
            {
                "key": "clients",
                "label": "Clients actifs",
                "value": active_clients,
                "type": "integer",
                "delta": self._delta(
                    active_clients, len(previous_sales["partner_ids"])
                ),
                "hint": f"{new_clients} nouveau(x) client(s) sur la période",
                "icon": "business",
                "color": "primary",
                "model": "res.partner",
                "domain": partner_domain,
            },
            {
                "key": "invoiced",
                "label": "Facturé",
                "value": round(current_invoices["total"], 2),
                "type": "money",
                "delta": self._delta(
                    current_invoices["total"], previous_invoices["total"]
                ),
                "hint": "Factures validées HT",
                "icon": "payments",
                "color": "success",
                "model": "account.move",
                "domain": self._invoice_domain(date_from, date_to),
            },
            {
                "key": "open_interventions",
                "label": "Interventions ouvertes",
                "value": interventions["open"],
                "type": "integer",
                "delta": None,
                "hint": f"{interventions['late']} en retard",
                "icon": "build",
                "color": "danger",
                "model": "atlas.intervention",
                "domain": [["state", "in", ["draft", "planned", "in_progress"]]],
            },
            {
                "key": "closure_rate",
                "label": "Taux de clôture",
                "value": interventions["closure_rate"],
                "type": "percent",
                "delta": None,
                "hint": "Interventions de la période",
                "icon": "check_circle",
                "color": "success",
                "model": "atlas.intervention",
                "domain": [
                    ["request_date", ">=", start_dt],
                    ["request_date", "<=", end_dt],
                ],
            },
        ]

        return {
            "company": {
                "name": company.name,
                "currency": company.currency_id.name,
                "currency_symbol": company.currency_id.symbol,
            },
            "period": {
                "date_from": date_from_str,
                "date_to": date_to_str,
                "label": f"{date_from.strftime('%d/%m/%Y')} — {date_to.strftime('%d/%m/%Y')}",
            },
            "generated_at": fields.Datetime.now().strftime("%d/%m/%Y %H:%M"),
            "kpis": kpis,
            "sales_by_month": month_series,
            "sales_by_category": category_breakdown,
            "interventions_by_state": interventions["by_state"],
            "interventions": {
                "open": interventions["open"],
                "late": interventions["late"],
                "done": interventions["done"],
                "closure_rate": interventions["closure_rate"],
                "avg_delay": interventions["avg_delay"],
            },
            "top_products": top_products,
            "top_clients": top_clients,
            "top_suppliers": top_suppliers,
            "alerts": self._build_alerts(),
            "recent_orders": self._recent_orders(current_sales["orders"]),
            "recent_interventions": self._recent_interventions(),
        }
