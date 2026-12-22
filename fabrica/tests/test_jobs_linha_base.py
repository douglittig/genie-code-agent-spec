import json
import unittest

from tests import base  # noqa: F401
from fabrica_core import execucoes, git_api, jobs, linha_base
from fabrica_core.http import HttpFalso

COMMIT = "a" * 40
GATE = {"gate_contrato": "fabrica/notebooks/gate_contrato"}


def run_(**kw):
    r = {"run_id": 7, "job_id": 11, "git_source": {"git_commit": COMMIT, "git_snapshot": {"used_commit": COMMIT}},
         "tasks": [{"task_key": "entrada", "run_id": 70, "state": {"result_state": "SUCCESS"}},
                   {"task_key": "gate_contrato", "run_id": 72, "state": {"result_state": "SUCCESS"},
                    "notebook_task": {"notebook_path": "fabrica/notebooks/gate_contrato", "source": "GIT"}}]}
    r.update(kw)
    return r


class Jobs(unittest.TestCase):
    def test_confere_run_bom(self):
        desvios, falhas, tasks = jobs.confere(run_(), 11, COMMIT, GATE)
        self.assertEqual((desvios, falhas), ([], []))
        self.assertEqual(tasks["gate_contrato"]["run_id"], 72)

    def test_confere_pega_cada_desvio(self):
        r = run_(job_id=12, git_source={"git_commit": "b" * 40})
        r["tasks"][1]["state"]["result_state"] = "EXCLUDED"
        desvios, _, _ = jobs.confere(r, 11, COMMIT, {**GATE, "gate_provas": "x"})
        texto = " | ".join(desvios)
        for esperado in ("é do job 12", "gates do commit bbbbbbbbbbbb", "terminou em EXCLUDED", "'gate_provas' não existe"):
            self.assertIn(esperado, texto)

    def test_run_sem_git(self):
        desvios, _, _ = jobs.confere(run_(git_source=None), 11, COMMIT, {})
        self.assertIn("sem commit de Git", desvios[0])

    def test_gate_que_nao_veio_do_commit(self):
        # O run declara o commit certo; a tarefa lê outra coisa.
        for nb, trecho in (({"notebook_path": "/Workspace/x/gate_contrato", "source": "WORKSPACE"}, "veio do workspace"),
                           ({"notebook_path": "fabrica/notebooks/outro", "source": "GIT"}, "esperado fabrica/notebooks/gate_contrato"),
                           (None, "algo que não é notebook")):
            r = run_()
            r["tasks"][1]["notebook_task"] = nb
            desvios, _, _ = jobs.confere(r, 11, COMMIT, GATE)
            self.assertIn(trecho, " ".join(desvios))
        for nb in ({"notebook_path": "fabrica/notebooks/gate_contrato"},
                   {"notebook_path": "fabrica/notebooks/gate_contrato.py", "source": "GIT"}):
            r = run_()
            r["tasks"][1]["notebook_task"] = nb
            self.assertEqual(jobs.confere(r, 11, COMMIT, GATE)[0], [])

    def test_queda_nao_e_desvio(self):
        r = run_()
        r["tasks"][1].pop("state")
        r["tasks"][1]["status"] = {"state": "TERMINATED", "termination_details": {"code": "CLUSTER_ERROR", "message": "sem máquina"}}
        desvios, falhas, _ = jobs.confere(r, 11, COMMIT, GATE)
        self.assertEqual((desvios, falhas), ([], ["'gate_contrato' terminou em CLUSTER_ERROR: sem máquina"]))
        cancelado = run_(tasks=[], state={"life_cycle_state": "TERMINATED", "result_state": "CANCELED"})
        desvios, falhas, _ = jobs.confere(cancelado, 11, COMMIT, GATE)
        self.assertEqual(desvios, [])
        self.assertIn("terminou em CANCELED", falhas[0])

    def test_vale_a_tentativa_mais_nova(self):
        velha = {"task_key": "gate", "run_id": 1, "attempt_number": 0, "start_time": 10}
        nova = {"task_key": "gate", "run_id": 2, "attempt_number": 1, "start_time": 20}
        for ordem in ([velha, nova], [nova, velha]):
            self.assertEqual(jobs.tarefas({"tasks": ordem})["gate"]["run_id"], 2)

    def test_run_as(self):
        def le(quem):
            return jobs.confere_identidade(HttpFalso({("GET", "/api/2.2/jobs/get"): {"run_as_user_name": quem}}), "11", "ABC-1")
        self.assertIsNone(le("abc-1"))
        self.assertIn("roda como pessoa@x", le("pessoa@x"))
        self.assertIn("a API não informou", le(None))

    def test_saida_do_gate(self):
        self.assertEqual(jobs.saida_do_gate({"notebook_output": {"result": json.dumps({"ok": True})}})[0], {"ok": True})
        for out, trecho in [({}, "sem saída"), ({"notebook_output": {"result": "x"}}, "não é JSON"),
                            ({"notebook_output": {"result": "{}", "truncated": True}}, "cortada")]:
            self.assertIn(trecho, jobs.saida_do_gate(out)[1])

    def test_run_junta_paginas(self):
        paginas = {None: {"run_id": 1, "tasks": [{"task_key": "a"}], "next_page_token": "p2"},
                   "p2": {"tasks": [{"task_key": "b"}]}}
        http = HttpFalso({("GET", "/api/2.2/jobs/runs/get"): lambda p, c: paginas[p.get("page_token")]})
        self.assertEqual([t["task_key"] for t in jobs.run(http, 1)["tasks"]], ["a", "b"])


class Execucoes(unittest.TestCase):
    def test_linha_e_merge(self):
        l = execucoes.linha(job_run_id="1", etapa="gate_contrato", resultado="ok")
        self.assertEqual(set(l), set(execucoes.NOMES))
        with self.assertRaises(ValueError):
            execucoes.linha(coluna_que_nao_existe=1)
        sql = execucoes.merge("c.fabrica.execucoes", "novas")
        self.assertIn("ON t.job_run_id = s.job_run_id AND t.etapa = s.etapa", sql)
        self.assertNotIn("t.resultado =", sql)


class LinhaBase(unittest.TestCase):
    def test_calcula(self):
        issues = [{"key": "DADOS-1", "fields": {"created": "2026-10-01T09:00:00.000-0300"},
                   "changelog": {"histories": [{"created": "2026-10-02T09:00:00.000-0300",
                                                "items": [{"field": "status", "toString": "Em andamento"}]}]}}]
        prs = [{"id": "10", "titulo": "DADOS-1 corrige filtro", "branch": "fix/x", "estado": "mesclado",
                "criado": "2026-10-03T12:00:00Z", "mesclado": "2026-10-05T12:00:00Z"},
               {"id": "11", "titulo": "ajuste sem chave", "branch": "chore/y", "estado": "mesclado",
                "criado": "2026-10-03T12:00:00Z", "mesclado": "2026-10-04T12:00:00Z"}]
        aprov = {"10": [{"quando": "2026-10-04T12:00:00Z"}, {"quando": "2026-10-06T12:00:00Z"}]}
        linhas, resumo = linha_base.calcula(issues, prs, aprov, ["Em andamento"])
        por = {(l["item_id"], l["etapa"]): l["horas_espera"] for l in linhas}
        self.assertEqual(por[("DADOS-1", "plan")], 24.0)
        self.assertEqual(por[("DADOS-1", "build")], 24.0)
        self.assertEqual(por[("DADOS-1", "ponta_a_ponta")], 96.0)
        self.assertEqual(por[("10", "review")], 24.0)  # a aprovação depois do merge não conta
        self.assertEqual(resumo["fracao_pr_sem_chave"], 0.5)

    def test_reverts(self):
        def pr(titulo, branch="x"):
            return {"id": titulo, "titulo": titulo, "branch": branch, "estado": "mesclado"}
        prs = [pr('Revert "AB-1 corrige"'), pr("volta atrás", "revert-12-fix/x"), pr("reverte o filtro"), pr("Reverted index scan")]
        resumo = linha_base.calcula([], prs, {}, [])[1]
        self.assertEqual((resumo["reverts"], resumo["fracao_reverts"]), (2, 0.5))

    def test_mediana_p85(self):
        self.assertEqual(linha_base.mediana_p85([1, 2, 3, 4, 5]), (3, 4.4))
        self.assertEqual(linha_base.mediana_p85([]), (None, None))


class Git(unittest.TestCase):
    def test_github_para_no_corte(self):
        pagina = [{"number": 1, "title": "AB-1 corrige", "head": {"ref": "x"}, "user": {"login": "u"}, "updated_at": "2026-10-05",
                   "merged_at": "2026-10-05", "created_at": "2026-10-01", "base": {"ref": "main"}},
                  {"number": 2, "title": "velho", "head": {"ref": "y"}, "updated_at": "2026-01-01"}]
        http = HttpFalso({("GET", "/repos/o/r/pulls"): pagina})
        prs = git_api.GitHub(http, "o", "r").prs_fechados("2026-09-01")
        self.assertEqual([p["id"] for p in prs], ["1"])
        self.assertEqual(git_api.chaves_de_issue(prs[0]), ["AB-1"])

    def test_bitbucket_aprovacoes_paginadas(self):
        p1 = {"values": [{"approval": {"user": {"nickname": "ana"}, "date": "2026-10-04"}}, {"update": {}}],
              "next": "https://api.bitbucket.org/2.0/repositories/w/r/pullrequests/5/activity?page=2"}
        p2 = {"values": [{"approval": {"user": {"nickname": "bia"}, "date": "2026-10-05"}}]}
        http = HttpFalso({("GET", "/2.0/repositories/w/r/pullrequests/5/activity"): p1,
                          ("GET", "/2.0/repositories/w/r/pullrequests/5/activity?page=2"): p2})
        self.assertEqual([a["autor"] for a in git_api.BitbucketCloud(http, "w", "r").aprovacoes(5)], ["ana", "bia"])


if __name__ == "__main__":
    unittest.main()
