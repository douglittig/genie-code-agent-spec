"""Roda os notebooks fora do Databricks, com Spark, dbutils e Git de mentira. Pega o que a leitura do
código não pega: a ligação entre a consulta, o núcleo e o que sai no exit."""

import contextlib
import io
import json
import re
import shutil
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from tests import base
from fabrica_core import git_api, issues_tabela, prompts, sanitiza
from fabrica_core.http import HttpFalso

AGORA = datetime.now(timezone.utc)


def ha(dias):
    return (AGORA - timedelta(days=dias)).strftime("%Y-%m-%dT%H:%M:%SZ")


class Saiu(Exception):
    pass


class Notebook:
    """Executa um notebook e guarda o que ele fez."""

    def __init__(self, caminho, raiz, issues=(), **widgets):
        self.valores, self.gravadas, self.consultas = {}, [], []
        self.issues, self.widgets = list(issues), widgets
        texto = (base.RAIZ / caminho).read_text(encoding="utf-8")
        dbutils = SimpleNamespace(
            widgets=SimpleNamespace(text=lambda k, v: self.widgets.setdefault(k, v), get=lambda k: self.widgets[k]),
            secrets=SimpleNamespace(get=lambda scope, chave: "token"),
            jobs=SimpleNamespace(taskValues=SimpleNamespace(set=lambda key, value: self.valores.update({key: value}))),
            notebook=SimpleNamespace(exit=self._sai))
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                exec(compile(texto, caminho, "exec"), {"spark": self, "dbutils": dbutils, "RAIZ": raiz})  # noqa: S102
        except Saiu as e:
            self.saida = json.loads(str(e))

    def _sai(self, texto):
        raise Saiu(texto)

    # O pouco de Spark que os notebooks usam. `sql` obedece ao parâmetro, não ao texto da consulta.
    catalog = SimpleNamespace(tableExists=lambda _: True)

    def table(self, _):
        return SimpleNamespace(columns=issues_tabela.NOMES)

    def createDataFrame(self, linhas, schema=None):
        return SimpleNamespace(createOrReplaceTempView=lambda _: self.gravadas.extend(linhas))

    def sql(self, texto, args=None):
        self.consultas.append((texto, args))
        args = args or {}
        linhas = [i for i in self.issues
                  if ("chaves" not in args or i["issue_id"] in args["chaves"].split(","))
                  and ("issue_id" not in args or i["issue_id"] == args["issue_id"])
                  and ("desde" not in args or i["criada_em"] >= args["desde"])]
        return SimpleNamespace(collect=lambda: [SimpleNamespace(linha=json.dumps(i)) for i in linhas])


class ComAmbiente(unittest.TestCase):
    def setUp(self):
        self.raiz = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.raiz)
        destino = Path(self.raiz) / "ambiente"
        shutil.copytree(base.RAIZ / "exemplos" / "ambiente", destino)
        for nome in ("variaveis.json", "classes.json"):
            arq = destino / nome
            arq.write_text(re.sub(r"<[^<>]+>", "x", arq.read_text(encoding="utf-8")), encoding="utf-8")
        arq = destino / "variaveis.json"
        cfg = json.loads(arq.read_text(encoding="utf-8"))
        cfg["jira"].update(projeto="DADOS", autores_permitidos=["u1"], status_construcao=["Em andamento"], label_fabrica="fabrica")
        cfg["git"].update(provedor="github", dono="o", repo_time="r")
        arq.write_text(json.dumps(cfg), encoding="utf-8")


def issue(n, criada, **campos):
    return {"issue_id": f"DADOS-{n}", "titulo": "Filtro", "descricao": "inclui cancelados", "labels": ["fabrica"], "status": "Feito",
            "criada_em": criada, "criador_id": "u1", "historico_completo": True, "comentarios": [],
            "historico": [{"quando": criada, "autor_id": "u1", "campo": "status", "de": "To Do", "para": "Em andamento"}], **campos}


class LinhaBase(ComAmbiente):
    def test_conta_a_issue_lenta_e_deixa_fora_o_pr_antigo(self):
        def pr(n, titulo, aberto, mesclado, atualizado):
            return {"number": n, "title": titulo, "head": {"ref": "x"}, "base": {"ref": "main"}, "user": {"login": "u"},
                    "created_at": ha(aberto), "merged_at": ha(mesclado), "updated_at": ha(atualizado)}
        prs = [pr(3, "DADOS-3 antigo, comentado ontem", 101, 100, 1), pr(2, "DADOS-2 rápida", 6, 5, 5), pr(1, "DADOS-1 lenta", 12, 10, 10)]
        http = HttpFalso({("GET", "/repos/o/r/pulls"): lambda p, c: prs if p["page"] == 1 else [],
                          **{("GET", f"/repos/o/r/pulls/{n}/reviews"): [] for n in (1, 2, 3)}})
        with mock.patch.object(git_api, "provedor", return_value=git_api.GitHub(http, "o", "r")):
            nb = Notebook("notebooks/linha_base.py", self.raiz, [issue(1, ha(210)), issue(2, ha(15)), issue(3, ha(102))])
        self.assertEqual({k: nb.saida[k] for k in ("prs_mesclados", "issues", "issues_nao_achadas", "ponta_a_ponta_itens",
                                                   "ponta_a_ponta_mediana_dias", "review_itens")},
                         {"prs_mesclados": 2, "issues": 2, "issues_nao_achadas": 0, "ponta_a_ponta_itens": 2,
                          "ponta_a_ponta_mediana_dias": 105.0, "review_itens": 2})
        self.assertEqual({l["item_id"] for l in nb.gravadas}, {"DADOS-1", "DADOS-2", "1", "2"})


class JobA(ComAmbiente):
    LABEL = [{"quando": "2026-11-01T10:00:00.000Z", "autor_id": "u1", "campo": "labels", "de": "", "para": "fabrica"}]

    def test_da_entrada_ao_gate(self):
        i = issue(12, "2026-11-01T09:00:00.000Z", historico=self.LABEL, descricao="d" * 20000,
                  comentarios=[{"id": "1", "autor_id": "u1", "autor_nome": "Ana", "criado_em": "2026-11-02T10:00:00.000Z",
                                "texto": "a chave é pedido_id"}])
        entrada = Notebook("notebooks/entrada.py", self.raiz, [i], issue_id="DADOS-12")
        prompt = entrada.valores["prompt"]
        self.assertIn("a chave é pedido_id\n</issue>", prompt)
        self.assertNotIn("{{", prompt)
        versao = re.search(r'"versao_prompt": "([^"]+)"', prompt).group(1)  # é o que o agente copia
        self.assertEqual(entrada.saida["versao_prompt"], versao)

        def gate(versao_):
            return Notebook("notebooks/gate_contrato.py", self.raiz, issue_id="DADOS-12", resposta=json.dumps(
                {"issue_id": "DADOS-12", "versao_prompt": versao_, "sinal": "sinal", "tamanho": "M", "confianca": "alta",
                 "diagnostico": "o filtro de vendas.pedidos inclui status cancelado"}))
        bom, velho = gate(versao), gate("0.2.0")
        self.assertEqual((bom.saida["ok"], bom.saida["versao_prompt"], bom.valores), (True, versao, {"segue": "true"}))
        self.assertEqual((velho.saida["ok"], velho.valores), (False, {"segue": "false"}))

    def test_issue_que_nao_passa_nao_gera_prompt(self):
        with self.assertRaisesRegex(Exception, "entrada recusou o run"):
            Notebook("notebooks/entrada.py", self.raiz, [], issue_id="DADOS-12")


class Experimentos(ComAmbiente):
    def test_e15_usa_o_prompt_de_verdade_no_tamanho_maximo(self):
        nb = Notebook("experimentos/notebooks/e15_prompt.py", self.raiz)
        self.assertIn(f'"versao_prompt": "{prompts.identidade("triagem")}"', nb.valores["prompt"])
        self.assertGreater(len(nb.valores["prompt"]), sanitiza.LIMITE_ISSUE)
        self.assertLess(nb.saida["bytes_no_task_value"], prompts.LIMITE_BYTES)
        self.assertNotIn("{{", nb.valores["prompt"])


if __name__ == "__main__":
    unittest.main()
