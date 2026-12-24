"""Description et classification de chaque colonne de bronze, silver et quality."""

from mobile_money.lakehouse.tables import INTERNAL, PERSONAL, Table

# Une donnée est personnelle si elle désigne une personne, même indirectement par un identifiant.
COLUMNS = {
    # Transactions
    "transaction_id": ("Identifiant de la transaction.", INTERNAL),
    "transaction_type": (
        "Type d'opération : deposit, withdrawal, transfer ou merchant_payment.",
        INTERNAL,
    ),
    "amount_xof": ("Montant en francs CFA, entier.", INTERNAL),
    "fee_xof": ("Frais en francs CFA, entier.", INTERNAL),
    "recipient_customer_id": ("Client destinataire, pour un transfert.", PERSONAL),
    "merchant_id": ("Marchand, pour un paiement marchand.", INTERNAL),
    "occurred_at": ("Moment de l'opération, en UTC.", INTERNAL),
    "is_agent_missing": ("Vrai si un dépôt ou un retrait n'indique pas son agent.", INTERNAL),
    "rejection_reasons": ("Motifs de rejet de la ligne.", INTERNAL),
    # Personnes
    "customer_id": ("Identifiant du client.", PERSONAL),
    "agent_id": ("Identifiant de l'agent.", PERSONAL),
    "first_name": ("Prénom. Masqué en silver sans habilitation.", PERSONAL),
    "last_name": ("Nom. Masqué en silver sans habilitation.", PERSONAL),
    "phone_number": ("Numéro de téléphone. Masqué en silver sans habilitation.", PERSONAL),
    "birth_date": ("Date de naissance. Gold n'en garde qu'une tranche d'âge.", PERSONAL),
    "region": ("Région du Sénégal.", INTERNAL),
    "tier": ("Niveau commercial de l'agent : bronze, silver ou gold.", INTERNAL),
    "kyc_level": ("Niveau de vérification d'identité : basic, standard ou full.", INTERNAL),
    "signup_date": ("Date d'inscription du client.", INTERNAL),
    "opened_date": ("Date d'ouverture du point de service.", INTERNAL),
    "snapshot_date": ("Jour de la photo.", INTERNAL),
    # Traçabilité
    "ingestion_date": ("Jour de livraison du fichier.", INTERNAL),
    "_source_file": ("Fichier d'origine dans le volume.", INTERNAL),
    "_source_row": ("Position de la ligne dans le fichier d'origine.", INTERNAL),
    "_ingested_at": ("Date de chargement en bronze.", INTERNAL),
    "_processed_at": ("Date de traitement en silver.", INTERNAL),
    # Contrôles de qualité
    "run_id": ("Exécution du job Databricks.", INTERNAL),
    "layer": ("Couche contrôlée.", INTERNAL),
    "table_name": ("Table contrôlée.", INTERNAL),
    "check_name": ("Nom du contrôle.", INTERNAL),
    "outcome": ("Résultat : pass, warn, fail ou error.", INTERNAL),
    "measured_value": ("Valeur mesurée par le contrôle.", INTERNAL),
    "period_start": ("Premier jour contrôlé.", INTERNAL),
    "period_end": ("Dernier jour contrôlé, inclus.", INTERNAL),
    "checked_at": ("Date du contrôle.", INTERNAL),
}

_STATUS = {
    "agents": ("Statut de l'agent : active ou suspended.", INTERNAL),
    "customers": ("Statut du compte : active ou suspended.", INTERNAL),
}


def describe(table: Table, column: str) -> tuple[str, str]:
    if column == "status":
        return _STATUS.get(table.name, ("Résultat de l'opération : success ou failed.", INTERNAL))
    return COLUMNS[column]
