from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    atlas_slogan = fields.Char(
        "Slogan",
        default="L'expertise industrielle au service de votre continuité.",
    )
    atlas_activity = fields.Char(
        "Secteur d'activité",
        default="Maintenance industrielle et froid",
    )
    atlas_hourly_rate = fields.Monetary(
        "Taux horaire main-d'œuvre",
        currency_field="currency_id",
        default=250.0,
        help="Taux utilisé par défaut pour valoriser la main-d'œuvre des interventions.",
    )
    atlas_ice = fields.Char("ICE")
    atlas_rc = fields.Char("RC")
    atlas_if = fields.Char("IF")
    atlas_cnss = fields.Char("CNSS")
    atlas_address_note = fields.Char("Complément d'adresse")
