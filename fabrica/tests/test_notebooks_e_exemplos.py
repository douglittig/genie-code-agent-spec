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
JOBS_JSON = [FABRICA / "degraus" / "jobs" / "job_a.json", *sorted((FABRICA / "experimentos" / "jobs").glob("*.json"))]


def _codigo(nb):
    # `# MAGIC %run` vira comentário; o resto é Python.
    return nb.read_text(encoding="utf-8")


class Notebooks(unittest.TestCase):
    def test_sao_notebooks_fonte(self):
        for nb in NOTEBOOKS:
            self.assertTrue(_codigo(nb).startswith("# Databricks notebook source\n"), nb.name)

    def test_exit_fica_fora_da_celula_que_imprime(self):
        # O exit toma o lugar da saída da célula: o que ela imprimiu não aparece no run.
        for p in NOTEBOOKS:
            for celula in p.read_text(encoding="utf-8").split("# COMMAND ----------"):
                with self.subTest(p.name):
                    self.assertFalse("notebook.exit(" in celula and "print(" in celula)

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
        for f in EXEMPLOS.rglob("*.json"):
            json.loads(f.read_text(encoding="utf-8"))

    def test_placeholder_recusado_e_preenchido_carrega(self):
        with self.assertRaisesRegex(ValueError, "placeholder"):
            config.carrega(self.dir)
        arq = self.dir / "ambiente" / "variaveis.json"
        texto = re.sub(r"<[^<>]+>", "x", arq.read_text(encoding="utf-8"))
        arq.write_text(texto, encoding="utf-8")
        cfg = config.carrega(self.dir)
        self.assertEqual(cfg["fases_habilitadas"], ["triagem"])
        with self.assertRaisesRegex(ValueError, "job_a.id"):  # vazio até o Job A existir
            config.job_a(cfg)
        self.assertEqual(config.job_a_run_as(cfg), "x")
        with self.assertRaisesRegex(ValueError, "job_a.run_as"):
            config.job_a_run_as({"job_a": {"id": "1"}})
        import bundle_vars
        linhas = bundle_vars.exports(cfg)
        self.assertIn("export BUNDLE_VAR_sp_entrega=x", linhas)
        with self.assertRaisesRegex(ValueError, "bundle.node_type_id"):
            bundle_vars.exports({**cfg, "bundle": {"sp_entrega": "x", "sp_deploy": "x", "grupo_operacao": "x", "aviso_email": "x"}})
        self.assertEqual(config.raiz_do_repo(self.dir / "fabrica"), self.dir.resolve())

    def test_placeholder_dentro_de_url_de_lista_e_em_outro_json(self):
        arq = self.dir / "ambiente" / "variaveis.json"
        limpo = json.loads(re.sub(r"<[^<>]+>", "x", arq.read_text(encoding="utf-8")))
        for caminho, muda in (("jira.host", lambda c: c["jira"].update(host="https://<site>.atlassian.net")),
                              ("jira.autores_permitidos.0", lambda c: c["jira"].update(autores_permitidos=["<conta>"]))):
            cfg = json.loads(json.dumps(limpo))
            muda(cfg)
            arq.write_text(json.dumps(cfg), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, caminho):
                config.carrega(self.dir)
        with self.assertRaisesRegex(ValueError, "critica.ativos.0"):
            config.carrega(self.dir, "classes.json")

    def test_gitignore_protege_ambiente(self):
        # No framework, a CI confere também que `ambiente/` não está versionado (fabrica.yml).
        ignorado = (FABRICA.parent / ".gitignore").read_text(encoding="utf-8").splitlines()
        self.assertIn("/ambiente/", ignorado)


class Compute(unittest.TestCase):
    """D10: todo job em cluster clássico, e o gate num cluster que o agente nunca usa. Tarefa de
    notebook sem `job_cluster_key` roda em serverless sem avisar."""

    def test_tarefas_dos_json_em_job_cluster(self):
        for arq in JOBS_JSON:
            job = json.loads(arq.read_text(encoding="utf-8"))
            clusters = {c["job_cluster_key"] for c in job["job_clusters"]}
            self.assertNotIn("environments", job, arq.name)
            for t in job["tasks"]:
                self.assertIn(t.get("job_cluster_key"), clusters, f"{arq.name}: {t['task_key']}")

    def test_um_modelo_de_cluster_so(self):
        # O perfil `singleNode` no spark_conf é recusado junto com um modo de acesso; quem pede um nó
        # só é `is_single_node`. Sem `policy_id`, o SP que roda o job não pode criar o cluster e o run
        # cai antes de começar. Os cinco arquivos têm de mudar juntos.
        modelo = {"kind": "CLASSIC_PREVIEW", "is_single_node": True, "data_security_mode": "USER_ISOLATION"}
        for arq in JOBS_JSON:
            for c in json.loads(arq.read_text(encoding="utf-8"))["job_clusters"]:
                self.assertIn("policy_id", c["new_cluster"], f"{arq.name}: {c['job_cluster_key']}")
                fixo = {k: v for k, v in c["new_cluster"].items() if k not in ("spark_version", "node_type_id", "policy_id")}
                self.assertEqual(fixo, modelo, f"{arq.name}: {c['job_cluster_key']}")
        for arq in (FABRICA / "resources").glob("*.job.yml"):
            bloco = re.search(r"(?m)^          new_cluster:\n((?: {12}.*\n)+)", arq.read_text(encoding="utf-8")).group(1)
            campos = dict(l.strip().split(": ", 1) for l in bloco.splitlines())
            self.assertIn("policy_id", campos, arq.name)
            fixo = {k: json.loads(v) if v == "true" else v for k, v in campos.items()
                    if k not in ("spark_version", "node_type_id", "policy_id")}
            self.assertEqual(fixo, modelo, arq.name)

    def test_gate_do_job_a_nao_divide_cluster(self):
        job = json.loads((FABRICA / "degraus" / "jobs" / "job_a.json").read_text(encoding="utf-8"))
        usa = {t["task_key"]: t["job_cluster_key"] for t in job["tasks"]}
        self.assertEqual([k for k, c in usa.items() if c == usa["gate_contrato"]], ["gate_contrato"])

    def test_jobs_do_bundle_em_job_cluster(self):
        # Sem YAML na biblioteca padrão: conta as tarefas e as que apontam para o cluster do job.
        for arq in (FABRICA / "resources").glob("*.job.yml"):
            texto = arq.read_text(encoding="utf-8")
            tarefas = len(re.findall(r"^\s+- task_key:", texto, re.M))
            em_cluster = len(re.findall(r"^\s+job_cluster_key: classico$", texto, re.M))
            self.assertTrue(tarefas and tarefas == em_cluster, arq.name)


class Bundle(unittest.TestCase):
    """Sem YAML na biblioteca padrão: confere por texto o que já quebrou no deploy."""

    def test_ambiente_entra_apesar_do_gitignore(self):
        texto = (FABRICA / "databricks.yml").read_text(encoding="utf-8")
        self.assertRegex(texto, r"(?m)^  include:\n    - \.\./ambiente/\*\*$")

    def test_texto_de_issue_nao_vai_no_deploy(self):
        texto = (FABRICA / "databricks.yml").read_text(encoding="utf-8")
        self.assertRegex(texto, r"(?m)^    - \.\./ambiente/evals/\*\*$")
        self.assertGreater(texto.index("../ambiente/evals/**"), texto.index("\n  exclude:"))

    def test_versao_do_prompt_nao_e_declarada_a_mao(self):
        # Sai do commit, no gate. Um parâmetro com o número velho faria a linha de execucoes mentir.
        self.assertNotIn("versao_prompt", (FABRICA / "degraus" / "jobs" / "job_a.json").read_text(encoding="utf-8"))

    def test_variaveis_do_modelo_existem_no_bundle(self):
        texto = (FABRICA / "databricks.yml").read_text(encoding="utf-8")
        bloco = texto.split("\nvariables:\n", 1)[1].split("\ntargets:\n", 1)[0]
        declaradas = set(re.findall(r"(?m)^  (\w+):$", bloco))
        modelo = json.loads((EXEMPLOS / "variaveis.json").read_text(encoding="utf-8"))["bundle"]
        self.assertEqual(set(modelo), declaradas)

    def test_jobs_com_schedule_nascem_pausados(self):
        modelo = json.loads((EXEMPLOS / "variaveis.json").read_text(encoding="utf-8"))["bundle"]
        texto = (FABRICA / "databricks.yml").read_text(encoding="utf-8")
        for arq in (FABRICA / "resources").glob("*.job.yml"):
            job = re.search(r"(?m)^    fabrica_(\w+):$", arq.read_text(encoding="utf-8")).group(1)
            self.assertEqual(modelo[f"{job}_pause_status"], "PAUSED")
            self.assertRegex(texto, rf"fabrica_{job}:\n +schedule:\n +pause_status: \$\{{var\.{job}_pause_status\}}")

    def test_todo_job_da_fabrica_avisa_quando_falha(self):
        job_a = json.loads((FABRICA / "degraus" / "jobs" / "job_a.json").read_text(encoding="utf-8"))
        self.assertTrue(job_a["email_notifications"]["on_failure"])
        for arq in (FABRICA / "resources").glob("*.job.yml"):
            self.assertIn("email_notifications:\n        on_failure:\n          - ${var.aviso_email}\n",
                          arq.read_text(encoding="utf-8"), arq.name)

    def test_gates_conferidos_sao_os_do_job_a(self):
        from fabrica_core import entrega
        job_a = json.loads((FABRICA / "degraus" / "jobs" / "job_a.json").read_text(encoding="utf-8"))
        no_job = {t["task_key"]: t["notebook_task"]["notebook_path"] for t in job_a["tasks"]}
        self.assertEqual(entrega.gates_esperados("triagem"), no_job)
        for caminho in no_job.values():
            self.assertTrue((FABRICA.parent / f"{caminho}.py").is_file(), caminho)


class Sql(unittest.TestCase):
    def test_ddl_do_roteiro_bate_com_o_codigo(self):
        from fabrica_core import execucoes, linha_base, triagens
        sql = (FABRICA / "degraus" / "sql" / "0_tabelas.sql").read_text(encoding="utf-8")
        self.assertIn(execucoes.ddl("<catalogo_dev>.fabrica.execucoes"), sql)
        self.assertIn(linha_base.ddl("<catalogo_dev>.fabrica.linha_base"), sql)
        self.assertIn(triagens.ddl("<catalogo_dev>.fabrica.triagens"), sql)

    def test_modelo_da_view_tem_as_colunas_do_contrato(self):
        from fabrica_core import issues_tabela
        sql = (FABRICA / "degraus" / "sql" / "0_issues.sql").read_text(encoding="utf-8")
        final = sql.split("\nSELECT CAST(i.<chave_da_issue>", 1)[1].split("\nFROM ", 1)[0]
        self.assertEqual(re.findall(r"AS (\w+),?(?=\n|$)", final), issues_tabela.NOMES)
        for nome, tipo in issues_tabela.COLUNAS:
            for campo in re.findall(r"(\w+): ", tipo):
                self.assertRegex(sql, rf"'{campo}',\s+CAST\(", f"{nome}.{campo}")

    def test_agente_so_le_a_view_da_fabrica(self):
        sql = (FABRICA / "degraus" / "sql" / "0_grants.sql").read_text(encoding="utf-8")
        do_agente = [l for l in sql.splitlines() if l.startswith("GRANT") and ".fabrica" in l and "sp_agente" in l]
        self.assertEqual(len(do_agente), 2)
        self.assertIn("GRANT USE SCHEMA ON SCHEMA", do_agente[0])
        self.assertIn(".fabrica.issues_fabrica TO", do_agente[1])


if __name__ == "__main__":
    unittest.main()
