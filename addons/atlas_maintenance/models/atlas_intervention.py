from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class AtlasIntervention(models.Model):
    _name = "atlas.intervention"
    _description = "Intervention de maintenance"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "request_date desc, id desc"

    name = fields.Char("Objet", required=True, tracking=True)
    reference = fields.Char(
        "Référence",
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: self.env["ir.sequence"].next_by_code(
            "atlas.intervention"
        )
        or "INT-NEW",
    )
    equipment_id = fields.Many2one(
        "atlas.equipment",
        "Équipement",
        required=True,
        tracking=True,
        ondelete="restrict",
    )
    partner_id = fields.Many2one(
        "res.partner",
        "Client",
        related="equipment_id.partner_id",
        store=True,
        readonly=True,
    )
    requester_name = fields.Char("Demandeur")
    request_date = fields.Datetime(
        "Date de la demande", default=fields.Datetime.now, required=True, tracking=True
    )
    planned_date = fields.Datetime("Date planifiée", tracking=True)
    start_date = fields.Datetime("Début réel", tracking=True)
    end_date = fields.Datetime("Fin réelle", tracking=True)
    technician_id = fields.Many2one(
        "res.users",
        "Technicien",
        tracking=True,
        domain=[("share", "=", False)],
    )
    priority = fields.Selection(
        [
            ("0", "Basse"),
            ("1", "Normale"),
            ("2", "Haute"),
            ("3", "Urgente"),
        ],
        string="Priorité",
        default="1",
        required=True,
        tracking=True,
    )
    intervention_type = fields.Selection(
        [
            ("preventive", "Maintenance préventive"),
            ("corrective", "Maintenance corrective"),
            ("installation", "Installation"),
            ("audit", "Audit technique"),
        ],
        string="Type d'intervention",
        default="corrective",
        required=True,
        tracking=True,
    )
    description = fields.Text("Description du besoin")
    diagnosis = fields.Text("Diagnostic")
    resolution = fields.Text("Travaux réalisés / résolution")
    state = fields.Selection(
        [
            ("draft", "Brouillon"),
            ("planned", "Planifiée"),
            ("in_progress", "En cours"),
            ("done", "Terminée"),
            ("cancelled", "Annulée"),
        ],
        string="État",
        default="draft",
        required=True,
        tracking=True,
    )
    line_ids = fields.One2many(
        "atlas.intervention.line", "intervention_id", "Pièces utilisées"
    )
    hourly_rate = fields.Monetary(
        "Taux horaire (MAD)",
        currency_field="currency_id",
        default=lambda self: self.env.company.atlas_hourly_rate or 250.0,
    )
    duration_hours = fields.Float(
        "Durée (heures)", compute="_compute_duration_hours", store=True
    )
    parts_total = fields.Monetary(
        "Coût des pièces",
        compute="_compute_costs",
        store=True,
        currency_field="currency_id",
    )
    labor_cost = fields.Monetary(
        "Main-d'œuvre",
        compute="_compute_costs",
        store=True,
        currency_field="currency_id",
    )
    total_cost = fields.Monetary(
        "Coût total",
        compute="_compute_costs",
        store=True,
        currency_field="currency_id",
    )
    parts_consumed = fields.Boolean("Pièces consommées", copy=False, readonly=True)
    sale_order_id = fields.Many2one(
        "sale.order", "Commande de vente", ondelete="set null", tracking=True
    )
    company_id = fields.Many2one(
        "res.company", default=lambda self: self.env.company, required=True
    )
    currency_id = fields.Many2one(related="company_id.currency_id")

    @api.depends("name", "reference")
    def _compute_display_name(self):
        for intervention in self:
            intervention.display_name = (
                f"[{intervention.reference}] {intervention.name}"
                if intervention.reference
                else intervention.name
            )

    @api.depends("start_date", "end_date")
    def _compute_duration_hours(self):
        for intervention in self:
            if intervention.start_date and intervention.end_date:
                delta = intervention.end_date - intervention.start_date
                intervention.duration_hours = delta.total_seconds() / 3600.0
            else:
                intervention.duration_hours = 0.0

    @api.depends("line_ids.subtotal", "duration_hours", "hourly_rate")
    def _compute_costs(self):
        for intervention in self:
            parts = sum(intervention.line_ids.mapped("subtotal"))
            intervention.parts_total = parts
            intervention.labor_cost = intervention.duration_hours * intervention.hourly_rate
            intervention.total_cost = intervention.parts_total + intervention.labor_cost

    @api.constrains("start_date", "end_date")
    def _check_dates(self):
        for intervention in self:
            if (
                intervention.start_date
                and intervention.end_date
                and intervention.end_date < intervention.start_date
            ):
                raise ValidationError(
                    "La date de fin ne peut pas être antérieure à la date de début."
                )

    @api.constrains("request_date", "planned_date")
    def _check_planned_date(self):
        for intervention in self:
            if (
                intervention.request_date
                and intervention.planned_date
                and intervention.planned_date < intervention.request_date
            ):
                raise ValidationError(
                    "La date planifiée ne peut pas être antérieure à la date "
                    "de la demande."
                )

    @api.constrains("state", "technician_id")
    def _check_technician_required(self):
        for intervention in self:
            if (
                intervention.state in ("planned", "in_progress", "done")
                and not intervention.technician_id
            ):
                raise ValidationError(
                    "Un technicien est obligatoire dès que l'intervention est "
                    "planifiée, en cours ou terminée."
                )

    @api.constrains("state", "diagnosis", "resolution")
    def _check_closure_fields(self):
        for intervention in self:
            if intervention.state == "done" and (
                not intervention.diagnosis or not intervention.resolution
            ):
                raise ValidationError(
                    "Une intervention terminée doit contenir un diagnostic et "
                    "une résolution."
                )

    def action_plan(self):
        for intervention in self:
            if intervention.state != "draft":
                raise UserError(
                    "Seule une intervention en brouillon peut être planifiée."
                )
            if not intervention.technician_id:
                raise UserError(
                    "Veuillez affecter un technicien avant de planifier "
                    "l'intervention."
                )
            if not intervention.planned_date:
                raise UserError(
                    "Veuillez renseigner la date planifiée avant de planifier "
                    "l'intervention."
                )
            if intervention.planned_date < intervention.request_date:
                raise UserError(
                    "La date planifiée ne peut pas être antérieure à la date "
                    "de la demande."
                )
            intervention.state = "planned"
        return True

    def action_start(self):
        for intervention in self:
            if intervention.state != "planned":
                raise UserError(
                    "Seule une intervention planifiée peut être démarrée."
                )
            if not intervention.technician_id:
                raise UserError(
                    "Un technicien doit être affecté avant le démarrage."
                )
            if not intervention.start_date:
                intervention.start_date = fields.Datetime.now()
            intervention.state = "in_progress"
        return True

    def action_done(self):
        for intervention in self:
            if intervention.state != "in_progress":
                raise UserError(
                    "Seule une intervention en cours peut être clôturée."
                )
            missing = []
            if not intervention.technician_id:
                missing.append("technicien")
            if not intervention.diagnosis:
                missing.append("diagnostic")
            if not intervention.resolution:
                missing.append("résolution")
            if not intervention.start_date:
                missing.append("date de début")
            if missing:
                raise UserError(
                    "Clôture impossible : champs obligatoires manquants (%s)."
                    % ", ".join(missing)
                )
            if not intervention.end_date:
                intervention.end_date = fields.Datetime.now()
            if intervention.end_date < intervention.start_date:
                raise UserError(
                    "La date de fin ne peut pas être antérieure à la date de début."
                )
            intervention._check_parts_availability()
            intervention._consume_parts()
            intervention.state = "done"
            intervention.equipment_id.state = "installed"
        return True

    def action_cancel(self):
        for intervention in self:
            if intervention.state == "done":
                raise UserError(
                    "Une intervention terminée ne peut pas être annulée."
                )
            intervention.state = "cancelled"
        return True

    def action_reset(self):
        for intervention in self:
            if intervention.state == "done" and intervention.parts_consumed:
                raise UserError(
                    "Impossible de réouvrir une intervention dont les pièces "
                    "ont déjà été consommées."
                )
            intervention.state = "draft"
        return True

    def _check_parts_availability(self):
        self.ensure_one()
        for line in self.line_ids:
            product = line.product_id
            if not product.is_storable:
                raise UserError(
                    "La pièce « %s » n'est pas un produit stockable."
                    % product.display_name
                )
            if product.qty_available < line.quantity:
                raise UserError(
                    "Stock insuffisant pour « %s » : disponible %.2f, "
                    "demandé %.2f."
                    % (product.display_name, product.qty_available, line.quantity)
                )

    def _consume_parts(self):
        self.ensure_one()
        if self.parts_consumed or not self.line_ids:
            return
        stock_location = self.env.ref(
            "stock.stock_location_stock", raise_if_not_found=False
        )
        customer_location = self.env.ref(
            "stock.stock_location_customers", raise_if_not_found=False
        )
        if not stock_location or not customer_location:
            raise UserError(
                "Les emplacements de stock par défaut sont introuvables."
            )
        for line in self.line_ids:
            move = self.env["stock.move"].create(
                {
                    "product_id": line.product_id.id,
                    "product_uom_qty": line.quantity,
                    "location_id": stock_location.id,
                    "location_dest_id": customer_location.id,
                    "origin": self.reference,
                    "company_id": self.company_id.id,
                }
            )
            move._action_confirm()
            move._action_assign()
            move.quantity = line.quantity
            move.picked = True
            move._action_done()
        self.parts_consumed = True

    def action_view_sale_order(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": "Commande de vente",
            "res_model": "sale.order",
            "res_id": self.sale_order_id.id,
            "view_mode": "form",
        }

    def action_print_report(self):
        self.ensure_one()
        return self.env.ref(
            "atlas_maintenance.action_report_intervention"
        ).report_action(self)

    def unlink(self):
        for intervention in self:
            if intervention.state not in ("draft", "cancelled"):
                raise UserError(
                    "Seules les interventions en brouillon ou annulées peuvent "
                    "être supprimées."
                )
        return super().unlink()
