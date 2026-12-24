<!-- Fichier généré par export-catalog-docs : ne pas modifier à la main. -->

# Lignage

Liens enregistrés par Unity Catalog.

```mermaid
flowchart LR
    bronze.agents --> silver.agents
    bronze.customers --> silver.customers
    bronze.transactions --> silver.transactions
    bronze.transactions --> silver.transactions_rejected
    gold.dim_agent --> gold.fact_transaction
    gold.dim_customer --> gold.agg_daily_region_transaction_type
    gold.fact_transaction --> gold.agg_daily_region_transaction_type
    silver.agents --> gold.dim_agent
    silver.customers --> gold.dim_customer
    silver.transactions --> gold.fact_transaction
```

| Passage | Transformation |
|---|---|
| bronze → silver | Typage, contrôles, déduplication ; noms et téléphones masqués. |
| silver → gold | Modèle en étoile ; noms, téléphones et dates de naissance abandonnés. |
| gold → gold | Clés des versions d'agents et agrégats quotidiens. |
