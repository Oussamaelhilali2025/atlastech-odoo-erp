"""Migration 20.0.1.0.1 : page d'accueil unique et reliée à AtlasTech."""

import logging

from odoo import SUPERUSER_ID, api

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})

    # Supprime l'ancienne page générique « / » créée par la version 1.0.0.
    # La page spécifique au site reste la seule page d'accueil publiée.
    page_home = env.ref("atlas_website.page_home", raise_if_not_found=False)
    if page_home and not page_home.website_id:
        _logger.info("Suppression de la page d'accueil générique dupliquée %s.", page_home.id)
        page_home.unlink()

    view = env.ref("atlas_website.view_home", raise_if_not_found=False)
    if not view:
        return
    pages = env["website.page"].search(
        [("url", "=", "/"), ("website_id", "!=", False)]
    )
    for page in pages:
        if page.view_id != view:
            page.write({"view_id": view.id})
            _logger.info(
                "Page d'accueil %s reliée à la vue AtlasTech (%s).",
                page.id,
                view.id,
            )
