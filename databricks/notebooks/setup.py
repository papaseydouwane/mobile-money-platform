# Databricks notebook source
# Crée schémas, volume et tables, puis applique masques, descriptions et tags. Rejouable.

import sys
from pathlib import Path

# Le dossier vient du notebook, jamais d'un paramètre : sinon, qui lance le job choisirait le code.
sys.path.insert(0, str(Path.cwd().parents[1] / "src"))

from mobile_money.lakehouse.governance import apply_governance
from mobile_money.lakehouse.tables import setup_statements

# COMMAND ----------

catalog = dbutils.widgets.get("catalog")
for statement in setup_statements(catalog):
    spark.sql(statement)

# COMMAND ----------

dbutils.notebook.exit(f"{apply_governance(spark, catalog)} corrections de gouvernance")
