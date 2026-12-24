# Databricks notebook source
# Contrôle une couche avec Soda Core. Un échec arrête le job : la couche suivante n'est pas chargée.

# COMMAND ----------

# MAGIC %pip install --quiet soda-core-spark-df==3.5.4

# COMMAND ----------

import datetime as dt
import json
import sys
from pathlib import Path

# Le dossier vient du notebook, jamais d'un paramètre : sinon, qui lance le job choisirait le code.
root = Path.cwd().parents[1]
sys.path.insert(0, str(root / "src"))

from mobile_money.lakehouse.quality import check_layer

# COMMAND ----------

counts = check_layer(
    spark,
    dbutils.widgets.get("catalog"),
    dbutils.widgets.get("layer"),
    dt.date.fromisoformat(dbutils.widgets.get("start")),
    dt.date.fromisoformat(dbutils.widgets.get("end")),
    root / "quality",
    dbutils.widgets.get("run_id"),
)
dbutils.notebook.exit(json.dumps(counts))
