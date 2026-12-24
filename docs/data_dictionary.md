<!-- Fichier généré par export-catalog-docs : ne pas modifier à la main. -->

# Dictionnaire de données

## bronze.agents

Photos quotidiennes des agents, telles que reçues. Classification : `personal`.

| Colonne | Type | Description | Classification | Masquée |
|---|---|---|---|---|
| `snapshot_date` | date | Jour de la photo. | internal |  |
| `agent_id` | string | Identifiant de l'agent. | personal |  |
| `first_name` | string | Prénom. Masqué en silver sans habilitation. | personal |  |
| `last_name` | string | Nom. Masqué en silver sans habilitation. | personal |  |
| `phone_number` | string | Numéro de téléphone. Masqué en silver sans habilitation. | personal |  |
| `region` | string | Région du Sénégal. | internal |  |
| `tier` | string | Niveau commercial de l'agent : bronze, silver ou gold. | internal |  |
| `status` | string | Statut de l'agent : active ou suspended. | internal |  |
| `opened_date` | date | Date d'ouverture du point de service. | internal |  |
| `ingestion_date` | date | Jour de livraison du fichier. | internal |  |
| `_source_file` | string | Fichier d'origine dans le volume. | internal |  |
| `_source_row` | bigint | Position de la ligne dans le fichier d'origine. | internal |  |
| `_ingested_at` | timestamp | Date de chargement en bronze. | internal |  |

## bronze.customers

Photos quotidiennes des clients, telles que reçues. Classification : `personal`.

| Colonne | Type | Description | Classification | Masquée |
|---|---|---|---|---|
| `snapshot_date` | date | Jour de la photo. | internal |  |
| `customer_id` | string | Identifiant du client. | personal |  |
| `first_name` | string | Prénom. Masqué en silver sans habilitation. | personal |  |
| `last_name` | string | Nom. Masqué en silver sans habilitation. | personal |  |
| `phone_number` | string | Numéro de téléphone. Masqué en silver sans habilitation. | personal |  |
| `birth_date` | date | Date de naissance. Gold n'en garde qu'une tranche d'âge. | personal |  |
| `region` | string | Région du Sénégal. | internal |  |
| `kyc_level` | string | Niveau de vérification d'identité : basic, standard ou full. | internal |  |
| `status` | string | Statut du compte : active ou suspended. | internal |  |
| `signup_date` | date | Date d'inscription du client. | internal |  |
| `ingestion_date` | date | Jour de livraison du fichier. | internal |  |
| `_source_file` | string | Fichier d'origine dans le volume. | internal |  |
| `_source_row` | bigint | Position de la ligne dans le fichier d'origine. | internal |  |
| `_ingested_at` | timestamp | Date de chargement en bronze. | internal |  |

## bronze.transactions

Transactions telles que reçues, doublons et retards compris. Une ligne par ligne de fichier. Classification : `personal`.

| Colonne | Type | Description | Classification | Masquée |
|---|---|---|---|---|
| `transaction_id` | string | Identifiant de la transaction. | internal |  |
| `transaction_type` | string | Type d'opération : deposit, withdrawal, transfer ou merchant_payment. | internal |  |
| `status` | string | Résultat de l'opération : success ou failed. | internal |  |
| `amount_xof` | bigint | Montant en francs CFA, entier. | internal |  |
| `fee_xof` | bigint | Frais en francs CFA, entier. | internal |  |
| `customer_id` | string | Identifiant du client. | personal |  |
| `agent_id` | string | Identifiant de l'agent. | personal |  |
| `recipient_customer_id` | string | Client destinataire, pour un transfert. | personal |  |
| `merchant_id` | string | Marchand, pour un paiement marchand. | internal |  |
| `occurred_at` | timestamp | Moment de l'opération, en UTC. | internal |  |
| `ingestion_date` | date | Jour de livraison du fichier. | internal |  |
| `_source_file` | string | Fichier d'origine dans le volume. | internal |  |
| `_source_row` | bigint | Position de la ligne dans le fichier d'origine. | internal |  |
| `_ingested_at` | timestamp | Date de chargement en bronze. | internal |  |

## silver.agents

Historique des agents. Une ligne par agent et par jour. Classification : `personal`.

| Colonne | Type | Description | Classification | Masquée |
|---|---|---|---|---|
| `snapshot_date` | date | Jour de la photo. | internal |  |
| `agent_id` | string | Identifiant de l'agent. | personal |  |
| `first_name` | string | Prénom. Masqué en silver sans habilitation. | personal | oui |
| `last_name` | string | Nom. Masqué en silver sans habilitation. | personal | oui |
| `phone_number` | string | Numéro de téléphone. Masqué en silver sans habilitation. | personal | oui |
| `region` | string | Région du Sénégal. | internal |  |
| `tier` | string | Niveau commercial de l'agent : bronze, silver ou gold. | internal |  |
| `status` | string | Statut de l'agent : active ou suspended. | internal |  |
| `opened_date` | date | Date d'ouverture du point de service. | internal |  |
| `_processed_at` | timestamp | Date de traitement en silver. | internal |  |

## silver.customers

Dernier état connu des clients. Une ligne par client. Classification : `personal`.

| Colonne | Type | Description | Classification | Masquée |
|---|---|---|---|---|
| `snapshot_date` | date | Jour de la photo. | internal |  |
| `customer_id` | string | Identifiant du client. | personal |  |
| `first_name` | string | Prénom. Masqué en silver sans habilitation. | personal | oui |
| `last_name` | string | Nom. Masqué en silver sans habilitation. | personal | oui |
| `phone_number` | string | Numéro de téléphone. Masqué en silver sans habilitation. | personal | oui |
| `birth_date` | date | Date de naissance. Gold n'en garde qu'une tranche d'âge. | personal |  |
| `region` | string | Région du Sénégal. | internal |  |
| `kyc_level` | string | Niveau de vérification d'identité : basic, standard ou full. | internal |  |
| `status` | string | Statut du compte : active ou suspended. | internal |  |
| `signup_date` | date | Date d'inscription du client. | internal |  |
| `_processed_at` | timestamp | Date de traitement en silver. | internal |  |

## silver.transactions

Transactions valides et dédoublonnées. Une ligne par transaction_id. Classification : `personal`.

| Colonne | Type | Description | Classification | Masquée |
|---|---|---|---|---|
| `transaction_id` | string | Identifiant de la transaction. | internal |  |
| `transaction_type` | string | Type d'opération : deposit, withdrawal, transfer ou merchant_payment. | internal |  |
| `status` | string | Résultat de l'opération : success ou failed. | internal |  |
| `amount_xof` | bigint | Montant en francs CFA, entier. | internal |  |
| `fee_xof` | bigint | Frais en francs CFA, entier. | internal |  |
| `customer_id` | string | Identifiant du client. | personal |  |
| `agent_id` | string | Identifiant de l'agent. | personal |  |
| `recipient_customer_id` | string | Client destinataire, pour un transfert. | personal |  |
| `merchant_id` | string | Marchand, pour un paiement marchand. | internal |  |
| `occurred_at` | timestamp | Moment de l'opération, en UTC. | internal |  |
| `is_agent_missing` | boolean | Vrai si un dépôt ou un retrait n'indique pas son agent. | internal |  |
| `ingestion_date` | date | Jour de livraison du fichier. | internal |  |
| `_source_file` | string | Fichier d'origine dans le volume. | internal |  |
| `_source_row` | bigint | Position de la ligne dans le fichier d'origine. | internal |  |
| `_processed_at` | timestamp | Date de traitement en silver. | internal |  |

## silver.transactions_rejected

Transactions invalides, avec les motifs de rejet. Une ligne par ligne de fichier. Classification : `personal`.

| Colonne | Type | Description | Classification | Masquée |
|---|---|---|---|---|
| `transaction_id` | string | Identifiant de la transaction. | internal |  |
| `transaction_type` | string | Type d'opération : deposit, withdrawal, transfer ou merchant_payment. | internal |  |
| `status` | string | Résultat de l'opération : success ou failed. | internal |  |
| `amount_xof` | bigint | Montant en francs CFA, entier. | internal |  |
| `fee_xof` | bigint | Frais en francs CFA, entier. | internal |  |
| `customer_id` | string | Identifiant du client. | personal |  |
| `agent_id` | string | Identifiant de l'agent. | personal |  |
| `recipient_customer_id` | string | Client destinataire, pour un transfert. | personal |  |
| `merchant_id` | string | Marchand, pour un paiement marchand. | internal |  |
| `occurred_at` | timestamp | Moment de l'opération, en UTC. | internal |  |
| `rejection_reasons` | array<string> | Motifs de rejet de la ligne. | internal |  |
| `ingestion_date` | date | Jour de livraison du fichier. | internal |  |
| `_source_file` | string | Fichier d'origine dans le volume. | internal |  |
| `_source_row` | bigint | Position de la ligne dans le fichier d'origine. | internal |  |
| `_processed_at` | timestamp | Date de traitement en silver. | internal |  |

## gold.agg_daily_region_transaction_type

Activité quotidienne par région du client et type d'opération. Classification : `internal`.

| Colonne | Type | Description | Classification | Masquée |
|---|---|---|---|---|
| `transaction_date` | date | Jour des opérations, en UTC. | internal |  |
| `region` | string | Dernière région connue du client. | internal |  |
| `transaction_type` | string | Type d'opération. | internal |  |
| `transaction_count` | bigint | Nombre d'opérations, échecs compris. | internal |  |
| `success_count` | bigint | Nombre d'opérations réussies. | internal |  |
| `failed_count` | bigint | Nombre d'opérations échouées. | internal |  |
| `amount_xof` | bigint | Montant des opérations réussies, en francs CFA. | internal |  |
| `fee_xof` | bigint | Frais des opérations réussies, en francs CFA. | internal |  |

## gold.dim_agent

Agents en SCD de type 2. Une ligne par version, plus deux lignes techniques. Classification : `personal`.

| Colonne | Type | Description | Classification | Masquée |
|---|---|---|---|---|
| `agent_key` | string | Clé d'une version d'agent. Vaut unknown ou not_applicable pour les lignes techniques. | personal |  |
| `agent_id` | string | Identifiant de l'agent chez l'opérateur, commun à toutes ses versions. | personal |  |
| `region` | string | Région de l'agent pendant cette version. | internal |  |
| `tier` | string | Niveau commercial de l'agent pendant cette version. | internal |  |
| `status` | string | Statut de l'agent pendant cette version. | internal |  |
| `opened_date` | date | Date d'ouverture du point de service. | internal |  |
| `valid_from` | date | Premier jour de validité, inclus. | internal |  |
| `valid_to` | date | Fin de validité, exclue. 9999-12-31 pour la version courante. | internal |  |
| `is_current` | boolean | Vrai pour la version en cours. | internal |  |

## gold.dim_customer

Clients, dernier état connu, sans nom, téléphone ni date de naissance. Classification : `personal`.

| Colonne | Type | Description | Classification | Masquée |
|---|---|---|---|---|
| `customer_id` | string | Identifiant du client. | personal |  |
| `region` | string | Dernière région connue du client. | internal |  |
| `kyc_level` | string | Niveau de vérification d'identité. | internal |  |
| `status` | string | Statut du compte. | internal |  |
| `signup_date` | date | Date d'inscription. | internal |  |
| `age_band` | string | Tranche d'âge à la date de l'état, à la place de la date de naissance. | internal |  |
| `state_date` | date | Jour de la photo dont provient cet état. | internal |  |

## gold.dim_date

Calendrier. Une ligne par jour. Classification : `public`.

| Colonne | Type | Description | Classification | Masquée |
|---|---|---|---|---|
| `date_day` | date | Jour, clé de la dimension. | public |  |
| `year` | int | Année. | public |  |
| `quarter` | int | Trimestre, de 1 à 4. | public |  |
| `month` | int | Mois, de 1 à 12. | public |  |
| `month_name` | string | Nom du mois en français. | public |  |
| `day_of_week` | int | Jour de la semaine, de 1 (lundi) à 7 (dimanche). | public |  |
| `day_name` | string | Nom du jour en français. | public |  |
| `is_weekend` | boolean | Vrai le samedi et le dimanche. | public |  |

## gold.fact_transaction

Table de faits. Une ligne par transaction, réussie ou échouée. Classification : `personal`.

| Colonne | Type | Description | Classification | Masquée |
|---|---|---|---|---|
| `transaction_id` | string | Identifiant de la transaction. | internal |  |
| `transaction_date` | date | Jour de l'opération, en UTC. | internal |  |
| `occurred_at` | timestamp | Moment de l'opération, en UTC. | internal |  |
| `transaction_type` | string | Type d'opération. | internal |  |
| `status` | string | Résultat de l'opération, success ou failed. | internal |  |
| `customer_id` | string | Client à l'origine de l'opération. | personal |  |
| `recipient_customer_id` | string | Client destinataire, pour un transfert. | personal |  |
| `merchant_id` | string | Marchand, pour un paiement marchand. | internal |  |
| `agent_key` | string | Version de l'agent valable le jour de l'opération. | personal |  |
| `amount_xof` | bigint | Montant en francs CFA, entier. | internal |  |
| `fee_xof` | bigint | Frais en francs CFA, entier. | internal |  |
| `silver_processed_at` | timestamp | Date de traitement en silver, repère du chargement incrémental. | internal |  |

## quality.check_results

Historique des contrôles Soda. Une ligne par exécution et par contrôle. Classification : `internal`.

| Colonne | Type | Description | Classification | Masquée |
|---|---|---|---|---|
| `run_id` | string | Exécution du job Databricks. | internal |  |
| `layer` | string | Couche contrôlée. | internal |  |
| `table_name` | string | Table contrôlée. | internal |  |
| `check_name` | string | Nom du contrôle. | internal |  |
| `outcome` | string | Résultat : pass, warn, fail ou error. | internal |  |
| `measured_value` | double | Valeur mesurée par le contrôle. | internal |  |
| `period_start` | date | Premier jour contrôlé. | internal |  |
| `period_end` | date | Dernier jour contrôlé, inclus. | internal |  |
| `checked_at` | timestamp | Date du contrôle. | internal |  |

## governance.pii_readers

Comptes habilités à lire les données personnelles en clair. Classification : `personal`.

| Colonne | Type | Description | Classification | Masquée |
|---|---|---|---|---|
| `principal` | string | Compte autorisé à lire noms et téléphones en clair. | personal |  |
