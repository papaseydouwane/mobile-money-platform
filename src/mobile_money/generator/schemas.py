"""Schémas Parquet explicites : le contrat de données avec la couche bronze."""

import pyarrow as pa

UTC_TIMESTAMP = pa.timestamp("us", tz="UTC")


def _required(name: str, type_: pa.DataType) -> pa.Field:
    return pa.field(name, type_, nullable=False)


CUSTOMERS = pa.schema(
    [
        _required("snapshot_date", pa.date32()),
        _required("customer_id", pa.string()),
        _required("first_name", pa.string()),
        _required("last_name", pa.string()),
        _required("phone_number", pa.string()),
        _required("birth_date", pa.date32()),
        _required("region", pa.string()),
        _required("kyc_level", pa.string()),
        _required("status", pa.string()),
        _required("signup_date", pa.date32()),
    ]
)

AGENTS = pa.schema(
    [
        _required("snapshot_date", pa.date32()),
        _required("agent_id", pa.string()),
        _required("first_name", pa.string()),
        _required("last_name", pa.string()),
        _required("phone_number", pa.string()),
        _required("region", pa.string()),
        _required("tier", pa.string()),
        _required("status", pa.string()),
        _required("opened_date", pa.date32()),
    ]
)

# Montants en entiers de francs CFA (XOF), qui n'a pas de centimes en usage.
TRANSACTIONS = pa.schema(
    [
        _required("transaction_id", pa.string()),
        _required("transaction_type", pa.string()),
        _required("status", pa.string()),
        _required("amount_xof", pa.int64()),
        _required("fee_xof", pa.int64()),
        _required("customer_id", pa.string()),
        # Renseigné pour deposit et withdrawal, sauf défaut volontaire.
        pa.field("agent_id", pa.string()),
        # Renseigné pour transfer uniquement.
        pa.field("recipient_customer_id", pa.string()),
        # Renseigné pour merchant_payment uniquement.
        pa.field("merchant_id", pa.string()),
        _required("occurred_at", UTC_TIMESTAMP),
    ]
)

FRAUD_LABELS = pa.schema(
    [
        _required("transaction_id", pa.string()),
        _required("fraud_scenario", pa.string()),
    ]
)
