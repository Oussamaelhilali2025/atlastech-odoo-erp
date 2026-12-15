from odoo import models
from odoo.http import request


class IrHttp(models.AbstractModel):
    _inherit = "ir.http"

    @classmethod
    def _match(cls, path):
        """Ouvre la page d'accueil en français aux nouveaux visiteurs.

        Odoo 20 choisit la langue à partir de l'en-tête ``Accept-Language`` du
        navigateur avant d'appliquer la langue par défaut du site. Pour un
        visiteur francophone comme pour la démonstration, on force le français
        sur la page d'accueil tant qu'aucun choix de langue n'a été enregistré
        dans le cookie ``frontend_lang``.
        """

        if (
            path == "/"
            and request.httprequest.method == "GET"
            and not request.cookies.get("frontend_lang")
        ):
            request.update_context(lang="fr_FR")
        return super()._match(path)
