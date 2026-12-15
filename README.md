# AtlasTech Maintenance — ERP Odoo

> ERP de gestion d'une entreprise de maintenance industrielle et frigorifique,
> développé sous **Odoo 20 Community** : parc d'équipements, interventions
> techniques, ventes, achats, stock, facturation, tableau de bord décisionnel et
> site web vitrine.

![Odoo](https://img.shields.io/badge/Odoo-20.0-714B67?logo=odoo&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-ready-2496ED?logo=docker&logoColor=white)
![Licence](https://img.shields.io/badge/Licence-LGPL--3.0-blue)

---

## Sommaire

- [Présentation](#présentation)
- [Aperçu](#aperçu)
- [Fonctionnalités](#fonctionnalités)
- [Architecture](#architecture)
- [Structure du dépôt](#structure-du-dépôt)
- [Installation](#installation)
- [Données de démonstration](#données-de-démonstration)
- [Tests](#tests)
- [Rôles et permissions](#rôles-et-permissions)
- [Auteur et licence](#auteur-et-licence)

---

## Présentation

**AtlasTech Maintenance** est une société spécialisée dans la maintenance
industrielle et le froid industriel. Ce projet couvre l'ensemble de son cycle
d'exploitation :

1. **Demande client** — formulaire en ligne ou opportunité CRM.
2. **Devis et commande** — équipement concerné, type de maintenance, contrat.
3. **Intervention** — planification, affectation d'un technicien, diagnostic,
   pièces consommées, coût de main-d'œuvre.
4. **Approvisionnement** — demandes de prix, commandes fournisseurs, réception
   et réapprovisionnement des pièces.
5. **Facturation** — factures clients et fournisseurs, suivi des encaissements.
6. **Pilotage** — tableau de bord temps réel et rapport d'intervention PDF.

Le projet est composé de **quatre modules Odoo indépendants** : aucun fichier du
cœur d'Odoo n'est modifié.

## Aperçu

<p align="center">
  <img src="docs/screenshots/01-site-web.jpg" alt="Site web AtlasTech" width="700">
  <img src="docs/screenshots/02-tableau-de-bord.jpg" alt="Tableau de bord AtlasTech" width="360">
</p>

<p align="center">
  <img src="docs/screenshots/03-intervention.jpg" alt="Formulaire d'intervention" width="560">
  <img src="docs/screenshots/04-rapport-intervention.jpg" alt="Rapport d'intervention PDF" width="360">
</p>

## Fonctionnalités

### `atlas_maintenance` — Métier maintenance

| Domaine | Détail |
| --- | --- |
| **Équipements** | Référence automatique, client, modèle, numéro de série, date d'installation, fin de garantie, localisation, état, historique des interventions |
| **Interventions** | Référence automatique, type (préventive, corrective, installation, audit), priorité, technicien, dates planifiées et réelles |
| **Workflow** | Brouillon → Planifiée → En cours → Terminée / Annulée, avec contrôles de cohérence à chaque transition |
| **Pièces détachées** | Lignes d'intervention liées au stock, contrôle de disponibilité et génération des mouvements de sortie |
| **Coûts** | Coût des pièces, main-d'œuvre calculée à partir de la durée réelle et du taux horaire société, coût total |
| **Rapport PDF** | Fiche d'intervention complète (client, équipement, diagnostic, travaux, pièces, coûts) |
| **Paramétrage** | Taux horaire et informations société centralisés dans les réglages |

### `atlas_sale_extension` — Extension Ventes

- Équipement concerné et type de maintenance sur la commande client.
- Contrat de maintenance avec période de validité.
- Interventions liées et bouton de **création d'intervention** depuis la vente.
- Colonnes, filtres et regroupements dédiés dans la liste des commandes.
- Section contractuelle ajoutée au **devis PDF**.

### `atlas_dashboard` — Tableau de bord décisionnel

Composant **OWL + Chart.js** intégré au back-office :

- **8 indicateurs clés** : chiffre d'affaires, commandes, panier moyen, achats,
  clients actifs, montant facturé, interventions ouvertes, taux de clôture ;
- **comparaison avec la période précédente** ;
- **3 graphiques** : ventes/achats par mois, chiffre d'affaires par catégorie,
  répartition des interventions ;
- classements produits, clients et fournisseurs ;
- **5 alertes opérationnelles** : stock sous le seuil, réceptions en attente,
  interventions en retard, opportunités CRM, contrats à échéance ;
- filtres de période et accès direct aux documents sources.

### `atlas_website` — Site web vitrine

- Pages **Accueil**, **À propos**, **Services**, **Contact** et
  **Demande d'intervention**.
- Formulaire de contact avec notification par e-mail.
- Formulaire de demande d'intervention qui crée automatiquement le client,
  l'équipement et une intervention en brouillon dans l'ERP.
- Charte graphique responsive (marine / orange) et menus de navigation dédiés.

## Architecture

```text
┌──────────────────────────────────────────────────────────────┐
│                     Odoo 20 Community                        │
│                                                              │
│  atlas_website ──► atlas_maintenance ◄── atlas_sale_extension │
│        │                  ▲                      ▲            │
│        └──────────────────┴──────────────────────┘            │
│                     atlas_dashboard                          │
│            (ventes · achats · stock · CRM · facturation)      │
└──────────────────────────┬───────────────────────────────────┘
                           │
                    PostgreSQL 16
```

| Composant | Technologie |
| --- | --- |
| Framework applicatif | Odoo 20.0 Community |
| Langage | Python 3.12 |
| Base de données | PostgreSQL 16 |
| Interface tableau de bord | OWL 2 + Chart.js |
| Cartographie Maroc | `l10n_ma`, devise MAD |
| Conteneurisation | Docker / Docker Compose |

## Structure du dépôt

```text
.
├── addons/
│   ├── atlas_maintenance/       # Parc, interventions, pièces, coûts, PDF
│   ├── atlas_sale_extension/    # Personnalisation des ventes
│   ├── atlas_dashboard/         # Tableau de bord OWL + Chart.js
│   └── atlas_website/           # Site vitrine et formulaires
├── config/
│   ├── odoo.conf                # Configuration Docker
│   └── odoo.local.conf.example  # Modèle pour une installation locale
├── docs/
│   └── screenshots/             # Captures utilisées dans ce README
├── scripts/
│   └── setup_demo.py            # Jeu de données de démonstration
├── docker-compose.yml
├── LICENSE
└── README.md
```

## Installation

### Prérequis

- [Docker](https://docs.docker.com/get-docker/) et Docker Compose, **ou**
- Odoo 20 Community + PostgreSQL 16 + Python 3.12 pour une installation locale.

### Option A — Docker (recommandée)

```bash
git clone https://github.com/Oussamaelhilali2025/atlastech-odoo-erp.git
cd atlastech-odoo-erp

# 1. Démarrer PostgreSQL
docker compose up -d db

# 2. Créer la base et installer les modules
docker compose run --rm odoo odoo -d atlas_erp \
  -i atlas_maintenance,atlas_sale_extension,atlas_dashboard,atlas_website \
  --without-demo=all --stop-after-init

# 3. Démarrer Odoo
docker compose up -d odoo
```

L'application est accessible sur <http://localhost:8069>.

> La configuration fournie utilise les identifiants de développement
> `odoo` / `odoo` et le mot de passe maître `admin`. À remplacer avant tout
> déploiement réel (fichiers `docker-compose.yml` et `config/odoo.conf`).

### Option B — Installation locale

1. Copier le modèle de configuration et l'adapter à votre poste :

   ```bash
   cp config/odoo.local.conf.example config/odoo.local.conf
   ```

   Renseigner notamment `addons_path`, `data_dir`, `db_user` et `db_password`.

2. Créer la base PostgreSQL puis installer les modules :

   ```bash
   createdb -h 127.0.0.1 -U <utilisateur> atlas_erp

   odoo -c config/odoo.local.conf -d atlas_erp \
     -i atlas_maintenance,atlas_sale_extension,atlas_dashboard,atlas_website \
     --without-demo=all --stop-after-init
   ```

3. Lancer le serveur :

   ```bash
   odoo -c config/odoo.local.conf -d atlas_erp
   ```

> `config/odoo.local.conf` est ignoré par Git : il contient les identifiants
> propres à chaque environnement.

## Données de démonstration

Le script `scripts/setup_demo.py` alimente une base fraîche avec un jeu de
données complet et cohérent :

- société **AtlasTech Maintenance** (Casablanca, devise **MAD**, plan comptable
  marocain `l10n_ma`) ;
- **5 utilisateurs**, **6 clients**, **3 fournisseurs** ;
- **12 produits et services** (contrats, interventions, pièces détachées) ;
- **4 opportunités CRM**, **7 équipements**, **11 interventions** ;
- **7 commandes de vente**, **6 commandes d'achat**, **10 factures** ;
- stock initial et règles de réapprovisionnement.

Exécution (avec l'interpréteur Python de l'installation Odoo) :

```bash
# Installation locale
python scripts/setup_demo.py

# Docker
docker compose exec -T odoo python /mnt/scripts/setup_demo.py
```

Variables disponibles : `ODOO_ROOT`, `ODOO_CONF`, `ODOO_DB`.

### Comptes de démonstration

| Utilisateur | Identifiant | Mot de passe | Rôle |
| --- | --- | --- | --- |
| Oussama EL HILALI | `admin` | `admin` | Administrateur / direction |
| Samira BENNANI | `samira` | `atlas2026` | Responsable commerciale et maintenance |
| Youssef EL AMRANI | `youssef` | `atlas2026` | Technicien senior |
| Karim IDRISSI | `karim` | `atlas2026` | Technicien |
| Nadia FASSI | `nadia` | `atlas2026` | Responsable achats, stock et facturation |

> Ces comptes sont réservés à la démonstration. Modifier les mots de passe
> avant tout déploiement réel.

## Tests

Les modules métier embarquent une suite de tests Odoo (`tests/`) :

- `atlas_maintenance` — cycle de vie des interventions, contrôle des dates,
  coûts, disponibilité des pièces, règles métier et droits d'accès ;
- `atlas_dashboard` — calcul des KPI, filtres de période et structure de la
  réponse JSON ;
- `atlas_website` — accès aux pages, soumission des formulaires et création des
  objets associés.

Exécution sur une base de test :

```bash
odoo -c config/odoo.local.conf -d atlas_test \
  -u atlas_maintenance,atlas_dashboard,atlas_website \
  --test-enable --stop-after-init
```

## Rôles et permissions

| Groupe | Périmètre |
| --- | --- |
| **Responsable maintenance** | Configuration, parc, interventions, coûts, rapports |
| **Technicien** | Interventions affectées, saisie du diagnostic et des travaux |
| **Commercial** | Clients, devis, commandes, contrats de maintenance |
| **Achats / stock** | Fournisseurs, commandes d'achat, réceptions, inventaire |

Les droits sont définis par `ir.model.access.csv` et des règles d'enregistrement
(`ir.rule`) : un technicien n'accède qu'aux interventions qui lui sont
affectées.

## Auteur et licence

**Oussama EL HILALI** — projet final Odoo, 3IACN 3 Gr 1.

Code distribué sous licence **GNU Lesser General Public License v3.0** — voir
[`LICENSE`](LICENSE). Les modules sont compatibles avec l'écosystème Odoo et
peuvent être installés dans un répertoire `addons` classique.
