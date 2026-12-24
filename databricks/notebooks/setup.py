# Databricks notebook source
# Crée les schémas, le volume et les tables. Rejouable sans risque.

import sys

sys.path.insert(0, dbutils.widgets.get("source_path"))

from mobile_money.lakehouse.tables import setup_statements

# COMMAND ----------

for statement in setup_statements(dbutils.widgets.get("catalog")):
    spark.sql(statement)
