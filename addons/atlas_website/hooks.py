"""Hooks d'installation du site AtlasTech."""

import logging

from odoo.tools import file_open
from odoo.tools.binary import BinaryBytes

_logger = logging.getLogger(__name__)


def apply_branding(env):
    """Applique le logo et nettoie le menu par défaut du site."""

    with file_open("atlas_website/static/src/img/atlastech_logo.png", "rb") as logo_file:
        logo = BinaryBytes(logo_file.read())

    company = env.ref("base.main_company", raise_if_not_found=False)
    if company:
        company.write({"logo": logo})
        _logger.info("Logo AtlasTech appliqué à la société.")

    website = env["website"].search([], limit=1)
    if website:
        website.write({"logo": logo})
        _logger.info("Logo AtlasTech appliqué au site %s.", website.name)
        home_menus = env["website.menu"].search(
            [("website_id", "=", website.id), ("name", "=", "Home")]
        )
        if home_menus:
            home_menus.unlink()
            _logger.info("Menu « Home » par défaut supprimé.")


def apply_language(env):
    """Active le français et en fait la langue par défaut du site.

    Le contenu du site est rédigé en français ; sans cette étape, Odoo
    servirait les pages avec l'attribut ``lang="en-US"`` et les libellés
    standards en anglais.
    """

    lang = env["res.lang"]._activate_and_install_lang("fr_FR")
    if not lang:
        _logger.warning("Langue fr_FR introuvable.")
        return

    website = env["website"].search([], limit=1)
    if website:
        website.write({
            "language_ids": [(4, lang.id)],
            "default_lang_id": lang.id,
            "auto_redirect_lang": False,
        })
        _logger.info("Langue par défaut du site : %s.", lang.name)


def post_init_hook(env):
    """Relie la page d'accueil officielle du site à la vue AtlasTech.

    Le module ``website`` crée une page ``website.page`` spécifique au site
    pour l'URL « / ». Cette page est prioritaire sur toute page générique et
    doit donc pointer vers notre vue pour afficher le contenu AtlasTech.
    """

    apply_branding(env)
    apply_language(env)

    view = env.ref("atlas_website.view_home", raise_if_not_found=False)
    if not view:
        _logger.warning("Vue atlas_website.view_home introuvable.")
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
