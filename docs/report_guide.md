# Construire le rapport Power BI

Le modèle est prêt : tables, relations et mesures. Il reste à placer les visuels sur trois pages.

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

| Visuel | Champs |
|---|---|
| 4 cartes | `Transactions`, `Montant (FCFA)`, `Frais (FCFA)`, `Taux d'échec` |
| Courbe | axe `calendar[date_day]`, valeur `Transactions` |
| Barres | axe `transactions[transaction_type]`, valeur `Montant (FCFA)` |
| Segment | `calendar[date_day]`, entre deux dates |

## Page « Régions et agents »

| Visuel | Champs |
|---|---|
| Barres triées | axe `customers[region]`, valeur `Montant (FCFA)` |
| Barres | axe `agents[tier]`, valeur `Transactions`, filtre : exclure `Inconnu` et `Sans objet` |
| 2 cartes | `Agents actifs`, `Part d'agents inconnus` |
| Barres | axe `customers[age_band]`, valeur `Clients actifs` |

La région est la **dernière** région connue du client, pas celle du jour de l'opération.

## Page « Qualité des données »

| Visuel | Champs |
|---|---|
| 3 cartes | `Contrôles exécutés`, `Taux de réussite des contrôles`, `Dernier contrôle (UTC)` |
| Barres empilées | axe `quality_checks[layer]`, légende `outcome`, valeur `Contrôles exécutés` |
| Tableau | `checked_at`, `layer`, `check_name`, `outcome`, `measured_value` |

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
