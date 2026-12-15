{
    "name": "AtlasTech — Extension Ventes",
    "version": "20.0.1.0.0",
    "summary": "Personnalisation de l'application Ventes pour AtlasTech Maintenance",
    "description": """
Extension de l'application Ventes
=================================

Ajoute à la commande client :
- l'équipement concerné et le type de maintenance ;
- la notion de contrat de maintenance avec période de validité ;
- les interventions liées et un bouton de création d'intervention ;
- des filtres, regroupements et colonnes de liste ;
- une section dédiée sur le devis PDF.
""",
    "author": "Oussama EL HILALI",
    "website": "https://www.atlastech.ma",
    "category": "Sales/Sales",
    "license": "LGPL-3",
    "depends": ["atlas_maintenance", "sale_management"],
    "data": [
        "views/sale_order_views.xml",
        "report/sale_report_templates.xml",
    ],
    "installable": True,
    "application": False,
}
