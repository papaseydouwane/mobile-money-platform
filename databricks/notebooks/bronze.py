# Databricks notebook source
# Charge la couche bronze pour une période. Rejouable : un second passage n'ajoute rien.

import datetime as dt
import json
import sys

sys.path.insert(0, dbutils.widgets.get("source_path"))

from mobile_money.lakehouse.bronze import load_bronze

# COMMAND ----------

counts = load_bronze(
    spark,
    dbutils.widgets.get("catalog"),
    dt.date.fromisoformat(dbutils.widgets.get("start")),
    dt.date.fromisoformat(dbutils.widgets.get("end")),
)
dbutils.notebook.exit(json.dumps(counts))
