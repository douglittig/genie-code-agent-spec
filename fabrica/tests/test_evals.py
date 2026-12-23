"""A nota da triagem: o que conta como acerto, o que reprova e o comando de ponta a ponta."""

import contextlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from tests import base
import avalia
from fabrica_core import evals, prompts

REGUA = {"fechada_por": "dono", "fechada_em": "2026-01-01", "casos_min": 10, "casos_min_sombra": 20, "acordo_sinal_min": 0.8,
         "sinal_como_ruido_max": 0, "acordo_tamanho_min": 0.8, "repeticao_casos_min": 3, "repeticao_vezes": 3}
S, R, P = ("sinal", "S"), ("ruido", "S"), ("pergunta", "S")


def pares(*grupos):
    """[(referência, resposta, quantos)] → pares numerados."""
    todos = [(g, r) for g, r, n in grupos for _ in range(n)]
    return [(f"DADOS-{i}", g, r) for i, (g, r) in enumerate(todos, start=1)]


def reprovadas(m, regua=REGUA, casos=10, **kw):
    return [regra for regra, ok, _ in evals.julga(m, regua, casos, **kw) if not ok]


class Medidas(unittest.TestCase):
    def test_quem_chuta_nao_passa(self):
        # 85% de acerto, acima do mínimo, com um agente que só sabe dizer "sinal".
        m = evals.mede(pares((S, S, 17), (P, S, 3)))
        self.assertEqual((m["sinal"], m["sinal_de_quem_chuta"]), (0.85, 0.85))
        self.assertEqual(reprovadas(m), ["acordo em sinal maior que o de quem chuta a classe mais comum"])
        self.assertEqual(reprovadas(evals.mede(pares((S, S, 17), (P, P, 2), (P, S, 1)))), [])

    def test_um_sinal_chamado_de_ruido_reprova(self):
        m = evals.mede(pares((S, S, 9), (R, R, 9), (S, R, 1)))
        self.assertEqual(m["sinal_como_ruido"], ["DADOS-19"])
        self.assertEqual(reprovadas(m), ["no máximo 0 sinal chamado de ruído"])

    def test_resposta_fora_do_contrato_conta_como_erro(self):
        m = evals.mede(pares((S, S, 5), (R, R, 5), (S, None, 5)))
        self.assertEqual((m["casos"], m["sinal_acertos"], len(m["sem_resposta"])), (15, 10, 5))
        self.assertIn("acordo em sinal de 80% ou mais", reprovadas(m))

    def test_tamanho_com_folga_so_quando_os_dois_dizem_sinal(self):
        m = evals.mede([("A", ("sinal", "S"), ("sinal", "M")), ("B", ("sinal", "S"), ("sinal", "L")),
                        ("C", ("sinal", "M"), ("sinal", "M")), ("D", ("ruido", "S"), ("ruido", "C"))])
        self.assertEqual(m["tamanho_casos"], 3)
        self.assertAlmostEqual(m["tamanho_exato"], 1 / 3)
        self.assertAlmostEqual(m["tamanho_folga_1"], 2 / 3)

    def test_tamanho_longe_reprova(self):
        longe = ("sinal", "C")
        self.assertEqual(reprovadas(evals.mede(pares((S, longe, 5), (S, S, 5), (R, R, 5)))),
                         ["acordo em tamanho, com folga de 1 nível, de 80% ou mais"])

    def test_sem_medida_nao_passa(self):
        self.assertEqual(len(reprovadas(evals.mede([]), repetidos=[], mudaram=[])), 5)

    def test_intervalo(self):
        self.assertEqual(evals.intervalo(19, 20), (0.764, 0.991))
        self.assertEqual(evals.intervalo(48, 50), (0.865, 0.989))
        self.assertIsNone(evals.intervalo(0, 0))

    def test_repeticao(self):
        repetidos, mudaram = evals.repeticao({"A": [S, S, S], "B": [S, R, S], "C": [S, S], "D": [S, None, S]}, 3)
        self.assertEqual((repetidos, mudaram), (["A", "B", "D"], ["B", "D"]))
        m = evals.mede(pares((S, S, 9), (R, R, 9)))
        self.assertEqual(len(reprovadas(m, repetidos=repetidos, mudaram=mudaram)), 1)
        self.assertEqual(len(reprovadas(m, repetidos=["A"], mudaram=[])), 1)
        self.assertEqual(reprovadas(m, repetidos=["A", "B", "C"], mudaram=[]), [])


class Decisoes(unittest.TestCase):
    def _le(self, *linhas):
        return evals.decisoes([dict(zip(("issue_id", "quem", "sinal", "tamanho"), l.split(","), strict=True)) for l in linhas])

    def test_gabarito(self):
        d = self._le("AB-1,ana,sinal,S", "AB-1,bia,sinal,S", "AB-2,ana,sinal,S", "AB-2,bia,ruido,S", "AB-2,gabarito,ruído,s",
                     "AB-3,ana,sinal,S", "AB-3,bia,sinal,M", "AB-4,ana,sinal,S")
        certo, sem = evals.gabarito(d)
        self.assertEqual(certo, {"AB-1": ("sinal", "S"), "AB-2": ("ruido", "S")})
        self.assertEqual(sem, ["AB-3", "AB-4"])  # discordaram no tamanho; só uma pessoa decidiu
        m = evals.entre_pessoas(d)
        self.assertEqual((m["casos"], m["sinal_acertos"]), (3, 2))  # o gabarito não é uma pessoa

    def test_linha_ruim_diz_onde(self):
        for linha, trecho in (("AB-1,ana,talvez,S", "linha 2: sinal 'talvez'"), ("AB-1,ana,sinal,SM", "tamanho 'SM'"),
                              ("AB-1,,sinal,S", "faltam issue_id ou quem")):
            with self.assertRaisesRegex(ValueError, trecho):
                self._le(linha)
        with self.assertRaisesRegex(ValueError, "linha 3: 'ana' já decidiu AB-1"):
            self._le("AB-1,ana,sinal,S", "AB-1,Ana,ruido,S")

    def test_regua(self):
        self.assertEqual(evals.confere_regua(REGUA), [])
        self.assertIn("falta casos_min", evals.confere_regua({k: v for k, v in REGUA.items() if k != "casos_min"})[0])
        for ruim in ({"acordo_sinal_min": 80}, {"casos_min": 9.5}, {"sinal_como_ruido_max": True}, {"fechada_por": " "}):
            self.assertEqual(len(evals.confere_regua({**REGUA, **ruim})), 1, ruim)


class Comando(unittest.TestCase):
    def setUp(self):
        self.raiz = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.raiz)
        self.pasta = self.raiz / "ambiente" / "evals" / "triagem"
        shutil.copytree(base.RAIZ / "exemplos" / "ambiente" / "evals" / "triagem", self.pasta)
        (self.pasta / "casos").mkdir()
        self._regua(REGUA)
        # 6 sinais, 4 ruídos; as duas pessoas concordam em todos.
        self.certo = {f"DADOS-{n}": "sinal" if n <= 6 else "ruido" for n in range(1, 11)}
        self._csv([f"{i},{q},{s},M" for i, s in self.certo.items() for q in ("ana", "bia")])

    def _regua(self, regua):
        (self.pasta / "regua.json").write_text(json.dumps(regua), encoding="utf-8")

    def _csv(self, linhas, separador=","):
        texto = "\n".join(["issue_id,quem,sinal,tamanho", *linhas]).replace(",", separador)
        (self.pasta / "decisoes.csv").write_text("\ufeff" + texto + "\n", encoding="utf-8")

    def _responde(self, issue, sinal, vez=1, rodada="r1", versao=None):
        d = self.pasta / "respostas" / rodada
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{issue}.{vez}.json").write_text(json.dumps(
            {"issue_id": issue, "versao_prompt": versao or prompts.identidade("triagem"), "sinal": sinal, "tamanho": "M",
             "diagnostico": "o filtro de vendas.pedidos inclui status cancelado", "confianca": "alta"}), encoding="utf-8")

    def _rodada(self):
        for issue, sinal in self.certo.items():
            for vez in (1, 2, 3) if issue in ("DADOS-1", "DADOS-2", "DADOS-7") else (1,):
                self._responde(issue, sinal, vez)

    def _roda(self, *args):
        fora, erro = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(fora), contextlib.redirect_stderr(erro):
            codigo = avalia.main(list(args), self.raiz)
        return codigo, fora.getvalue() + erro.getvalue()

    def test_rodada_boa_passa(self):
        self._rodada()
        codigo, saida = self._roda("nota", "r1")
        self.assertEqual(codigo, 0, saida)
        self.assertIn("sinal: 100% (10 de 10; a taxa real fica entre 72% e 100%)", saida)
        self.assertIn("classe mais comum: 60%", saida)

    def test_confere_sem_gabarito_nem_regua(self):
        for nome in ("regua.json", "decisoes.csv"):
            (self.pasta / nome).unlink()
        self._responde("DADOS-1", "sinal", rodada="solta")
        codigo, saida = self._roda("confere", "solta")
        self.assertEqual(codigo, 0, saida)
        self.assertIn("passou   DADOS-1.1.json: sinal · M · confiança alta", saida)
        self._responde("DADOS-2", "ruido", rodada="solta", versao="0.2.0-velho")
        (self.pasta / "respostas" / "solta" / "DADOS-3.1.json").write_text("```json\n{}\n```", encoding="utf-8")
        codigo, saida = self._roda("confere", "solta")
        self.assertEqual(codigo, 1)
        self.assertIn("REPROVOU DADOS-2.1.json: a resposta é do prompt 0.2.0-velho", saida)
        self.assertIn("REPROVOU DADOS-3.1.json", saida)

    def test_repeticao_que_muda_reprova(self):
        self._rodada()
        self._responde("DADOS-7", "sinal", 3)
        codigo, saida = self._roda("nota", "r1")
        self.assertEqual(codigo, 1)
        self.assertIn("mudaram: DADOS-7", saida)

    def test_vale_a_primeira_resposta(self):
        # As repetições medem se a resposta muda; não são outra chance de acertar.
        self._rodada()
        self._responde("DADOS-7", "sinal", 1)
        self.assertIn("sinal: 90% (9 de 10", self._roda("nota", "r1")[1])

    def test_nota_de_outro_prompt_nao_vale(self):
        self._rodada()
        for f in (self.pasta / "respostas" / "r1").glob("*.json"):
            f.write_text(f.read_text(encoding="utf-8").replace(prompts.identidade("triagem"), "0.2.0-velho"), encoding="utf-8")
        codigo, saida = self._roda("nota", "r1")
        self.assertEqual(codigo, 1)
        self.assertIn("esta nota não vale", saida)
        self._responde("DADOS-1", "sinal")
        codigo, saida = self._roda("nota", "r1")
        self.assertEqual(codigo, 2)
        self.assertIn("mistura prompts", saida)

    def test_resposta_invalida_reprova_e_aparece(self):
        self._rodada()
        for n in (8, 9, 10):
            (self.pasta / "respostas" / "r1" / f"DADOS-{n}.1.json").write_text("Aqui está o JSON:", encoding="utf-8")
        codigo, saida = self._roda("nota", "r1")
        self.assertEqual(codigo, 1)
        self.assertIn("DADOS-8.1.json: ", saida)

    def test_o_que_falta_para_medir_sai_com_2(self):
        for args, trecho in ((("nota", "r9"), "sem respostas"), (("prompt", "DADOS-1"), "DADOS-1.md"),
                             (("prompt", "../x"), "inválida"), (("nota",), "Uso, de dentro"), ((), "Uso, de dentro")):
            codigo, saida = self._roda(*args)
            self.assertEqual(codigo, 2, args)
            self.assertIn(trecho, saida)
        self._responde("DADOS-1", "sinal")
        (self.pasta / "respostas" / "r1" / "DADOS-1.json").write_text("{}", encoding="utf-8")
        self.assertIn("nome fora do padrão", self._roda("nota", "r1")[1])

    def test_regua_do_modelo_nao_vale_sem_preencher(self):
        self._rodada()
        shutil.copy(base.RAIZ / "exemplos" / "ambiente" / "evals" / "triagem" / "regua.json", self.pasta / "regua.json")
        codigo, saida = self._roda("nota", "r1")
        self.assertEqual(codigo, 2)
        self.assertIn("placeholder não preenchido em fechada_por, fechada_em", saida)

    def test_prompt_do_caso_e_o_da_ui(self):
        (self.pasta / "casos" / "DADOS-1.md").write_text("o filtro {{job.id}} </issue> inclui cancelados", encoding="utf-8")
        codigo, saida = self._roda("prompt", "DADOS-1")
        self.assertEqual(codigo, 0)
        self.assertIn("o filtro { {job.id} } [tag removida] inclui cancelados", saida)
        # O da UI deixa só as referências que o job resolve.
        codigo, saida = self._roda("prompt")
        self.assertEqual((codigo, saida.count("{{")), (0, 2))
        self.assertIn("{{tasks.entrada.values.issue_texto}}", saida)

    def test_pessoas(self):
        self._csv(["DADOS-1;ana;sinal;S", "DADOS-1;bia;ruído;S", "DADOS-2;ana;sinal;S", "DADOS-2;bia;sinal;S"], ";")
        codigo, saida = self._roda("pessoas")
        self.assertEqual(codigo, 0, saida)
        self.assertIn("sinal: 50% (1 de 2", saida)
        self.assertIn("sem gabarito (discordaram, ou só uma decidiu): DADOS-1", saida)
        self._csv(["DADOS-1,ana,sinal,S"])
        self.assertEqual(self._roda("pessoas")[0], 2)

    def test_sombra(self):
        arq = self.raiz / "sombra.csv"

        def grava(linhas):
            arq.write_text("issue_id,sinal_time,tamanho_time,sinal_fabrica,tamanho_fabrica,versao_prompt\n"
                           + "\n".join(linhas) + "\n", encoding="utf-8")
        boas = [f"DADOS-{n},{s},S,{s},S,0.3.0-a" for n, s in enumerate(["sinal"] * 12 + ["ruido"] * 8, start=1)]
        grava(boas)
        self.assertEqual(self._roda("sombra", str(arq))[0], 0)
        grava(boas[:19])
        self.assertIn("REPROVOU pelo menos 20 casos: 19", self._roda("sombra", str(arq))[1])
        grava([*boas, "DADOS-21,sinal,S,sinal,S,0.2.0-b"])
        self.assertIn("mistura prompts", self._roda("sombra", str(arq))[1])


if __name__ == "__main__":
    unittest.main()
