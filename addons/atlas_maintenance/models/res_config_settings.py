from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    company_currency_id = fields.Many2one(related="company_id.currency_id")
    atlas_slogan = fields.Char(
        related="company_id.atlas_slogan", readonly=False
    )
    atlas_activity = fields.Char(
        related="company_id.atlas_activity", readonly=False
    )
    atlas_hourly_rate = fields.Monetary(
        related="company_id.atlas_hourly_rate",
        readonly=False,
        currency_field="company_currency_id",
    )
    atlas_ice = fields.Char(related="company_id.atlas_ice", readonly=False)
    atlas_rc = fields.Char(related="company_id.atlas_rc", readonly=False)
    atlas_if = fields.Char(related="company_id.atlas_if", readonly=False)
    atlas_cnss = fields.Char(related="company_id.atlas_cnss", readonly=False)
