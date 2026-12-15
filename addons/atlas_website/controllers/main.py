import logging
import re

from odoo import http
from odoo.http import request

_logger = logging.getLogger(__name__)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PRIORITIES = {"0", "1", "2", "3"}
INTERVENTION_TYPES = {"preventive", "corrective", "installation", "audit"}


def _clean(value, limit=2000):
    return (value or "").strip()[:limit]


class AtlasWebsite(http.Controller):
    """Formulaires publics du site AtlasTech Maintenance."""

    @http.route(
        ["/contact"],
        type="http",
        auth="public",
        website=True,
        methods=["GET"],
        csrf=False,
    )
    def contact_page(self, **kwargs):
        return request.render(
            "atlas_website.view_contact",
            {
                "errors": [],
                "values": {},
                "success": kwargs.get("success"),
            },
        )

    @http.route(
        ["/demande-intervention"],
        type="http",
        auth="public",
        website=True,
        methods=["GET"],
        csrf=False,
    )
    def intervention_page(self, **kwargs):
        return request.render(
            "atlas_website.view_intervention",
            {
                "errors": [],
                "values": {},
                "success": kwargs.get("success"),
                "reference": kwargs.get("ref"),
            },
        )

    # ------------------------------------------------------------------
    # Contact
    # ------------------------------------------------------------------
    @http.route(
        "/contact/submit",
        type="http",
        auth="public",
        website=True,
        methods=["POST"],
        csrf=True,
    )
    def contact_submit(self, **post):
        values = {key: _clean(value) for key, value in post.items()}
        errors = []
        if not values.get("name"):
            errors.append("Veuillez indiquer votre nom.")
        if not values.get("email") or not EMAIL_RE.match(values["email"]):
            errors.append("Veuillez indiquer une adresse e-mail valide.")
        if not values.get("message"):
            errors.append("Veuillez décrire votre demande.")

        if errors:
            return request.render(
                "atlas_website.view_contact",
                {"errors": errors, "values": values, "success": None},
            )

        company = request.env.company
        subject = values.get("subject") or "Message depuis le site web"
        body = """
            <h3>Nouveau message depuis le site web</h3>
            <p><strong>Nom :</strong> %s<br/>
               <strong>E-mail :</strong> %s<br/>
               <strong>Téléphone :</strong> %s<br/>
               <strong>Société :</strong> %s<br/>
               <strong>Sujet :</strong> %s</p>
            <p><strong>Message :</strong><br/>%s</p>
        """ % (
            values.get("name", ""),
            values.get("email", ""),
            values.get("phone", "—"),
            values.get("company", "—"),
            subject,
            values.get("message", "").replace("\n", "<br/>"),
        )
        try:
            request.env["mail.mail"].sudo().create(
                {
                    "subject": f"[Site web] {subject} — {values['name']}",
                    "email_from": values["email"],
                    "email_to": company.email or "contact@atlastech.ma",
                    "body_html": body,
                }
            ).send()
        except Exception:  # pragma: no cover - dépend de la configuration mail
            _logger.exception("Impossible d'envoyer la notification de contact.")

        return request.redirect("/contact?success=1#form")

    # ------------------------------------------------------------------
    # Demande d'intervention
    # ------------------------------------------------------------------
    @http.route(
        "/demande-intervention/submit",
        type="http",
        auth="public",
        website=True,
        methods=["POST"],
        csrf=True,
    )
    def intervention_submit(self, **post):
        values = {key: _clean(value) for key, value in post.items()}
        errors = []
        if not values.get("name"):
            errors.append("Veuillez indiquer le nom du contact.")
        if not values.get("email") or not EMAIL_RE.match(values["email"]):
            errors.append("Veuillez indiquer une adresse e-mail valide.")
        if not values.get("phone"):
            errors.append("Veuillez indiquer un numéro de téléphone.")
        if not values.get("equipment"):
            errors.append("Veuillez préciser l'équipement concerné.")
        if not values.get("description"):
            errors.append("Veuillez décrire la panne ou le besoin.")

        if errors:
            return request.render(
                "atlas_website.view_intervention",
                {"errors": errors, "values": values, "success": None, "reference": None},
            )

        partner = self._find_or_create_partner(values)
        equipment = self._find_or_create_equipment(values, partner)

        intervention_type = values.get("intervention_type") or "corrective"
        if intervention_type not in INTERVENTION_TYPES:
            intervention_type = "corrective"
        priority = values.get("priority") or "1"
        if priority not in PRIORITIES:
            priority = "1"

        description = (
            "Demande reçue via le site web.\n\n"
            f"Contact : {values.get('name')}\n"
            f"Téléphone : {values.get('phone')}\n"
            f"E-mail : {values.get('email')}\n"
            f"Société : {values.get('company') or '—'}\n\n"
            f"Besoin :\n{values.get('description')}"
        )
        intervention = (
            request.env["atlas.intervention"]
            .sudo()
            .create(
                {
                    "name": f"Demande web — {values.get('equipment')}",
                    "equipment_id": equipment.id,
                    "requester_name": values.get("name"),
                    "intervention_type": intervention_type,
                    "priority": priority,
                    "description": description,
                }
            )
        )
        return request.redirect(
            f"/demande-intervention?success=1&ref={intervention.reference}#form"
        )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _find_or_create_partner(self, values):
        partner_model = request.env["res.partner"].sudo()
        partner = partner_model.search(
            [("email", "=ilike", values["email"])], limit=1
        )
        if partner:
            updates = {}
            if values.get("phone") and not partner.phone:
                updates["phone"] = values["phone"]
            if updates:
                partner.write(updates)
            if not partner.customer_rank:
                partner.customer_rank = 1
            return partner

        company_name = values.get("company")
        if company_name:
            company = partner_model.search(
                [("name", "=ilike", company_name), ("is_company", "=", True)],
                limit=1,
            )
            if not company:
                company = partner_model.create(
                    {
                        "name": company_name,
                        "is_company": True,
                        "customer_rank": 1,
                    }
                )
            return partner_model.create(
                {
                    "name": values["name"],
                    "email": values["email"],
                    "phone": values["phone"],
                    "parent_id": company.id,
                    "type": "contact",
                    "customer_rank": 1,
                }
            )

        return partner_model.create(
            {
                "name": values["name"],
                "email": values["email"],
                "phone": values["phone"],
                "customer_rank": 1,
            }
        )

    def _find_or_create_equipment(self, values, partner):
        equipment_model = request.env["atlas.equipment"].sudo()
        serial = values.get("serial_number")
        equipment = equipment_model.browse()
        if serial:
            equipment = equipment_model.search(
                [("serial_number", "=ilike", serial)], limit=1
            )
        if equipment:
            if not equipment.partner_id:
                equipment.partner_id = partner
            return equipment
        label = values["equipment"]
        if values.get("brand") and values["brand"].lower() not in label.lower():
            label = f"{values['brand']} {label}"
        return equipment_model.create(
            {
                "name": label,
                "partner_id": partner.id,
                "serial_number": serial or False,
                "location": values.get("location") or False,
                "notes": (
                    f"Équipement déclaré via le site web par "
                    f"{values.get('name')} ({values.get('phone')})."
                ),
            }
        )
