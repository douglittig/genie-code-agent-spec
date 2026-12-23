import json
import unittest
from datetime import datetime, timedelta, timezone

from tests import base  # noqa: F401
from fabrica_core import execucoes, git_api, jobs, linha_base, tempo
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
        desvios, _, _ = jobs.confere(run_(git_source=None), 11, COMMIT, GATE)
        self.assertIn("sem commit de Git", desvios[0])

    def test_commit_so_na_tarefa(self):
        # A API 2.2 pode devolver `git_source: null` no run e o commit em cada tarefa.
        def na_tarefa(commit):
            r = run_(git_source=None)
            for t in r["tasks"]:
                t["git_source"] = {"git_commit": commit}
            return r
        self.assertEqual(jobs.confere(na_tarefa(COMMIT), 11, COMMIT, GATE)[:2], ([], []))
        self.assertEqual(jobs.commit_usado(na_tarefa(COMMIT)), COMMIT)
        self.assertEqual(jobs.confere(na_tarefa("b" * 40), 11, COMMIT, GATE)[0],
                         ["gates do commit bbbbbbbbbbbb, esperado aaaaaaaaaaaa"])
        # O run declara o certo, e o gate leu outro.
        r = na_tarefa("b" * 40)
        r["git_source"] = {"git_commit": COMMIT}
        self.assertIn("gates do commit bbbbbbbbbbbb", jobs.confere(r, 11, COMMIT, GATE)[0][0])

    def test_git_fora_do_ar_e_queda(self):
        # Token vencido ou Git fora do ar: nenhum código rodou, e a issue volta para a fila.
        caiu = {"status": {"state": "TERMINATED", "termination_details": {"code": "REPOSITORY_CHECKOUT_FAILED", "message": "x"}}}
        for fonte in (None, {"git_commit": COMMIT}):
            r = run_(git_source=None)
            r["tasks"][1] = {**r["tasks"][1], "state": None, "git_source": fonte, **caiu}
            desvios, falhas, _ = jobs.confere(r, 11, COMMIT, GATE)
            self.assertEqual((desvios, falhas), ([], ["'gate_contrato' terminou em REPOSITORY_CHECKOUT_FAILED: x"]))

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


def pr(n, titulo="", criado="2026-10-01T12:00:00Z", mesclado="2026-10-05T12:00:00Z", branch="x"):
    return {"id": str(n), "titulo": titulo, "branch": branch, "estado": "mesclado" if mesclado else "recusado",
            "criado": criado, "mesclado": mesclado}


def issue(chave, criada, em_construcao=None):
    mudancas = [{"created": em_construcao, "items": [{"field": "status", "toString": "Em andamento"}]}] if em_construcao else []
    return {"key": chave, "fields": {"created": criada}, "changelog": {"total": len(mudancas), "histories": mudancas}}


def calcula(issues, prs, mesclados=None, aprov=None):
    return linha_base.calcula(issues, prs, prs if mesclados is None else mesclados, aprov or {}, ["Em andamento"], "DADOS")


class LinhaBase(unittest.TestCase):
    def test_calcula(self):
        issues = [issue("DADOS-1", "2026-10-01T09:00:00.000-0300", "2026-10-02T09:00:00.000-0300")]
        prs = [pr(10, "DADOS-1 corrige filtro", "2026-10-03T12:00:00Z"), pr(11, "ajuste sem chave", "2026-10-03T12:00:00Z")]
        aprov = {"10": [{"quando": "2026-10-04T12:00:00Z"}, {"quando": "2026-10-06T12:00:00Z"}]}
        linhas, resumo = calcula(issues, prs, aprov=aprov)
        por = {(l["item_id"], l["etapa"]): l["horas_espera"] for l in linhas}
        self.assertEqual(por[("DADOS-1", "plan")], 24.0)
        self.assertEqual(por[("DADOS-1", "build")], 24.0)
        self.assertEqual(por[("DADOS-1", "ponta_a_ponta")], 96.0)
        self.assertEqual(por[("10", "review")], 24.0)  # a aprovação depois do merge não conta
        self.assertEqual(resumo["fracao_pr_sem_chave"], 0.5)
        self.assertEqual(linha_base.por_etapa(linhas)["ponta_a_ponta_mediana_dias"], 4.0)
        self.assertEqual(linha_base.por_etapa(linhas)["review_itens"], 2)
        self.assertIsNone(linha_base.por_etapa([])["plan_mediana_dias"])

    def test_a_janela_e_a_do_merge(self):
        # O 2 foi mesclado antes e voltou na lista por causa de um comentário; o 3 foi recusado.
        prs = [pr(1, mesclado="2026-10-01T00:30:00-03:00"), pr(2, mesclado="2026-09-30T12:00:00Z"), pr(3, mesclado=None)]
        self.assertEqual([p["id"] for p in linha_base.mesclados_desde(prs, "2026-10-01T00:00:00+00:00")], ["1"])

    def test_primeiro_pr_pode_ser_de_antes_da_janela(self):
        i = issue("DADOS-1", "2026-06-01T12:00:00Z", "2026-06-02T12:00:00Z")
        antigo = pr(1, "DADOS-1 parte 1", "2026-06-03T12:00:00Z", "2026-06-04T12:00:00Z")
        recusado = pr(2, "DADOS-1 tentativa", "2026-06-02T18:00:00Z", None)
        novo = pr(3, "DADOS-1 parte 2", "2026-10-01T12:00:00Z")
        linhas, _ = calcula([i], [antigo, recusado, novo], [novo])
        por = {l["etapa"]: l["horas_espera"] for l in linhas}
        self.assertEqual(por["build"], 6.0)
        self.assertEqual([l["item_id"] for l in linhas if l["etapa"] == "review"], ["3"])

    def test_issue_que_demora_mais_que_a_janela_aparece(self):
        # Uma issue por dia, durante um ano; a cada três, uma leva 120 dias, e as outras, 10. Partir
        # das criadas nos últimos 90 dias nunca mostraria as lentas: a mediana e o p85 dariam 10.
        inicio = datetime(2026, 1, 1, tzinfo=timezone.utc)
        issues, prs = {}, []
        for n in range(1, 366):
            criada = inicio + timedelta(days=n)
            merge = criada + timedelta(days=120 if n % 3 == 0 else 10)
            issues[f"DADOS-{n}"] = issue(f"DADOS-{n}", criada.isoformat())
            prs.append(pr(n, f"DADOS-{n}", (merge - timedelta(days=1)).isoformat(), merge.isoformat()))
        agora = inicio + timedelta(days=366)
        prs = [p for p in prs if tempo.data(p["mesclado"]) <= agora]
        janela = linha_base.mesclados_desde(prs, (agora - timedelta(days=90)).isoformat())
        chaves = linha_base.chaves(janela, "DADOS")
        linhas, resumo = calcula([issues[c] for c in chaves], prs, janela)
        medido = linha_base.por_etapa(linhas)
        self.assertEqual((resumo["issues"], resumo["issues_nao_achadas"]), (resumo["prs_mesclados"], 0))
        self.assertEqual((medido["ponta_a_ponta_mediana_dias"], medido["ponta_a_ponta_p85_dias"]), (10.0, 120.0))

    def test_o_que_falta_aparece_no_resumo(self):
        cortada = issue("DADOS-1", "2026-10-01T09:00:00Z")
        cortada["changelog"]["total"] = 150
        resumo = calcula([cortada], [pr(1, "DADOS-1 e DADOS-2")])[1]
        self.assertEqual((resumo["issues"], resumo["issues_nao_achadas"], resumo["issues_com_historico_cortado"]), (1, 1, 1))
        self.assertIsNone(calcula([], [])[1]["fracao_reverts"])

    def test_reverts(self):
        prs = [pr(1, 'Revert "AB-1 corrige"'), pr(2, "volta atrás", branch="revert-12-fix/x"), pr(3, "reverte o filtro"),
               pr(4, "Reverted index scan")]
        resumo = calcula([], prs)[1]
        self.assertEqual((resumo["reverts"], resumo["fracao_reverts"]), (2, 0.5))

    def test_mediana_p85(self):
        self.assertEqual(linha_base.mediana_p85([1, 2, 3, 4, 5]), (3, 4.4))
        self.assertEqual(linha_base.mediana_p85([]), (None, None))


class Git(unittest.TestCase):
    def test_chave_so_do_projeto(self):
        def chaves(titulo, branch=""):
            return git_api.chaves_de_issue({"titulo": titulo, "branch": branch}, "DADOS")
        self.assertEqual(chaves("trata UTF-8 e ISO-8601"), [])
        self.assertEqual(chaves("DADOS-12 corrige", "fix/dados-13-filtro"), ["DADOS-12", "DADOS-13"])
        self.assertEqual(chaves("MAISDADOS-1 e XDADOS-2", "feature_dados-7_x"), ["DADOS-7"])

    def test_github_para_no_corte(self):
        pagina = [{"number": 1, "title": "AB-1 corrige", "head": {"ref": "x"}, "user": {"login": "u"}, "updated_at": "2026-10-05",
                   "merged_at": "2026-10-05", "created_at": "2026-10-01", "base": {"ref": "main"}},
                  {"number": 2, "title": "velho", "head": {"ref": "y"}, "updated_at": "2026-01-01"}]
        http = HttpFalso({("GET", "/repos/o/r/pulls"): pagina})
        prs = git_api.GitHub(http, "o", "r").prs_fechados("2026-09-01")
        self.assertEqual([p["id"] for p in prs], ["1"])
        self.assertEqual(git_api.chaves_de_issue(prs[0], "AB"), ["AB-1"])

    def test_bitbucket_usa_a_hora_do_merge(self):
        def lista(p, c):
            self.assertEqual((p["fields"], p["q"]), ("+values.closed_on", "closed_on >= 2026-09-01"))
            return {"values": [{"id": 5, "title": "AB-1", "state": "MERGED", "created_on": "2026-10-01",
                                "closed_on": "2026-10-05", "updated_on": "2026-12-01"}]}
        repo = git_api.BitbucketCloud(HttpFalso({("GET", "/2.0/repositories/w/r/pullrequests"): lista}), "w", "r")
        self.assertEqual(repo.prs_fechados("2026-09-01")[0]["mesclado"], "2026-10-05")
        sem = HttpFalso({("GET", "/2.0/repositories/w/r/pullrequests"): {"values": [{"id": 5, "state": "MERGED"}]}})
        with self.assertRaisesRegex(ValueError, "closed_on"):
            git_api.BitbucketCloud(sem, "w", "r").prs_fechados("2026-09-01")

    def test_pr_demais_e_erro_e_nao_corte(self):
        cheia = [{"number": n, "updated_at": "2026-10-05"} for n in range(100)]
        http = HttpFalso({("GET", "/repos/o/r/pulls"): cheia})
        with self.assertRaisesRegex(ValueError, "diminua a janela"):
            git_api.GitHub(http, "o", "r").prs_fechados("2026-09-01")

    def test_bitbucket_aprovacoes_paginadas(self):
        p1 = {"values": [{"approval": {"user": {"nickname": "ana"}, "date": "2026-10-04"}}, {"update": {}}],
              "next": "https://api.bitbucket.org/2.0/repositories/w/r/pullrequests/5/activity?page=2"}
        p2 = {"values": [{"approval": {"user": {"nickname": "bia"}, "date": "2026-10-05"}}]}
        http = HttpFalso({("GET", "/2.0/repositories/w/r/pullrequests/5/activity"): p1,
                          ("GET", "/2.0/repositories/w/r/pullrequests/5/activity?page=2"): p2})
        self.assertEqual([a["autor"] for a in git_api.BitbucketCloud(http, "w", "r").aprovacoes(5)], ["ana", "bia"])


if __name__ == "__main__":
    unittest.main()
