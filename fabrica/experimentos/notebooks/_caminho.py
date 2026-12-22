# Databricks notebook source
# Incluído com %run ./_caminho: põe fabrica/ no sys.path (experimentos/notebooks/ → fabrica/).
import os
import sys

FABRICA = os.path.abspath(os.path.join(os.getcwd(), "..", ".."))
RAIZ = os.path.dirname(FABRICA)
if FABRICA not in sys.path:
    sys.path.insert(0, FABRICA)
