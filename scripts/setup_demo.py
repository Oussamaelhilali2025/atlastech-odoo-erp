"""Jeu de données de démonstration — AtlasTech Maintenance.

Le script doit être exécuté avec l'interpréteur Python de l'installation Odoo,
après installation des modules du projet, sur une base fraîche.

Variables d'environnement :
    ODOO_ROOT   Racine de l'installation Odoo, si le paquet `odoo` n'est pas
                déjà importable (ex. /opt/odoo).
    ODOO_CONF   Fichier de configuration Odoo
                (défaut : config/odoo.local.conf).
    ODOO_DB     Nom de la base de données (défaut : atlas_erp).

Exemples :
    python scripts/setup_demo.py

    # Docker
    docker compose exec -T odoo python /mnt/scripts/setup_demo.py
"""

import os
import sys
from datetime import datetime, time, timedelta

from dateutil.relativedelta import relativedelta

ODOO_ROOT = os.environ.get("ODOO_ROOT")
CONF = os.environ.get("ODOO_CONF")
if not CONF:
    CONF = (
        "/etc/odoo/odoo.conf"
        if os.path.exists("/etc/odoo/odoo.conf")
        else "config/odoo.local.conf"
    )
DB = os.environ.get("ODOO_DB", "atlas_erp")

if ODOO_ROOT:
    sys.path.insert(0, ODOO_ROOT)

import odoo  # noqa: E402
from odoo.cli import server as cli_server  # noqa: E402
from odoo.modules.registry import Registry  # noqa: E402
from odoo.service import server  # noqa: E402
from odoo.tools import config  # noqa: E402

config.parse_config(["-c", CONF, "-d", DB], setup_logging=True)
cli_server.report_configuration()
server.start(preload=[], stop=True)


def log(message):
    print(f"[DEMO] {message}", flush=True)


def today():
    return datetime.now().date()


def get_mad_pricelist(env):
    """Retourne (ou crée) le tarif de vente en dirhams de la société."""
    company = env.company
    pricelist = env["product.pricelist"].search(
        [("currency_id.name", "=", "MAD"), ("company_id", "=", company.id)],
        limit=1,
    )
    if not pricelist:
        currency = env["res.currency"].search([("name", "=", "MAD")], limit=1)
        pricelist = env["product.pricelist"].create(
            {
                "name": "Tarif AtlasTech (MAD)",
                "currency_id": currency.id,
                "company_id": company.id,
            }
        )
    return pricelist


def dt(days=0, months=0, hour=9, minute=0):
    base = datetime.now() + relativedelta(months=months) + timedelta(days=days)
    return base.replace(hour=hour, minute=minute, second=0, microsecond=0)


# ---------------------------------------------------------------------------
# Société et paramètres
# ---------------------------------------------------------------------------
def setup_company(env):
    company = env.ref("base.main_company")
    mad = (
        env["res.currency"]
        .with_context(active_test=False)
        .search([("name", "=", "MAD")], limit=1)
    )
    if not mad:
        raise RuntimeError("Devise MAD introuvable.")
    mad.active = True

    company.with_context(no_vat_validation=True).write(
        {
            "name": "AtlasTech Maintenance",
            "currency_id": mad.id,
            "country_id": env.ref("base.ma").id,
            "email": "contact@atlastech.ma",
            "phone": "+212 522 00 00 00",
            "website": "https://www.atlastech.ma",
            "street": "45, Boulevard Moulay Youssef",
            "street2": "Zone industrielle Sidi Bernoussi",
            "city": "Casablanca",
            "zip": "20250",
            "vat": "20250147",
            "atlas_slogan": "L'expertise industrielle au service de votre continuité.",
            "atlas_activity": "Maintenance industrielle et froid",
            "atlas_hourly_rate": 280.0,
            "atlas_ice": "002745891000047",
            "atlas_rc": "RC 458921",
            "atlas_if": "40215896",
            "atlas_cnss": "7845123",
        }
    )

    if not company.chart_template:
        log("Chargement du plan comptable marocain…")
        env["account.chart.template"].try_loading(
            "ma", company=company, install_demo=False
        )

    pricelist = get_mad_pricelist(env)
    env["ir.default"].set(
        "res.partner",
        "property_product_pricelist",
        pricelist.id,
        company_id=company.id,
    )
    log(f"Tarif de vente par défaut : {pricelist.name} ({pricelist.currency_id.name})")
    log(f"Société : {company.name} — devise {company.currency_id.name}")
    return company


def setup_admin(env, company):
    admin = env.ref("base.user_admin")
    admin.write(
        {
            "name": "Oussama EL HILALI",
            "login": "admin",
            "email": "o.elhilali@atlastech.ma",
            "password": "admin",
            "company_id": company.id,
            "company_ids": [(6, 0, [company.id])],
            "group_ids": [
                (4, env.ref("atlas_maintenance.group_atlas_manager").id),
            ],
        }
    )
    return admin


# ---------------------------------------------------------------------------
# Utilisateurs et rôles
# ---------------------------------------------------------------------------
def setup_users(env, company):
    def groups(*xmlids):
        return [(6, 0, [env.ref(xmlid).id for xmlid in xmlids])]

    base_user = "base.group_user"
    users = {}

    users["samira"] = env["res.users"].create(
        {
            "name": "Samira BENNANI",
            "login": "samira",
            "email": "s.bennani@atlastech.ma",
            "password": "atlas2026",
            "company_id": company.id,
            "company_ids": [(6, 0, [company.id])],
            "group_ids": groups(
                base_user,
                "sales_team.group_sale_manager",
                "atlas_maintenance.group_atlas_manager",
                "stock.group_stock_user",
                "account.group_account_invoice",
            ),
        }
    )
    users["youssef"] = env["res.users"].create(
        {
            "name": "Youssef EL AMRANI",
            "login": "youssef",
            "email": "y.elamrani@atlastech.ma",
            "password": "atlas2026",
            "company_id": company.id,
            "company_ids": [(6, 0, [company.id])],
            "group_ids": groups(
                base_user,
                "atlas_maintenance.group_atlas_technician",
                "stock.group_stock_user",
            ),
        }
    )
    users["karim"] = env["res.users"].create(
        {
            "name": "Karim IDRISSI",
            "login": "karim",
            "email": "k.idrissi@atlastech.ma",
            "password": "atlas2026",
            "company_id": company.id,
            "company_ids": [(6, 0, [company.id])],
            "group_ids": groups(
                base_user,
                "atlas_maintenance.group_atlas_technician",
                "stock.group_stock_user",
            ),
        }
    )
    users["nadia"] = env["res.users"].create(
        {
            "name": "Nadia FASSI",
            "login": "nadia",
            "email": "n.fassi@atlastech.ma",
            "password": "atlas2026",
            "company_id": company.id,
            "company_ids": [(6, 0, [company.id])],
            "group_ids": groups(
                base_user,
                "purchase.group_purchase_manager",
                "stock.group_stock_manager",
                "account.group_account_invoice",
                "atlas_maintenance.group_atlas_user",
            ),
        }
    )
    log("4 utilisateurs créés (samira, youssef, karim, nadia).")
    return users


# ---------------------------------------------------------------------------
# Contacts
# ---------------------------------------------------------------------------
def setup_partners(env):
    country = env.ref("base.ma")
    partners = {}

    def create_partner(key, name, ref, street, city, zip_code, phone, email,
                       is_company=True, customer=False, supplier=False, vat=None):
        partners[key] = env["res.partner"].with_context(no_vat_validation=True).create(
            {
                "name": name,
                "ref": ref,
                "is_company": is_company,
                "street": street,
                "city": city,
                "zip": zip_code,
                "country_id": country.id,
                "phone": phone,
                "email": email,
                "vat": vat,
                "customer_rank": 1 if customer else 0,
                "supplier_rank": 1 if supplier else 0,
                "property_product_pricelist": get_mad_pricelist(env).id,
            }
        )

    create_partner(
        "agro", "Agro Atlas SARL", "AT-CLI-01",
        "12, rue de la Laiterie, Sidi Bernoussi", "Casablanca", "20600",
        "+212 522 35 12 40", "contact@agro-atlas.ma",
        customer=True, vat="00198574",
    )
    create_partner(
        "logifroid", "LogiFroid Distribution", "AT-CLI-02",
        "Zone industrielle, lot 24", "Mohammedia", "28810",
        "+212 523 32 18 90", "achats@logifroid.ma",
        customer=True, vat="00214587",
    )
    create_partner(
        "anfa", "Hôtel Anfa Palace", "AT-CLI-03",
        "Boulevard de la Corniche", "Casablanca", "20180",
        "+212 522 79 45 00", "technique@anfapalace.ma",
        customer=True, vat="00145789",
    )
    create_partner(
        "medicare", "MédiCare Clinique", "AT-CLI-04",
        "18, avenue des Hôpitaux", "Casablanca", "20220",
        "+212 522 47 88 10", "maintenance@medicare.ma",
        customer=True, vat="00269874",
    )
    create_partner(
        "btp", "BTP Chaouia", "AT-CLI-05",
        "Route de Settat, km 12", "Berrechid", "26100",
        "+212 522 91 25 30", "parc@btp-chaouia.ma",
        customer=True, vat="00178459",
    )
    create_partner(
        "fresh", "Fresh Market Maroc", "AT-CLI-06",
        "32, boulevard Zerktouni", "Casablanca", "20100",
        "+212 522 27 65 40", "direction@freshmarket.ma",
        customer=True, vat="00256874",
    )

    create_partner(
        "froidparts", "Froid Parts Maroc", "AT-FOU-01",
        "Zone industrielle Ain Sebaa, lot 7", "Casablanca", "20250",
        "+212 522 66 42 10", "commercial@froidparts.ma",
        supplier=True, vat="00123654",
    )
    create_partner(
        "electro", "Electro Industrie SARL", "AT-FOU-02",
        "Rue Ibn Battouta, Hay Riad", "Rabat", "10100",
        "+212 537 56 78 20", "ventes@electro-industrie.ma",
        supplier=True, vat="00247895",
    )
    create_partner(
        "gaztech", "GazTech Maroc", "AT-FOU-03",
        "Route de Rabat, km 8", "Casablanca", "20270",
        "+212 522 58 96 30", "commandes@gaztech.ma",
        supplier=True, vat="00189632",
    )

    contacts = [
        ("agro", "Karim Bennis", "Responsable production", "k.bennis@agro-atlas.ma", "+212 661 22 33 44"),
        ("logifroid", "Salma Idrissi", "Responsable logistique", "s.idrissi@logifroid.ma", "+212 662 33 44 55"),
        ("anfa", "Mehdi Alaoui", "Directeur technique", "m.alaoui@anfapalace.ma", "+212 663 44 55 66"),
        ("medicare", "Dr. Leila Chraibi", "Directrice", "l.chraibi@medicare.ma", "+212 664 55 66 77"),
        ("btp", "Hassan Ouali", "Chef de parc", "h.ouali@btp-chaouia.ma", "+212 665 66 77 88"),
        ("fresh", "Imane Tazi", "Responsable magasin", "i.tazi@freshmarket.ma", "+212 666 77 88 99"),
    ]
    for key, name, function, email, phone in contacts:
        env["res.partner"].create(
            {
                "name": name,
                "parent_id": partners[key].id,
                "function": function,
                "email": email,
                "phone": phone,
                "type": "contact",
                "is_company": False,
            }
        )

    log("6 clients, 3 fournisseurs et 6 contacts créés.")
    return partners


# ---------------------------------------------------------------------------
# Produits et stock
# ---------------------------------------------------------------------------
def setup_products(env):
    categ_service = env["product.category"].create(
        {"name": "Prestations AtlasTech"}
    )
    categ_parts = env["product.category"].create(
        {"name": "Pièces détachées froid"}
    )

    products = {}

    def create_product(key, name, code, price, cost, categ, service=False,
                       purchase=False):
        template = env["product.template"].create(
            {
                "name": name,
                "default_code": code,
                "type": "service" if service else "consu",
                "is_storable": not service,
                "list_price": price,
                "standard_price": cost,
                "categ_id": categ.id,
                "sale_ok": True,
                "purchase_ok": purchase,
                "invoice_policy": "order",
            }
        )
        products[key] = template.product_variant_id

    create_product(
        "contrat_ess", "Contrat de maintenance Essentiel (annuel)", "SVC-CONTRAT-ESS",
        18000, 9000, categ_service, service=True,
    )
    create_product(
        "contrat_perf", "Contrat de maintenance Performance (annuel)", "SVC-CONTRAT-PERF",
        38400, 19000, categ_service, service=True,
    )
    create_product(
        "intervention", "Intervention corrective (forfait)", "SVC-INTERV",
        900, 450, categ_service, service=True,
    )
    create_product(
        "installation", "Installation et mise en service", "SVC-INSTALL",
        4500, 2200, categ_service, service=True,
    )
    create_product(
        "audit", "Audit technique du parc", "SVC-AUDIT",
        6500, 3000, categ_service, service=True,
    )
    create_product(
        "main_oeuvre", "Main-d'œuvre technicien (heure)", "SVC-MO",
        280, 140, categ_service, service=True,
    )
    create_product(
        "compresseur", "Compresseur frigorifique 5 CV", "PCE-COMP-5CV",
        6800, 4200, categ_parts, purchase=True,
    )
    create_product(
        "detendeur", "Détendeur thermostatique", "PCE-DET-TX",
        650, 380, categ_parts, purchase=True,
    )
    create_product(
        "filtre", "Filtre déshydrateur", "PCE-FILTRE",
        220, 120, categ_parts, purchase=True,
    )
    create_product(
        "gaz", "Gaz réfrigérant R404A (kg)", "PCE-GAZ-R404",
        320, 180, categ_parts, purchase=True,
    )
    create_product(
        "contacteur", "Contacteur 25A", "PCE-CONTACT",
        280, 150, categ_parts, purchase=True,
    )
    create_product(
        "sonde", "Sonde de température PT100", "PCE-SONDE",
        390, 220, categ_parts, purchase=True,
    )

    log(f"{len(products)} produits et services créés.")
    return products


def setup_stock(env, products):
    location = env.ref("stock.stock_location_stock")
    quantities = {
        "compresseur": 8,
        "detendeur": 25,
        "filtre": 4,
        "gaz": 40,
        "contacteur": 30,
        "sonde": 12,
    }
    for key, quantity in quantities.items():
        quant = (
            env["stock.quant"]
            .with_context(inventory_mode=True)
            .create(
                {
                    "product_id": products[key].id,
                    "location_id": location.id,
                    "inventory_quantity": quantity,
                }
            )
        )
        quant.action_apply_inventory()
    log("Stock initial enregistré.")


def setup_orderpoints(env, products):
    warehouse = env["stock.warehouse"].search(
        [("company_id", "=", env.company.id)], limit=1
    )
    env["stock.warehouse.orderpoint"].create(
        {
            "product_id": products["filtre"].id,
            "location_id": warehouse.lot_stock_id.id,
            "product_min_qty": 30,
            "product_max_qty": 60,
        }
    )
    env["stock.warehouse.orderpoint"].create(
        {
            "product_id": products["detendeur"].id,
            "location_id": warehouse.lot_stock_id.id,
            "product_min_qty": 15,
            "product_max_qty": 40,
        }
    )
    log("Règles de réapprovisionnement créées.")


# ---------------------------------------------------------------------------
# CRM et équipements
# ---------------------------------------------------------------------------
def setup_crm(env, partners, users):
    team = env["crm.team"].search([("company_id", "=", env.company.id)], limit=1)
    stages = {
        "new": env.ref("crm.stage_lead1"),
        "qualified": env.ref("crm.stage_lead2"),
        "proposal": env.ref("crm.stage_lead3"),
        "won": env.ref("crm.stage_lead4"),
    }
    leads = [
        {
            "name": "Contrat Performance — Agro Atlas",
            "partner_id": partners["agro"].id,
            "expected_revenue": 38400,
            "probability": 70,
            "stage_id": stages["proposal"].id,
            "date_deadline": today() + timedelta(days=12),
            "user_id": users["samira"].id,
            "description": "Renouvellement du contrat de maintenance des deux chambres froides.",
        },
        {
            "name": "Installation chambre froide — LogiFroid",
            "partner_id": partners["logifroid"].id,
            "expected_revenue": 65000,
            "probability": 45,
            "stage_id": stages["qualified"].id,
            "date_deadline": today() + timedelta(days=25),
            "user_id": users["samira"].id,
            "description": "Projet d'extension de l'entrepôt : chambre froide négative 40 m³.",
        },
        {
            "name": "Audit énergétique — Hôtel Anfa Palace",
            "partner_id": partners["anfa"].id,
            "expected_revenue": 12500,
            "probability": 30,
            "stage_id": stages["new"].id,
            "date_deadline": today() - timedelta(days=6),
            "user_id": users["samira"].id,
            "description": "Audit des centrales de climatisation et optimisation énergétique.",
        },
        {
            "name": "Contrat Essentiel — MédiCare Clinique",
            "partner_id": partners["medicare"].id,
            "expected_revenue": 18000,
            "probability": 100,
            "stage_id": stages["won"].id,
            "date_deadline": today() - timedelta(days=15),
            "user_id": users["samira"].id,
            "description": "Contrat annuel signé pour le groupe froid monobloc.",
        },
    ]
    for values in leads:
        env["crm.lead"].create(
            {
                "type": "opportunity",
                "name": values["name"],
                "partner_id": values["partner_id"],
                "expected_revenue": values["expected_revenue"],
                "probability": values["probability"],
                "stage_id": values["stage_id"],
                "date_deadline": values["date_deadline"],
                "user_id": values["user_id"],
                "team_id": team.id if team else False,
                "description": values["description"],
            }
        )
    log("4 opportunités CRM créées.")


def setup_equipment(env, partners, products):
    equipment = {}

    def create_equipment(key, name, partner, product, serial, installation,
                         warranty, location, state="installed"):
        equipment[key] = env["atlas.equipment"].create(
            {
                "name": name,
                "partner_id": partner.id,
                "product_id": product.id if product else False,
                "serial_number": serial,
                "installation_date": installation,
                "warranty_end_date": warranty,
                "location": location,
                "state": state,
            }
        )

    create_equipment(
        "cf_agro", "Chambre froide positive 12 m³", partners["agro"],
        products["compresseur"], "CF-AG-001",
        today() - relativedelta(years=5), today() - relativedelta(months=9),
        "Atelier conditionnement",
    )
    create_equipment(
        "gf_agro", "Groupe frigorifique 15 CV", partners["agro"],
        products["compresseur"], "GF-AG-002",
        today() - relativedelta(years=3), today() + relativedelta(years=1),
        "Local technique",
    )
    create_equipment(
        "cf_logi", "Chambre froide négative 30 m³", partners["logifroid"],
        products["compresseur"], "CF-LF-001",
        today() - relativedelta(years=4), today() + relativedelta(months=8),
        "Entrepôt B — quai 3",
    )
    create_equipment(
        "clim_anfa", "Centrale de climatisation 80 kW", partners["anfa"],
        False, "CLIM-HA-001",
        today() - relativedelta(years=6), today() - relativedelta(years=1),
        "Toiture — aile ouest",
    )
    create_equipment(
        "gf_medicare", "Groupe froid monobloc", partners["medicare"],
        products["compresseur"], "GF-MC-001",
        today() - relativedelta(years=2), today() + relativedelta(years=2),
        "Sous-sol — pharmacie",
    )
    create_equipment(
        "ca_btp", "Compresseur d'air 500 L", partners["btp"],
        products["compresseur"], "CA-BT-001",
        today() - relativedelta(years=7), today() - relativedelta(years=3),
        "Atelier mécanique",
    )
    create_equipment(
        "vr_fresh", "Vitrine réfrigérée 3 m", partners["fresh"],
        False, "VR-FM-001",
        today() - relativedelta(months=10), today() + relativedelta(months=2),
        "Rayon frais — magasin",
    )
    log("7 équipements clients créés.")
    return equipment


# ---------------------------------------------------------------------------
# Ventes et factures
# ---------------------------------------------------------------------------
def create_sale_order(env, partner, date_order, lines, **extra):
    values = {
        "partner_id": partner.id,
        "date_order": date_order,
        "pricelist_id": get_mad_pricelist(env).id,
        "client_order_ref": f"DEMO-{date_order.strftime('%Y%m%d')}-{partner.id}",
        "order_line": [
            (
                0,
                0,
                {
                    "product_id": product.id,
                    "product_uom_qty": quantity,
                    "price_unit": price,
                    "name": description or product.display_name,
                },
            )
            for product, quantity, price, description in lines
        ],
    }
    values.update(extra)
    return env["sale.order"].create(values)


def validate_deliveries(order):
    for picking in order.picking_ids.filtered(
        lambda p: p.state not in ("done", "cancel")
    ):
        picking.action_assign()
        for move in picking.move_ids:
            move.quantity = move.product_uom_qty
            move.picked = True
        picking.with_context(skip_backorder=True).button_validate()


def invoice_sale_order(order, invoice_date, pay=False):
    invoices = order._create_invoices()
    if not invoices:
        return invoices
    invoices.write({"invoice_date": invoice_date})
    invoices.action_post()
    if pay:
        try:
            register_payment(invoices, invoice_date)
        except Exception as error:  # pragma: no cover
            log(f"Paiement non enregistré pour {invoices.mapped('name')} : {error}")
    return invoices


def register_payment(invoices, payment_date):
    journal = env_journal(invoices.env)
    if not journal:
        return
    wizard = (
        invoices.env["account.payment.register"]
        .with_context(active_model="account.move", active_ids=invoices.ids)
        .create({"payment_date": payment_date, "journal_id": journal.id})
    )
    wizard.action_create_payments()


def env_journal(env):
    return env["account.journal"].search(
        [("type", "=", "bank"), ("company_id", "=", env.company.id)], limit=1
    )


def confirm_order(order):
    """Confirme la commande en conservant sa date historique."""
    date_order = order.date_order
    order.action_confirm()
    order.write({"date_order": date_order})


def setup_sales(env, partners, products, equipment, users):
    orders = {}

    # 1. Contrat Performance Agro Atlas (mois en cours) + intervention liée
    orders["agro_contrat"] = create_sale_order(
        env, partners["agro"], dt(days=-2),
        [
            (products["contrat_perf"], 1, 38400,
             "Contrat de maintenance Performance — 12 mois"),
            (products["intervention"], 1, 900,
             "Intervention corrective incluse — groupe frigorifique 15 CV"),
        ],
        equipment_id=equipment["gf_agro"].id,
        maintenance_type="preventive",
        is_maintenance_contract=True,
        contract_start=today() - relativedelta(months=11),
        contract_end=today() + timedelta(days=25),
    )
    confirm_order(orders["agro_contrat"])
    invoice_sale_order(orders["agro_contrat"], today() - timedelta(days=1), pay=True)

    # 2. Compresseur + installation LogiFroid (mois précédent)
    orders["logifroid"] = create_sale_order(
        env, partners["logifroid"], dt(days=-5, months=-1),
        [
            (products["compresseur"], 1, 6800, "Compresseur frigorifique 5 CV"),
            (products["installation"], 1, 4500, "Installation et mise en service"),
            (products["main_oeuvre"], 6, 280, "Main-d'œuvre installation (6 h)"),
        ],
        equipment_id=equipment["cf_logi"].id,
        maintenance_type="installation",
    )
    confirm_order(orders["logifroid"])
    validate_deliveries(orders["logifroid"])
    invoice_sale_order(orders["logifroid"], today() - relativedelta(months=1), pay=True)

    # 3. Contrat Essentiel Hôtel Anfa (il y a 2 mois)
    orders["anfa"] = create_sale_order(
        env, partners["anfa"], dt(days=-8, months=-2),
        [(products["contrat_ess"], 1, 18000, "Contrat de maintenance Essentiel — 12 mois")],
        equipment_id=equipment["clim_anfa"].id,
        maintenance_type="preventive",
        is_maintenance_contract=True,
        contract_start=today() - relativedelta(months=2),
        contract_end=today() + relativedelta(months=10),
    )
    confirm_order(orders["anfa"])
    invoice_sale_order(orders["anfa"], today() - relativedelta(months=2))

    # 4. Audit + sondes MédiCare (il y a 3 mois)
    orders["medicare"] = create_sale_order(
        env, partners["medicare"], dt(days=-12, months=-3),
        [
            (products["audit"], 1, 6500, "Audit technique du parc froid"),
            (products["sonde"], 2, 390, "Sondes de température PT100"),
        ],
        equipment_id=equipment["gf_medicare"].id,
        maintenance_type="audit",
    )
    confirm_order(orders["medicare"])
    validate_deliveries(orders["medicare"])
    invoice_sale_order(orders["medicare"], today() - relativedelta(months=3), pay=True)

    # 5. Détendeurs + intervention BTP Chaouia (il y a 4 mois)
    orders["btp"] = create_sale_order(
        env, partners["btp"], dt(days=-15, months=-4),
        [
            (products["detendeur"], 2, 650, "Détendeurs thermostatiques"),
            (products["intervention"], 1, 900, "Intervention corrective"),
            (products["main_oeuvre"], 3, 280, "Main-d'œuvre (3 h)"),
        ],
        equipment_id=equipment["ca_btp"].id,
        maintenance_type="corrective",
    )
    confirm_order(orders["btp"])
    validate_deliveries(orders["btp"])
    invoice_sale_order(orders["btp"], today() - relativedelta(months=4), pay=True)

    # 6. Installation vitrine Fresh Market (il y a 5 mois)
    orders["fresh"] = create_sale_order(
        env, partners["fresh"], dt(days=-20, months=-5),
        [
            (products["installation"], 1, 4500, "Installation vitrine réfrigérée"),
            (products["main_oeuvre"], 6, 280, "Main-d'œuvre installation (6 h)"),
        ],
        equipment_id=equipment["vr_fresh"].id,
        maintenance_type="installation",
    )
    confirm_order(orders["fresh"])
    invoice_sale_order(orders["fresh"], today() - relativedelta(months=5))

    # 7. Devis en cours LogiFroid (pipeline)
    orders["devis_logifroid"] = create_sale_order(
        env, partners["logifroid"], dt(days=-1),
        [
            (products["detendeur"], 4, 650, "Détendeurs thermostatiques"),
            (products["filtre"], 2, 220, "Filtres déshydrateurs"),
            (products["intervention"], 1, 900, "Intervention corrective"),
        ],
        equipment_id=equipment["cf_logi"].id,
        maintenance_type="corrective",
    )

    log("7 commandes de vente créées (6 confirmées, 1 devis).")
    return orders


# ---------------------------------------------------------------------------
# Achats, réceptions et factures fournisseurs
# ---------------------------------------------------------------------------
def create_purchase_order(env, partner, date_order, lines, **extra):
    values = {
        "partner_id": partner.id,
        "date_order": date_order,
        "partner_ref": f"DEMO-{date_order.strftime('%Y%m%d')}",
        "order_line": [
            (
                0,
                0,
                {
                    "product_id": product.id,
                    "product_qty": quantity,
                    "price_unit": price,
                    "name": product.display_name,
                    "date_planned": date_order,
                },
            )
            for product, quantity, price in lines
        ],
    }
    values.update(extra)
    return env["purchase.order"].create(values)


def receive_purchase(order):
    for picking in order.picking_ids.filtered(
        lambda p: p.state not in ("done", "cancel")
    ):
        picking.action_assign()
        for move in picking.move_ids:
            move.quantity = move.product_uom_qty
            move.picked = True
        picking.with_context(skip_backorder=True).button_validate()


def bill_purchase(order, bill_date, pay=False):
    order.action_create_invoice()
    bill = order.env["account.move"].search(
        [
            ("invoice_origin", "=", order.name),
            ("move_type", "=", "in_invoice"),
        ],
        limit=1,
    )
    if not bill:
        return bill
    bill.write({"invoice_date": bill_date})
    bill.action_post()
    if pay:
        try:
            register_payment(bill, bill_date)
        except Exception as error:  # pragma: no cover
            log(f"Paiement fournisseur non enregistré : {error}")
    return bill


def confirm_purchase(order):
    """Confirme l'achat en conservant sa date historique."""
    date_order = order.date_order
    order.button_confirm()
    order.write({"date_approve": date_order})


def setup_purchases(env, partners, products):
    purchases = {}

    # 1. Réception pièces (mois précédent)
    purchases["froidparts"] = create_purchase_order(
        env, partners["froidparts"], dt(days=-10, months=-1),
        [
            (products["compresseur"], 2, 4200),
            (products["detendeur"], 10, 380),
        ],
    )
    confirm_purchase(purchases["froidparts"])
    receive_purchase(purchases["froidparts"])
    bill_purchase(purchases["froidparts"], today() - relativedelta(months=1), pay=True)

    # 2. Composants électriques (il y a 2 mois)
    purchases["electro"] = create_purchase_order(
        env, partners["electro"], dt(days=-18, months=-2),
        [
            (products["contacteur"], 20, 150),
            (products["sonde"], 10, 220),
        ],
    )
    confirm_purchase(purchases["electro"])
    receive_purchase(purchases["electro"])
    bill_purchase(purchases["electro"], today() - relativedelta(months=2), pay=True)

    # 3. Fluides frigorigènes (il y a 3 mois)
    purchases["gaztech"] = create_purchase_order(
        env, partners["gaztech"], dt(days=-22, months=-3),
        [(products["gaz"], 50, 180)],
    )
    confirm_purchase(purchases["gaztech"])
    receive_purchase(purchases["gaztech"])
    bill_purchase(purchases["gaztech"], today() - relativedelta(months=3))

    # 4. Compresseur + filtres (il y a 5 mois)
    purchases["froidparts_old"] = create_purchase_order(
        env, partners["froidparts"], dt(days=-25, months=-5),
        [
            (products["compresseur"], 1, 4200),
            (products["filtre"], 20, 120),
        ],
    )
    confirm_purchase(purchases["froidparts_old"])
    receive_purchase(purchases["froidparts_old"])
    bill_purchase(purchases["froidparts_old"], today() - relativedelta(months=5))

    # 5. Réception en attente (alerte tableau de bord)
    purchases["pending"] = create_purchase_order(
        env, partners["froidparts"], dt(days=-1),
        [(products["filtre"], 20, 120)],
    )
    confirm_purchase(purchases["pending"])

    # 6. Demande de prix en cours
    purchases["rfq"] = create_purchase_order(
        env, partners["electro"], dt(days=-2),
        [(products["contacteur"], 10, 150)],
    )

    log("6 commandes d'achat créées (4 réceptionnées, 1 en attente, 1 demande de prix).")
    return purchases


# ---------------------------------------------------------------------------
# Interventions
# ---------------------------------------------------------------------------
def create_intervention(env, equipment, technician, name, intervention_type,
                        request_date, priority="1", description="",
                        sale_order=None):
    return env["atlas.intervention"].create(
        {
            "name": name,
            "equipment_id": equipment.id,
            "technician_id": technician.id if technician else False,
            "intervention_type": intervention_type,
            "priority": priority,
            "request_date": request_date,
            "description": description,
            "sale_order_id": sale_order.id if sale_order else False,
        }
    )


def complete_intervention(intervention, planned_date, start_date, end_date,
                          diagnosis, resolution, parts=None):
    intervention.write(
        {
            "planned_date": planned_date,
            "diagnosis": diagnosis,
            "resolution": resolution,
        }
    )
    if parts:
        intervention.write(
            {
                "line_ids": [
                    (0, 0, {"product_id": product.id, "quantity": quantity})
                    for product, quantity in parts
                ]
            }
        )
    intervention.action_plan()
    intervention.write({"start_date": start_date, "end_date": end_date})
    intervention.action_start()
    intervention.action_done()


def setup_interventions(env, partners, equipment, products, users, orders):
    youssef = users["youssef"]
    karim = users["karim"]
    interventions = {}

    # --- Interventions terminées -------------------------------------------
    interventions["done1"] = create_intervention(
        env, equipment["cf_agro"], youssef,
        "Visite préventive chambre froide positive",
        "preventive", dt(days=-3, months=-5, hour=8),
        description="Contrôle trimestriel du groupe et des sondes.",
    )
    complete_intervention(
        interventions["done1"],
        dt(days=-2, months=-5, hour=9),
        dt(days=-2, months=-5, hour=9),
        dt(days=-2, months=-5, hour=12),
        "Températures stables, filtre encrassé.",
        "Remplacement du filtre déshydrateur et contrôle d'étanchéité.",
        parts=[(products["filtre"], 1)],
    )

    interventions["done2"] = create_intervention(
        env, equipment["cf_logi"], youssef,
        "Dépannage fuite circuit frigorifique",
        "corrective", dt(days=-12, months=-4, hour=7),
        priority="3",
        description="Chambre froide en alarme, température remontée à -5 °C.",
    )
    complete_intervention(
        interventions["done2"],
        dt(days=-12, months=-4, hour=9),
        dt(days=-12, months=-4, hour=9),
        dt(days=-12, months=-4, hour=14),
        "Fuite sur le détendeur, charge de gaz insuffisante.",
        "Remplacement du détendeur, tirage au vide et recharge de 3 kg de R404A.",
        parts=[(products["detendeur"], 1), (products["gaz"], 3)],
    )

    interventions["done3"] = create_intervention(
        env, equipment["clim_anfa"], karim,
        "Remplacement contacteur centrale de climatisation",
        "corrective", dt(days=-8, months=-3, hour=10),
        priority="2",
        description="Défaut électrique aléatoire sur l'unité extérieure.",
    )
    complete_intervention(
        interventions["done3"],
        dt(days=-8, months=-3, hour=14),
        dt(days=-8, months=-3, hour=14),
        dt(days=-8, months=-3, hour=18),
        "Contacteur collé, usure des contacts.",
        "Remplacement du contacteur 25A et resserrage des connexions.",
        parts=[(products["contacteur"], 1)],
    )

    interventions["done4"] = create_intervention(
        env, equipment["gf_medicare"], youssef,
        "Entretien préventif groupe froid monobloc",
        "preventive", dt(days=-4, months=-2, hour=8),
        description="Entretien semestriel.",
    )
    complete_intervention(
        interventions["done4"],
        dt(days=-3, months=-2, hour=9),
        dt(days=-3, months=-2, hour=9),
        dt(days=-3, months=-2, hour=11, minute=30),
        "Filtre colmaté, condenseur poussiéreux.",
        "Nettoyage du condenseur, remplacement du filtre et contrôle des pressions.",
        parts=[(products["filtre"], 1)],
    )

    interventions["done5"] = create_intervention(
        env, equipment["ca_btp"], karim,
        "Révision compresseur d'air",
        "preventive", dt(days=-16, months=-1, hour=8),
        description="Révision annuelle et contrôle de sécurité.",
    )
    complete_intervention(
        interventions["done5"],
        dt(days=-15, months=-1, hour=9),
        dt(days=-15, months=-1, hour=9),
        dt(days=-15, months=-1, hour=15),
        "Courroie usée, niveau d'huile bas.",
        "Remplacement de la courroie, vidange et appoint d'huile.",
        parts=[(products["filtre"], 1)],
    )

    interventions["done6"] = create_intervention(
        env, equipment["gf_agro"], youssef,
        "Contrat Performance — intervention corrective",
        "corrective", dt(days=-4),
        priority="2",
        description="Bruit anormal sur le groupe frigorifique.",
        sale_order=orders["agro_contrat"],
    )
    complete_intervention(
        interventions["done6"],
        dt(days=-3),
        dt(days=-3, hour=9),
        dt(days=-3, hour=13),
        "Détendeur partiellement obstrué.",
        "Remplacement du détendeur et réglage de la surchauffe.",
        parts=[(products["detendeur"], 1)],
    )

    # --- Intervention en cours ---------------------------------------------
    interventions["in_progress"] = create_intervention(
        env, equipment["clim_anfa"], youssef,
        "Recherche de panne climatisation — aile ouest",
        "corrective", dt(days=-1, hour=16),
        priority="2",
        description="Absence de froid sur deux unités.",
    )
    interventions["in_progress"].write(
        {
            "planned_date": dt(hour=8),
            "start_date": dt(hour=8, minute=30),
            "state": "in_progress",
        }
    )

    # --- Interventions planifiées ------------------------------------------
    interventions["planned"] = create_intervention(
        env, equipment["vr_fresh"], youssef,
        "Visite préventive vitrine réfrigérée",
        "preventive", dt(days=-2, hour=11),
        description="Visite trimestrielle.",
    )
    interventions["planned"].write(
        {"planned_date": dt(days=2, hour=10), "state": "planned"}
    )

    interventions["late"] = create_intervention(
        env, equipment["ca_btp"], karim,
        "Dépannage compresseur — pression insuffisante",
        "corrective", dt(days=-8, hour=9),
        priority="2",
        description="Pression de service en baisse.",
    )
    interventions["late"].write(
        {"planned_date": dt(days=-3, hour=9), "state": "planned"}
    )

    # --- Interventions en brouillon ----------------------------------------
    interventions["draft1"] = create_intervention(
        env, equipment["gf_medicare"], None,
        "Audit technique du groupe froid",
        "audit", dt(days=-1, hour=14),
        description="Audit demandé par la clinique.",
    )
    interventions["draft2"] = create_intervention(
        env, equipment["cf_agro"], None,
        "Demande de contrat préventif",
        "preventive", dt(hour=8),
        description="Le client souhaite passer sur un contrat annuel.",
    )

    log("11 interventions créées (6 terminées, 1 en cours, 2 planifiées, 2 brouillons).")
    return interventions


# ---------------------------------------------------------------------------
# Exécution
# ---------------------------------------------------------------------------
def main(env):
    if env["sale.order"].search_count([("client_order_ref", "=like", "DEMO-%")]) > 3:
        log("Des données de démonstration existent déjà — rien à faire.")
        return

    company = setup_company(env)
    setup_admin(env, company)
    users = setup_users(env, company)
    partners = setup_partners(env)
    products = setup_products(env)
    setup_stock(env, products)
    setup_crm(env, partners, users)
    equipment = setup_equipment(env, partners, products)
    orders = setup_sales(env, partners, products, equipment, users)
    setup_purchases(env, partners, products)
    setup_interventions(env, partners, equipment, products, users, orders)
    setup_orderpoints(env, products)
    log("Jeu de démonstration terminé avec succès.")


with Registry(DB).cursor() as cr:
    environment = odoo.api.Environment(cr, odoo.SUPERUSER_ID, {})
    main(environment)
    cr.commit()


