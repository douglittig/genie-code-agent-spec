# Databricks notebook source
# Incluído pelos outros notebooks com %run ./_caminho. Põe fabrica/ no sys.path, a partir
# da pasta do notebook: funciona no Git Folder, nos arquivos do bundle e no checkout do
# Git remoto de um job (o E11 confere este último).
import os
import sys

FABRICA = os.path.abspath(os.path.join(os.getcwd(), ".."))
RAIZ = os.path.dirname(FABRICA)
if FABRICA not in sys.path:
    sys.path.insert(0, FABRICA)
