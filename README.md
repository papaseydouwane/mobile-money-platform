# Plateforme de données mobile money

Lakehouse d'un opérateur de mobile money fictif, de la génération des données au rapport.
Toutes les données sont inventées : aucune ne provient d'un vrai client ou opérateur.

## Avancement

| Lot | Contenu | État |
|---|---|---|
| 1 | Socle et génération | Terminé |
| 2 | Bronze et silver | À venir |
| 3 | Gold avec dbt | À venir |
| 4 | Qualité et gouvernance | À venir |
| 5 | Orchestration | À venir |
| 6 | Restitution et CI | À venir |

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

## Développer

```shell
uv run ruff format .
uv run ruff check .
uv run pytest
```

Les choix structurants sont consignés dans [docs/decisions.md](docs/decisions.md).
