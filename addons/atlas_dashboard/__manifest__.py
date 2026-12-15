{
    "name": "AtlasTech — Tableau de bord",
    "version": "20.0.1.0.1",
    "summary": "Tableau de bord décisionnel AtlasTech Maintenance",
    "description": """
Tableau de bord décisionnel
===========================

Client action OWL qui exploite les données réelles d'Odoo :
- KPI ventes, achats, clients, facturation et maintenance ;
- graphiques ventes/achats par mois, CA par catégorie et interventions ;
- classements produits, clients et fournisseurs ;
- alertes stock, réceptions, interventions en retard, opportunités et contrats ;
- filtres par période et accès aux documents sources.

Les montants sont exprimés HT et dans la devise de la société.
""",
    "author": "Oussama EL HILALI",
    "website": "https://www.atlastech.ma",
    "category": "Productivity/Dashboard",
    "license": "LGPL-3",
    "depends": [
        "atlas_maintenance",
        "atlas_sale_extension",
        "sale_management",
        "purchase",
        "stock",
        "crm",
        "account",
    ],
    "data": [
        "security/ir.access.csv",
        "views/dashboard_views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "atlas_dashboard/static/lib/chart.umd.js",
            "atlas_dashboard/static/src/scss/dashboard.scss",
            "atlas_dashboard/static/src/xml/dashboard.xml",
            "atlas_dashboard/static/src/js/dashboard.js",
        ],
    },
    "installable": True,
    "application": False,
}
