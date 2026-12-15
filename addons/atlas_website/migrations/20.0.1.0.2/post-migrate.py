"""Applique la charte AtlasTech au site existant (logo, en-tête, pied de page)."""

from odoo import SUPERUSER_ID, api

from odoo.addons.atlas_website.hooks import apply_branding


def migrate(cr, version):
    if not version:
        return
    env = api.Environment(cr, SUPERUSER_ID, {})
    apply_branding(env)
