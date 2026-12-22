# Databricks notebook source
# E11, parte 1 · Gate de teste, de Git remoto fixado num commit, no job que roda como <sp_agente>.
# Prova três coisas que o degrau 1 assume: o notebook acha o núcleo (fabrica_core) a partir
# do checkout do Git remoto; o exit sai como JSON; o task value chega na tarefa seguinte.

# COMMAND ----------

# MAGIC %run ./_caminho

# COMMAND ----------

import json
import os

import fabrica_core

saida = {"experimento": "E11", "gate": "e11_gate", "versao_fabrica": fabrica_core.__version__,
         "cwd": os.getcwd(), "fabrica_no_path": FABRICA, "ambiente_existe": os.path.isdir(os.path.join(RAIZ, "ambiente"))}
dbutils.jobs.taskValues.set(key="marca", value="e11-ok")
print(json.dumps(saida, indent=2))

# COMMAND ----------

dbutils.notebook.exit(json.dumps(saida))
