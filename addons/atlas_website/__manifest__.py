{
    "name": "AtlasTech — Site Web",
    "version": "20.0.1.0.4",
    "summary": "Site vitrine et demandes d'intervention en ligne",
    "description": """
Site web AtlasTech Maintenance
==============================

Site vitrine professionnel adossé à Odoo :

- pages Accueil, À propos, Services, Contact et Demande d'intervention ;
- formulaire de contact avec notification par e-mail ;
- formulaire de demande d'intervention qui crée un client, un équipement
  et une intervention en brouillon dans le module de maintenance ;
- charte graphique industrielle (marine / orange), responsive ;
- menus de navigation et référencement de base.
""",
    "author": "Oussama EL HILALI",
    "website": "https://www.atlastech.ma",
    "category": "Website/Website",
    "license": "LGPL-3",
    "depends": [
        "website",
        "atlas_maintenance",
    ],
    "data": [
        "views/website_pages.xml",
        "views/website_menus.xml",
        "views/website_branding.xml",
    ],
    "assets": {
        "web.assets_frontend": [
            "atlas_website/static/src/scss/atlas_website.scss",
        ],
    },
    "application": False,
    "installable": True,
    "post_init_hook": "post_init_hook",
}
