{
    "name": "AtlasTech Maintenance",
    "version": "20.0.1.0.0",
    "summary": "Gestion des équipements et des interventions de maintenance",
    "description": """
AtlasTech Maintenance
=====================

Module métier développé pour AtlasTech Maintenance, entreprise fictive de
maintenance industrielle basée à Casablanca (Maroc).

Fonctionnalités :
- Gestion du parc d'équipements installés chez les clients ;
- Demandes et interventions de maintenance (préventive, corrective,
  installation, audit) ;
- Affectation des techniciens et suivi des états ;
- Consommation des pièces détachées avec contrôle du stock ;
- Calcul du coût de main-d'œuvre et du coût total ;
- Rapport d'intervention PDF ;
- Règles métier et droits d'accès par rôle.
""",
    "author": "Oussama EL HILALI",
    "website": "https://www.atlastech.ma",
    "category": "Services/Maintenance",
    "license": "LGPL-3",
    "depends": [
        "base",
        "mail",
        "contacts",
        "product",
        "stock",
        "sale_management",
    ],
    "data": [
        "security/atlas_security.xml",
        "security/ir.access.csv",
        "data/atlas_sequences.xml",
        "views/res_company_views.xml",
        "views/atlas_equipment_views.xml",
        "views/atlas_intervention_views.xml",
        "views/atlas_menus.xml",
        "report/intervention_report.xml",
        "report/intervention_templates.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "atlas_maintenance/static/src/scss/atlas_maintenance.scss",
        ],
    },
    "application": True,
    "installable": True,
}
