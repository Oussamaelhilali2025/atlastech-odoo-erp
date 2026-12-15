from odoo.tests import HttpCase, tagged


@tagged("post_install", "-at_install")
class TestAtlasWebsite(HttpCase):
    """Tests HTTP des pages publiques et des formulaires du site."""

    def setUp(self):
        super().setUp()
        self.authenticate("admin", "admin")

    def test_01_public_pages(self):
        for url in (
            "/",
            "/a-propos",
            "/services",
            "/contact",
            "/demande-intervention",
        ):
            response = self.url_open(url)
            self.assertEqual(
                response.status_code,
                200,
                f"La page {url} doit répondre en 200 (reçu {response.status_code}).",
            )
            self.assertIn("AtlasTech", response.text)

    def test_02_contact_form_validation(self):
        response = self.url_open(
            "/contact/submit",
            data={
                "csrf_token": self.csrf_token(),
                "name": "",
                "email": "adresse-invalide",
                "message": "",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("Veuillez indiquer votre nom", response.text)
        self.assertIn("adresse e-mail valide", response.text)

    def test_03_intervention_request_creates_intervention(self):
        before = self.env["atlas.intervention"].search_count([])
        response = self.url_open(
            "/demande-intervention/submit",
            data={
                "csrf_token": self.csrf_token(),
                "name": "Client Test Site Web",
                "email": "client.siteweb@example.com",
                "phone": "+212 600 00 00 00",
                "company": "Société Test Site Web",
                "equipment": "Chambre froide de test",
                "brand": "FrigoTest",
                "serial_number": "WEB-TEST-001",
                "location": "Entrepôt test",
                "intervention_type": "corrective",
                "priority": "2",
                "description": "Panne de froid constatée ce matin.",
            },
            allow_redirects=False,
        )
        self.assertIn(response.status_code, (302, 303))
        after = self.env["atlas.intervention"].search_count([])
        self.assertEqual(
            after,
            before + 1,
            "La demande web doit créer une intervention AtlasTech.",
        )
