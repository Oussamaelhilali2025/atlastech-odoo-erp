from odoo import api, fields, models
from odoo.exceptions import ValidationError


class AtlasEquipment(models.Model):
    _name = "atlas.equipment"
    _description = "Équipement client"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "name, id"

    name = fields.Char("Désignation", required=True, tracking=True)
    code = fields.Char(
        "Référence",
        required=True,
        copy=False,
        tracking=True,
        default=lambda self: self.env["ir.sequence"].next_by_code("atlas.equipment")
        or "EQP-NEW",
    )
    partner_id = fields.Many2one(
        "res.partner",
        "Client",
        required=True,
        tracking=True,
        ondelete="restrict",
        domain=[("customer_rank", ">", 0)],
    )
    product_id = fields.Many2one(
        "product.product",
        "Modèle / produit",
        tracking=True,
        domain=[("type", "in", ["product", "consu"])],
    )
    serial_number = fields.Char("N° de série", tracking=True)
    installation_date = fields.Date("Date d'installation", tracking=True)
    warranty_end_date = fields.Date("Fin de garantie", tracking=True)
    location = fields.Char(
        "Localisation",
        tracking=True,
        help="Bâtiment, atelier, étage ou zone où se trouve l'équipement.",
    )
    state = fields.Selection(
        [
            ("installed", "Installé"),
            ("maintenance", "En maintenance"),
            ("out_of_service", "Hors service"),
            ("retired", "Retiré"),
        ],
        string="État",
        default="installed",
        required=True,
        tracking=True,
    )
    intervention_ids = fields.One2many(
        "atlas.intervention", "equipment_id", "Interventions"
    )
    intervention_count = fields.Integer(
        "Nb interventions", compute="_compute_intervention_stats", store=True
    )
    open_intervention_count = fields.Integer(
        "Interventions ouvertes",
        compute="_compute_intervention_stats",
        store=True,
    )
    last_intervention_date = fields.Date(
        "Dernière intervention",
        compute="_compute_intervention_stats",
        store=True,
    )
    notes = fields.Text("Notes techniques")
    active = fields.Boolean(default=True)
    company_id = fields.Many2one(
        "res.company", default=lambda self: self.env.company, required=True
    )
    currency_id = fields.Many2one(related="company_id.currency_id")

    _code_uniq = models.Constraint(
        "UNIQUE(code)",
        "La référence de l'équipement doit être unique.",
    )

    @api.depends("name", "code")
    def _compute_display_name(self):
        for equipment in self:
            equipment.display_name = (
                f"[{equipment.code}] {equipment.name}"
                if equipment.code
                else equipment.name
            )

    @api.depends(
        "intervention_ids",
        "intervention_ids.state",
        "intervention_ids.start_date",
    )
    def _compute_intervention_stats(self):
        for equipment in self:
            interventions = equipment.intervention_ids
            equipment.intervention_count = len(interventions)
            equipment.open_intervention_count = len(
                interventions.filtered(
                    lambda i: i.state in ("draft", "planned", "in_progress")
                )
            )
            done_dates = interventions.filtered(
                lambda i: i.state == "done" and i.start_date
            ).mapped("start_date")
            equipment.last_intervention_date = (
                max(done_dates).date() if done_dates else False
            )

    @api.constrains("installation_date", "warranty_end_date")
    def _check_warranty_dates(self):
        for equipment in self:
            if (
                equipment.installation_date
                and equipment.warranty_end_date
                and equipment.warranty_end_date < equipment.installation_date
            ):
                raise ValidationError(
                    "La date de fin de garantie ne peut pas être antérieure "
                    "à la date d'installation."
                )

    def action_view_interventions(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": f"Interventions — {self.display_name}",
            "res_model": "atlas.intervention",
            "view_mode": "list,form,calendar",
            "domain": [("equipment_id", "=", self.id)],
            "context": {
                "default_equipment_id": self.id,
                "default_partner_id": self.partner_id.id,
            },
        }

    def action_set_installed(self):
        self.write({"state": "installed"})

    def action_set_maintenance(self):
        self.write({"state": "maintenance"})

    def action_set_out_of_service(self):
        self.write({"state": "out_of_service"})
