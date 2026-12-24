# Plateforme de données mobile money

[![CI](https://github.com/papaseydouwane/mobile-money-platform/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/papaseydouwane/mobile-money-platform/actions/workflows/ci.yml)

Lakehouse d'un opérateur de mobile money fictif, de la génération des données au rapport, construit
uniquement avec des outils gratuits. Toutes les données sont inventées : aucune ne provient d'un vrai
client ou opérateur.

- **619 592 transactions** sur 31 jours, avec doublons, retards et données manquantes volontaires.
- **Rejouable :** relancer une période n'ajoute aucune ligne.
- **Contrôlé :** des données trop mauvaises arrêtent la chaîne avant la couche suivante.
- **Gouverné :** noms et téléphones masqués, rôles, dictionnaire et lignage.

## Architecture

```mermaid
flowchart LR
    subgraph pc["PC"]
        gen["Générateur Python"]
        airflow["Airflow : lance, surveille, relance"]
        pbi["Rapport Power BI"]
    end
    subgraph dbx["Databricks Free Edition, Unity Catalog"]
        volume[("Volume Parquet")]
        bronze[("bronze : copie brute")]
        silver[("silver : propre et masqué")]
        gold[("gold : modèle en étoile")]
    end
    gen --> volume
    volume -->|Spark| bronze
    bronze -->|contrôle Soda, puis Spark| silver
    silver -->|contrôle Soda, puis dbt| gold
    gold --> pbi
    airflow -.-> gen
    airflow -.-> dbx
```

À chaque pull request, GitHub Actions teste le code et construit gold dans un catalogue séparé.

| Besoin | Outil | Pourquoi |
|---|---|---|
| Stockage et calcul | Databricks Free Edition, Delta | MERGE rejouable et droits fins, sans carte bancaire |
| Transformation finale | dbt | modèles et tests en SQL, versionnés |
| Qualité | Soda Core | règles lisibles, contrôlées entre les couches |
| Orchestration | Airflow | ordre, relances et historique des exécutions |
| Restitution | Power BI Desktop | modèle en fichiers texte, versionné |
| Intégration continue | GitHub Actions | rien n'entre dans `main` sans test |

## Démarrer

Prérequis : Git et [uv](https://docs.astral.sh/uv/), qui installe Python 3.12 au besoin.

```shell
uv sync                  # installe les dépendances
uv run generate-data     # génère 30 jours dans data/
```

Pour un seul jour, une période ou un autre volume :

```shell
uv run generate-data --start 2026-11-05
uv run generate-data --start 2026-11-01 --end 2026-11-07 --transactions-per-day 5000
uv run generate-data --help
```

## Données produites

```text
data/
├── landing/                                  # ce que l'opérateur livrerait
│   ├── customers/ingestion_date=AAAA-MM-JJ/     # photo quotidienne, 10 000 clients
│   ├── agents/ingestion_date=AAAA-MM-JJ/        # photo quotidienne, 500 agents
│   └── transactions/ingestion_date=AAAA-MM-JJ/  # environ 20 000 lignes par jour
└── evaluation/
    └── fraud_labels/occurred_date=AAAA-MM-JJ/   # fraudes injectées, à ne pas charger en bronze
```

Les schémas sont définis dans `src/mobile_money/generator/schemas.py`. Les montants sont des
entiers de francs CFA et les horodatages sont en UTC.

`ingestion_date` est la date du fichier, `occurred_at` le moment de l'opération. Les deux jours
diffèrent pour les transactions livrées en retard.

### Reproductibilité

La même graine, les mêmes paramètres et les mêmes versions (`uv.lock`) redonnent des fichiers
identiques. Un jour généré seul est aussi identique au même jour généré dans une période.

Attention : pour prolonger un historique, garder les mêmes `--seed`, `--simulation-start` et
volumes. Les changer produit une autre population.

### Défauts volontaires

| Défaut | Taux | Forme |
|---|---|---|
| Doublons | 0,5 % | copie identique, dans le même fichier ou celui du lendemain |
| Retards | 1 % | livraison 1 à 3 jours après l'opération |
| Agent manquant | 0,5 % des dépôts et retraits | `agent_id` vide |

### Fraudes injectées

Elles représentent 0,5 % des transactions, selon trois scénarios :

- `burst` : 8 transferts en moins de 10 minutes vers des destinataires distincts ;
- `rapid_cash_out` : dépôt retiré en moins de 10 minutes chez un autre agent ;
- `unusual_amount` : transfert d'au moins 1,5 million de francs CFA entre 1 h et 4 h.

### Limites connues

- Les soldes ne sont pas simulés : un client peut retirer plus qu'il n'a déposé.
- Le nombre de clients et d'agents est fixe ; seuls leurs attributs évoluent.
- Les marchands n'ont qu'un identifiant, sans table de référence.

## Charger le lakehouse

Prérequis : un compte [Databricks Free Edition](https://www.databricks.com/learn/free-edition) et la
[CLI Databricks](https://docs.databricks.com/dev-tools/cli/install.html).

```shell
databricks auth login --profile mobile-money              # connexion dans le navigateur
databricks bundle deploy -p mobile-money                  # déploie le code et le job
databricks bundle run load_lakehouse --only setup -p mobile-money   # crée schémas, volume, tables
uv run upload-landing --profile mobile-money              # envoie data/landing dans le volume
databricks bundle run load_lakehouse -p mobile-money      # charge bronze puis silver
```

Pour une autre période, ajouter `--params 'start=2026-11-05,end=2026-11-05'` à la dernière commande.
Les tables sont créées dans le catalogue `workspace`.

| Table | Une ligne par | Clé du MERGE |
|---|---|---|
| `bronze.transactions`, `agents`, `customers` | ligne de fichier | fichier source et numéro de ligne |
| `silver.transactions` | transaction | `transaction_id` |
| `silver.transactions_rejected` | ligne invalide | fichier source et numéro de ligne |
| `silver.agents` | agent et jour | `agent_id`, `snapshot_date` |
| `silver.customers` | client, dernier état | `customer_id` |

- **Rejouer une période n'ajoute aucune ligne.** Bronze et les transactions silver ne font
  qu'insérer les clés absentes ; `silver.customers` est mis à jour seulement par un état plus récent.
- **Un fichier déjà livré n'est jamais remplacé.** `upload-landing` s'arrête si le contenu diffère.
- **Une ligne invalide est conservée** dans `silver.transactions_rejected` avec ses motifs. Un agent
  manquant n'est pas un rejet : la colonne `is_agent_missing` le signale.
- **Noms et téléphones sont masqués en silver**, sauf pour les comptes habilités.

## Construire la couche gold

dbt transforme silver en modèle en étoile, puis teste le résultat. Copier `.env.example` vers `.env`
et y renseigner l'adresse du workspace et le chemin HTTP du SQL warehouse, puis :

```shell
uv run --env-file .env dbt build            # construit et teste ; ouvre le navigateur la 1re fois
uv run --env-file .env dbt docs generate    # génère la documentation
uv run --env-file .env dbt docs serve       # l'ouvre sur http://localhost:8080
```

| Table | Une ligne par |
|---|---|
| `gold.fact_transaction` | transaction, réussie ou échouée |
| `gold.dim_agent` | version d'un agent (SCD de type 2) |
| `gold.dim_customer` | client, dernier état connu |
| `gold.dim_date` | jour de 2026 à 2027 |
| `gold.agg_daily_region_transaction_type` | jour, région du client et type d'opération |

- **La clé `agent_key` désigne la version de l'agent valable le jour de l'opération.** Elle vaut
  `unknown` si l'agent manque et `not_applicable` pour les transferts et paiements marchands.
- **Aucun nom, téléphone ni date de naissance** n'atteint gold ; un test dbt le vérifie.
- **Les montants de l'agrégat ne comptent que les opérations réussies.**
- `dim_customer` ne garde que le dernier état : si un client déménage, son historique suit sa
  nouvelle région.
- Si d'anciennes photos d'agents sont chargées après coup, les versions peuvent changer :
  reconstruire les faits avec `dbt build --full-refresh`.

## Contrôler la qualité

Le job `load_lakehouse` contrôle chaque couche avec Soda Core avant de charger la suivante :

```text
setup → bronze → check_bronze → silver → check_silver
```

Les contrôles sont dans `quality/`. Un avertissement laisse passer le job, un échec l'arrête. Chaque
résultat est conservé dans `quality.check_results`. Gold se contrôle après `dbt build` :

```shell
databricks bundle run check_gold -p mobile-money
```

## Gouverner les données

Le job applique aussi les descriptions, la classification (`public`, `internal`, `personal`) et les
masques. Gold est décrit et classé par dbt.

| Rôle | Bronze | Silver | Gold | Noms et téléphones |
|---|---|---|---|---|
| `data_engineer` | lecture, écriture | lecture, écriture | lecture, écriture | masqués en silver, **en clair en bronze** |
| `pii_reader` | aucun | lecture | lecture | en clair en silver |
| `analyst` | aucun | aucun | lecture | absents de gold |

```shell
uv run manage-access --profile mobile-money grant prenom.nom@exemple.sn analyst   # attribue un rôle
uv run manage-access --profile mobile-money grant prenom.nom@exemple.sn none      # retire tout
uv run manage-access --profile mobile-money demo                                  # prouve les rôles
uv run export-catalog-docs --profile mobile-money                                 # met docs/ à jour
```

`demo` se connecte avec un vrai second compte, le *service principal* `mm-role-test`, à créer une fois :
`databricks service-principals create --display-name mm-role-test -p mobile-money`. Il lui faut aussi le
droit « Can use » sur le SQL warehouse.

- [Dictionnaire de données](docs/data_dictionary.md) et [lignage](docs/lineage.md), générés depuis
  Unity Catalog.
- **Bronze n'est pas masqué :** un chargement lancé par un compte non habilité copierait des valeurs
  masquées en silver, sans erreur. Bronze est protégé par l'absence de droits.
- **Les droits vont aux comptes, pas à des groupes :** Free Edition n'a que des groupes locaux, que
  Unity Catalog refuse. L'habilitation à lire en clair est dans `governance.pii_readers`.
- **Un administrateur peut toujours s'accorder des droits.** Le journal `system.access.audit` permet
  de le constater.
- **La date de naissance n'est pas masquée en silver**, car gold en tire la tranche d'âge.

## Orchestrer avec Airflow

Un DAG rejoue toute la chaîne pour une période. Airflow ne traite aucune donnée : il lance les étapes,
les surveille et les relance.

```text
generate → upload → setup → bronze → check_bronze → silver → check_silver → dbt_build → check_gold
```

Prérequis : Docker Desktop démarré, les jobs déployés et un premier `setup` réussi (voir
« Charger le lakehouse »), et `.env` renseigné (voir « Construire la couche gold »).

```shell
uv run setup-airflow --profile mobile-money   # crée le compte mm-airflow et remplit .env
docker compose up -d --build                  # démarre Airflow, environ 1 Go de mémoire
docker compose down                           # l'arrête en gardant l'historique
```

Ouvrir <http://localhost:8088> avec l'utilisateur `admin` et le mot de passe
`AIRFLOW_ADMIN_PASSWORD` de `.env`. Dans le DAG `mobile_money_pipeline`, cliquer sur **Trigger** : la
période proposée est novembre 2026.

| Étapes | Nouvelles tentatives | Raison |
|---|---|---|
| `upload`, `setup`, `bronze`, `silver` | 2, espacées | une coupure passagère se répare seule |
| `check_*` | aucune | les mêmes données donnent le même verdict |
| `generate` | aucune | calcul local et reproductible |
| `dbt_build` | aucune | mêle construction et tests ; dbt retente seul les connexions |

- **Relancer sans risque :** rejouer une période n'ajoute aucune ligne. Après une correction, vider
  (*Clear*) l'étape en échec relance celle-ci et les suivantes.
- **`mm-airflow` a des droits limités :** déposer des fichiers, lancer les deux jobs, lire silver
  masqué et écrire gold. Les jobs s'exécutent avec les droits de leur propriétaire.
- **Le secret expire après 90 jours.** Relancer `setup-airflow`, puis `docker compose up -d`.
- **Les relances automatiques de Databricks sont désactivées**, pour qu'Airflow décide seul.
- **Pas de planning :** le PC peut être éteint et le quota gratuit est limité.
- Cette installation est faite pour un PC, pas pour la production : une seule machine, un seul
  utilisateur, des secrets dans un fichier local.

## Rapport

Le rapport Power BI est dans `report/`, au format projet : le modèle et les mesures sont des fichiers
texte. [Le guide](docs/report_guide.md) explique comment l'ouvrir et le connecter.

| Page | Question |
|---|---|
| Activité | Combien d'opérations, pour quel montant, et lesquelles échouent ? |
| Régions et agents | Où se fait l'activité, chez quels agents et avec quels clients ? |
| Qualité des données | Peut-on se fier à ces chiffres ? |

L'adresse du workspace ne doit pas entrer dans Git. Un filtre la retire, à activer une fois par clone,
**avant** de renseigner les paramètres :

```shell
git config filter.workspace.clean "sed -E -e 's/dbc-[0-9a-z-]+[.]cloud[.]databricks[.]com/WORKSPACE_HOST/g' -e 's#/sql/1[.]0/warehouses/[0-9a-f]+#WAREHOUSE_PATH#g'"
git config filter.workspace.smudge cat
git config filter.workspace.required true
```

## Intégration continue

Chaque pull request vers `main` lance trois vérifications, toutes obligatoires pour fusionner :

| Vérification | Contenu |
|---|---|
| Style et tests Python | ruff et pytest, Spark compris |
| Tests du DAG | dans la même image Airflow qu'en local |
| dbt build | reconstruit et teste gold depuis silver, puis rejoue la table de faits |

Exemple avec [une erreur volontaire](https://github.com/papaseydouwane/mobile-money-platform/pull/2) :
l'agrégat comptait aussi les montants des opérations échouées. Le test dbt `totals_reconcile` l'a
détectée et la fusion a été refusée.

![CI en échec : les tests Python et du DAG réussissent, dbt build échoue](docs/images/ci_blocked.png)

`dbt build` utilise le compte `mm-ci`, qui lit silver masqué et n'écrit que dans le catalogue
`mobile_money_ci`. Pour le créer, ou renouveler son secret tous les 90 jours :

```shell
uv run setup-ci compte/depot --profile mobile-money
```

Une pull request venant d'une copie du dépôt ne reçoit pas les secrets : `dbt build` y est ignoré, à
lancer par le propriétaire avant de fusionner.

## Limites

- **Un projet d'apprentissage, pas une production :** Airflow tourne sur un PC et le quota gratuit de
  Databricks suspend le calcul en cas de dépassement.
- **Pas de temps réel :** les données arrivent par fichiers quotidiens.
- **La fraude est générée, pas détectée :** les étiquettes permettraient d'évaluer un futur modèle.
- **Des droits par compte et des secrets de 90 jours :** Free Edition n'offre ni groupes de compte, ni
  connexion sans secret depuis GitHub.

## Développer

```shell
uv run ruff format .
uv run ruff check .
uv run pytest
```

Les tests du DAG tournent dans l'image Airflow, une fois Airflow démarré :

```shell
docker compose exec scheduler python -m pytest -p no:cacheprovider /opt/mobile-money/tests
```

Les tests de silver lancent Spark en local et demandent Java 17 ou plus récent. Ils travaillent en
mémoire ; la lecture des fichiers et les MERGE se vérifient sur Databricks.

Les choix structurants sont consignés dans [docs/decisions.md](docs/decisions.md).

Code sous [licence MIT](LICENSE).
