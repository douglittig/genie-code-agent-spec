"""O prompt sai inteiro do commit: nada é colado à mão, e o gate sabe de qual prompt veio a resposta."""

import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests import base
from fabrica_core import contrato, prompts


class Prompt(unittest.TestCase):
    def _monta(self, texto="o filtro inclui cancelados"):
        return prompts.monta("triagem", issue_id="DADOS-12", issue_texto=texto)

    def test_vai_pronto_para_o_agente(self):
        p = self._monta()
        self.assertTrue(p.startswith("Você é a etapa de TRIAGEM"))
        self.assertNotIn("<!--", p)
        self.assertNotIn("{{", p)
        self.assertNotRegex(p, r"<[a-z_]*git_folder[a-z_]*>")
        self.assertIn(f'"issue_id": "DADOS-12", "versao_prompt": "{prompts.identidade("triagem")}"', p)

    def test_schema_do_prompt_e_o_do_gate(self):
        embutido = re.search(r"<schema>\n(.*)\n</schema>", self._monta(), re.S).group(1)
        self.assertEqual(json.loads(embutido), contrato.carrega("triagem"))

    def test_marcador_dentro_da_issue_nao_e_trocado(self):
        self.assertIn("veja {{issue_id}} e {{schema}}\n", self._monta("veja {{issue_id}} e {{schema}}"))

    def test_campo_a_mais_ou_a_menos_e_erro(self):
        with self.assertRaisesRegex(ValueError, "issue_texto"):
            prompts.monta("triagem", issue_id="DADOS-12")
        with self.assertRaisesRegex(ValueError, "outro"):
            prompts.monta("triagem", issue_id="DADOS-12", issue_texto="x", outro="y")

    def test_identidade_muda_com_o_texto_e_com_o_schema(self):
        antes = prompts.identidade("triagem")
        self.assertRegex(antes, r"^\d+\.\d+\.\d+-[0-9a-f]{8}$")
        schema = {**contrato.carrega("triagem"), "title": "outro"}
        with mock.patch.object(contrato, "carrega", return_value=schema):
            self.assertNotEqual(prompts.identidade("triagem"), antes)
        pasta = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, pasta)
        texto = (base.RAIZ / "prompts" / "triagem.md").read_text(encoding="utf-8")
        with mock.patch.object(prompts, "PASTA", pasta):
            # Sem subir a versão do cabeçalho: é o esquecimento que a declaração à mão não pegava.
            (pasta / "triagem.md").write_text(texto.replace("até 10 ativos", "até 5 ativos"), encoding="utf-8")
            self.assertEqual(prompts.identidade("triagem").split("-")[0], antes.split("-")[0])
            self.assertNotEqual(prompts.identidade("triagem"), antes)
            (pasta / "triagem.md").write_text("sem cabeçalho", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "esperado 'versao"):
                prompts.identidade("triagem")

    def test_tamanho_conta_como_json(self):
        self.assertEqual(prompts.bytes_no_task_value("ç"), len('"\\u00e7"'))


if __name__ == "__main__":
    unittest.main()
