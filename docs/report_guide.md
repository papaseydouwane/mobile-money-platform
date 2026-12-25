# Rapport Power BI

Le rapport compte trois pages. Dans Git, il ne contient aucune donnée : il faut le connecter à
Databricks pour l'afficher.

## Ouvrir et connecter

1. Libérer la mémoire : `docker compose down`.
2. Activer une fois le filtre Git (voir « Rapport » dans le README). Il empêche d'enregistrer
   l'adresse du workspace dans Git.
3. Ouvrir `report/mobile_money.pbip` avec Power BI Desktop.
4. **Transformer les données > Modifier les paramètres** : recopier depuis `.env`
   `DBT_DATABRICKS_HOST` dans `WarehouseHost` et `DBT_DATABRICKS_HTTP_PATH` dans `WarehousePath`.
5. **Appliquer les modifications**, puis se connecter avec **OAuth**. Le chargement importe environ
   620 000 lignes.

## Page « Activité »

Combien d'opérations, pour quel montant, et lesquelles échouent ?

| Visuel | Champs |
|---|---|
| 4 cartes | `Transactions`, `Montant (FCFA)`, `Frais (FCFA)`, `Taux d'échec` |
| Courbe | `Transactions` par `calendar[date_day]` |
| Barres | `Montant (FCFA)` par `transactions[transaction_type_label]` |
| Barres | `Taux d'échec` par `transactions[transaction_type_label]` |
| Segment | `calendar[date_day]`, limité aux jours qui ont des transactions |

## Page « Régions et agents »

Où se fait l'activité, chez quels agents et avec quels clients ?

| Visuel | Champs |
|---|---|
| 4 cartes | `Agents actifs`, `Part d'agents inconnus`, `Clients actifs`, `Montant moyen (FCFA)` |
| Barres | `Montant (FCFA)` par `customers[region]` |
| Barres | `Transactions` par `agents[tier]`, sans `Inconnu` ni `Sans objet` |
| Colonnes | `Clients actifs` par `customers[age_band]` |
| Segment | `calendar[date_day]` |

La région est la **dernière** région connue du client, pas celle du jour de l'opération.

## Page « Qualité des données »

Peut-on se fier aux chiffres des deux autres pages ?

| Visuel | Champs |
|---|---|
| 4 cartes | `Contrôles exécutés`, `Contrôles à examiner`, `Taux de réussite des contrôles`, `Dernier contrôle (UTC)` |
| Barres empilées | `Contrôles réussis` et `Contrôles à examiner` par `quality_checks[layer]` |
| Tableau | couche, contrôle, nombre d'exécutions, nombre à examiner, dernier contrôle |

Les couches suivent l'ordre de la chaîne (bronze, silver, gold) grâce à la colonne `layer_rank`.

## Vérifier

Sans filtre, avec les données du 1er novembre au 1er décembre 2026 :

| Mesure | Valeur attendue |
|---|---|
| `Transactions` | 619 592 |
| `Transactions échouées` | 12 148 |
| `Taux d'échec` | 1,96 % |
| `Montant (FCFA)` | 12 726 663 545 |
| `Frais (FCFA)` | 61 202 188 |

Enregistrer, puis lancer `uv run pytest tests/test_repository.py` après `git add` : le test échoue si
l'adresse du workspace allait être publiée.
