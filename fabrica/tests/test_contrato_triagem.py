import json
import unittest

from tests import base  # noqa: F401
from fabrica_core import contrato, prompts, triagem

CLASSES = {"critica": {"ativos": ["prod.financeiro.*"]}}


def resposta(**campos):
    obj = {"issue_id": "DADOS-12", "versao_prompt": "0.3.0-1a2b3c4d", "sinal": "sinal", "tamanho": "S", "diagnostico": "o filtro de vendas.pedidos inclui status cancelado",
           "confianca": "alta", "ativos": ["dev.vendas.pedidos"],
           "criterios": [{"id": "C1", "texto": "QUANDO o status for cancelado, o sistema DEVE excluir o pedido"}]}
    obj.update(campos)
    return json.dumps(obj, ensure_ascii=False)


class Contrato(unittest.TestCase):
    def test_valida_o_subconjunto(self):
        s = contrato.carrega("triagem")
        self.assertEqual(contrato.valida(json.loads(resposta()), s), [])
        erros = contrato.valida({"issue_id": "x", "sinal": "talvez", "extra": 1}, s)
        texto = " | ".join(erros)
        for esperado in ("falta o campo 'tamanho'", "'talvez' fora de", "campo 'extra' não existe", "não casa"):
            self.assertIn(esperado, texto)

    def test_palavra_chave_desconhecida_e_erro_do_schema(self):
        with self.assertRaises(contrato.SchemaInvalido):
            contrato.valida({}, {"type": "object", "oneOf": []})

    def test_booleano_nao_e_inteiro(self):
        self.assertTrue(contrato.valida(True, {"type": "integer"}))

    def test_resposta_que_nao_e_json_puro(self):
        for texto, trecho in [("", "vazia"), ("```json\n{}\n```", "bloco"), ("Aqui está: {}", "texto antes"),
                              ("{{tasks.triagem.output.response}}", "referência literal"), ('{"a": ', "JSON inválido")]:
            obj, erros = contrato.le_resposta(texto)
            self.assertIsNone(obj)
            self.assertIn(trecho, erros[0])


class GateTriagem(unittest.TestCase):
    def test_tipo_errado_e_erro_de_contrato_e_nao_quebra(self):
        for campos in ({"ativos": [1]}, {"ativos": 5}, {"tamanho": 5}, {"criterios": [{"id": "C1", "texto": None}]}):
            r = triagem.confere(resposta(**campos), "DADOS-12", CLASSES)
            self.assertFalse(r["ok"])
            self.assertIn(f"$.{next(iter(campos))}", r["erros"][0])
            self.assertIsNone(r["triagem"])  # um campo de outro tipo derrubaria a gravação da ronda

    def test_valida_e_segue(self):
        r = triagem.confere(resposta(), "DADOS-12", CLASSES)
        self.assertTrue(r["ok"], r["erros"])
        self.assertTrue(r["segue"])

    def test_issue_trocada(self):
        r = triagem.confere(resposta(issue_id="DADOS-13"), "DADOS-12", CLASSES)
        self.assertFalse(r["ok"])
        self.assertIn("diferente do parâmetro", r["erros"][0])

    def test_resposta_de_outro_prompt(self):
        # Campo da UI com um prompt velho colado: o gate conferiria a resposta com outro schema.
        esperado = prompts.identidade("triagem")
        r = triagem.confere(resposta(), "DADOS-12", CLASSES, esperado)
        self.assertFalse(r["ok"] or r["segue"])
        self.assertIn("0.3.0-1a2b3c4d", r["erros"][0])
        self.assertIn(prompts.CAMPO_NA_UI, r["erros"][0])
        r = triagem.confere(resposta(versao_prompt=esperado), "DADOS-12", CLASSES, esperado)
        self.assertEqual((r["ok"], r["versao_prompt"]), (True, esperado))
        sem = json.loads(resposta())
        del sem["versao_prompt"]
        self.assertIn("falta o campo 'versao_prompt'", triagem.confere(json.dumps(sem), "DADOS-12", CLASSES, esperado)["erros"][0])

    def test_resposta_que_nao_se_le_guarda_a_versao_do_commit(self):
        self.assertEqual(triagem.confere("Aqui está:", "DADOS-12", CLASSES, "0.3.0-x")["versao_prompt"], "0.3.0-x")

    def test_s_sem_criterio_e_criterio_sem_deve(self):
        self.assertIn("precisa de 1 a 3", " ".join(triagem.confere(resposta(criterios=[]), "DADOS-12", CLASSES)["erros"]))
        r = triagem.confere(resposta(criterios=[{"id": "C1", "texto": "excluir cancelados"}]), "DADOS-12", CLASSES)
        self.assertIn("sem DEVE", " ".join(r["erros"]))

    def test_m_sem_criterio_passa(self):
        r = triagem.confere(resposta(tamanho="M", criterios=[]), "DADOS-12", CLASSES)
        self.assertTrue(r["ok"], r["erros"])

    def test_ativo_critico_nao_segue(self):
        r = triagem.confere(resposta(ativos=["prod.financeiro.razao"]), "DADOS-12", CLASSES)
        self.assertTrue(r["ok"])
        self.assertFalse(r["segue"])
        self.assertEqual(r["ativos_criticos"], ["prod.financeiro.razao"])

    def test_ruido_nao_segue(self):
        r = triagem.confere(resposta(sinal="ruido", criterios=[]), "DADOS-12", CLASSES)
        self.assertTrue(r["ok"])
        self.assertFalse(r["segue"])

    def test_diagnostico_vazio_ou_curto_nao_passa(self):
        for d in ("", "filtro errado", " " * 40):
            self.assertFalse(triagem.confere(resposta(diagnostico=d), "DADOS-12", CLASSES)["ok"], repr(d))

    def test_texto_livre_comprido_e_cortado_com_aviso(self):
        longo = "o join por item multiplica o valor do pedido " * 30
        r = triagem.confere(resposta(diagnostico=longo, perguntas_abertas=["qual grão vale? " * 30, "curta?"]),
                            "DADOS-12", CLASSES)
        self.assertTrue(r["ok"], r["erros"])
        self.assertTrue(r["segue"])
        t = r["triagem"]
        self.assertLessEqual(len(t["diagnostico"]), 500)
        self.assertTrue(t["diagnostico"].endswith("…"))
        self.assertLessEqual(len(t["perguntas_abertas"][0]), 200)
        self.assertEqual(t["perguntas_abertas"][1], "curta?")
        self.assertIn(f"diagnostico cortado: {len(longo)} caracteres, máximo 500", r["avisos"])
        self.assertIn("perguntas_abertas[0] cortado", " ".join(r["avisos"]))

    def test_corte_nao_salva_criterio_comprido_nem_tipo_errado(self):
        criterio = [{"id": "C1", "texto": "QUANDO x, o sistema DEVE " + "y " * 200}]
        for campos in ({"criterios": criterio}, {"diagnostico": 7}, {"diagnostico": " " * 600},
                       {"perguntas_abertas": "uma só"}, {"perguntas_abertas": [7]}, {"ativos": ["a" * 200]}):
            r = triagem.confere(resposta(**campos), "DADOS-12", CLASSES)
            self.assertFalse(r["ok"], campos)
            self.assertFalse(r["segue"], campos)

    def test_segredo_na_resposta_descarta_sem_repetir_o_valor(self):
        token = "ATATT3x" + "Ab1_" * 8
        for bruto in (resposta(diagnostico=f"achei {token} no notebook de carga"),
                      resposta(ativos=[token]),
                      resposta(diagnostico=f"achei {token} no notebook").replace("ATATT", "\\u0041TATT"),
                      f"não é json {token}"):
            r = triagem.confere(bruto, "DADOS-12", CLASSES)
            self.assertFalse(r["ok"])
            self.assertFalse(r["segue"])
            self.assertIsNone(r["triagem"])
            self.assertIn("token da Atlassian", r["erros"][0])
            self.assertNotIn(token[5:], json.dumps(r) + triagem.comentario(r))

    def test_comentario_marca_sugestao(self):
        texto = triagem.comentario(triagem.confere(resposta(), "DADOS-12", CLASSES), "https://exemplo/run/1")
        self.assertIn("sugestão", texto)
        self.assertIn("C1:", texto)
        self.assertIn("https://exemplo/run/1", texto)


if __name__ == "__main__":
    unittest.main()
