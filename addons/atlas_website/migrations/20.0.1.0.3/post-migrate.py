"""Applique la charte et la langue française au site existant."""

from odoo import SUPERUSER_ID, api

from odoo.addons.atlas_website.hooks import apply_branding, apply_language


def migrate(cr, version):
    if not version:
        return
    env = api.Environment(cr, SUPERUSER_ID, {})
    apply_branding(env)
    apply_language(env)
