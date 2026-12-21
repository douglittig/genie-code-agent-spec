"""Confere o que só quebraria no workspace: nome de função do núcleo citado num notebook
que não existe, e os modelos de `ambiente/` que não carregam depois de preenchidos."""

import ast
import importlib
import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path

from tests import base  # noqa: F401
from fabrica_core import config

FABRICA = Path(__file__).resolve().parents[1]
NOTEBOOKS = sorted((FABRICA / "notebooks").glob("*.py")) + sorted((FABRICA / "experimentos" / "notebooks").glob("*.py"))
EXEMPLOS = FABRICA / "exemplos" / "ambiente"


def _codigo(nb):
    # `# MAGIC %run` vira comentário; o resto é Python.
    return nb.read_text(encoding="utf-8")


class Notebooks(unittest.TestCase):
    def test_sao_notebooks_fonte(self):
        for nb in NOTEBOOKS:
            self.assertTrue(_codigo(nb).startswith("# Databricks notebook source\n"), nb.name)

    def test_chamadas_ao_nucleo_existem(self):
        for nb in NOTEBOOKS:
            arvore = ast.parse(_codigo(nb), filename=str(nb))
            modulos = {}
            for no in ast.walk(arvore):
                if isinstance(no, ast.ImportFrom) and no.module and no.module.startswith("fabrica_core"):
                    for a in no.names:
                        nome = f"{no.module}.{a.name}" if no.module == "fabrica_core" else no.module
                        alvo = importlib.import_module(nome) if no.module == "fabrica_core" else \
                            getattr(importlib.import_module(no.module), a.name)
                        modulos[a.asname or a.name] = alvo
            for no in ast.walk(arvore):
                if isinstance(no, ast.Attribute) and isinstance(no.value, ast.Name) and no.value.id in modulos:
                    alvo = modulos[no.value.id]
                    if hasattr(alvo, "__file__"):
                        self.assertTrue(hasattr(alvo, no.attr), f"{nb.name}: {no.value.id}.{no.attr} não existe")


class Exemplos(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        (self.dir / "fabrica").mkdir()
        shutil.copytree(EXEMPLOS, self.dir / "ambiente")

    def tearDown(self):
        shutil.rmtree(self.dir)

    def test_jsons_validos(self):
        for f in EXEMPLOS.glob("*.json"):
            json.loads(f.read_text(encoding="utf-8"))

    def test_placeholder_recusado_e_preenchido_carrega(self):
        with self.assertRaisesRegex(ValueError, "placeholder"):
            config.carrega(self.dir)
        arq = self.dir / "ambiente" / "variaveis.json"
        texto = re.sub(r'"<[^">]+>"', '"x"', arq.read_text(encoding="utf-8"))
        arq.write_text(texto, encoding="utf-8")
        cfg = config.carrega(self.dir)
        self.assertEqual(cfg["fases_habilitadas"], ["triagem"])
        with self.assertRaisesRegex(ValueError, "job_a.id"):  # vazio até o Job A existir
            config.job_a(cfg)
        import bundle_vars
        linhas = bundle_vars.exports(cfg)
        self.assertIn("export BUNDLE_VAR_sp_entrega=x", linhas)
        with self.assertRaisesRegex(ValueError, "bundle.node_type_id"):
            bundle_vars.exports({**cfg, "bundle": {"sp_entrega": "x", "sp_deploy": "x"}})
        self.assertEqual(config.raiz_do_repo(self.dir / "fabrica"), self.dir.resolve())

    def test_gitignore_protege_ambiente(self):
        # No framework, a CI confere também que `ambiente/` não está versionado (fabrica.yml).
        ignorado = (FABRICA.parent / ".gitignore").read_text(encoding="utf-8").splitlines()
        self.assertIn("/ambiente/", ignorado)


class Sql(unittest.TestCase):
    def test_ddl_do_roteiro_bate_com_o_codigo(self):
        from fabrica_core import execucoes, linha_base
        sql = (FABRICA / "degraus" / "sql" / "0_tabelas.sql").read_text(encoding="utf-8")
        self.assertIn(execucoes.ddl("<catalogo_dev>.fabrica.execucoes"), sql)
        self.assertIn(linha_base.ddl("<catalogo_dev>.fabrica.linha_base"), sql)


if __name__ == "__main__":
    unittest.main()
