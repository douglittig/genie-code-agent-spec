"""selftest.py — testa os próprios gates do SDD por mutação.

Um gate que aprova tudo é decoração, e nada no uso normal revela isso. Então o
gate passa pela mesma disciplina que ele cobra: partimos de artefatos corretos
(as fixtures, que precisam passar limpas), estragamos um ponto de cada vez e
exigimos que o gate reprove com a mensagem certa.

Também confere que os templates das skills ainda têm tudo o que os gates
procuram: se alguém mudar um template e esquecer o gate (ou o contrário),
aparece aqui. Essa parte precisa do repo das skills: no pacote instalado, passe
--repo (ou --template, só para o DEFINE) ou rode do clone.

Rode depois de mexer em qualquer gate, template ou fixture:
  python3 -m sdd_gates selftest [-v] [--repo <raiz do repo das skills>]

Códigos de saída: 0 tudo certo, 1 algum mutante sobreviveu ou a base quebrou.
"""

import argparse
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path


from . import define, md, provas, tasks

AQUI = Path(__file__).resolve().parent
FIXTURES = AQUI / "fixtures"
FIXTURE_DEFINE = FIXTURES / "DEFINE_PEDIDOS_DIARIOS.md"
FIXTURE_TASKS = FIXTURES / "TASKS_PEDIDOS_DIARIOS.md"
FIXTURE_DESIGN = FIXTURES / "DESIGN_PEDIDOS_DIARIOS.md"
# No clone do repo (ou instalação editável), a raiz das skills fica dois níveis acima do pacote.
REPO_PADRAO = AQUI.parents[1]
TEMPLATES = {
    "define": Path("sdd-define") / "DEFINE_TEMPLATE.md",
    "tasks": Path("sdd-po") / "TASKS_TEMPLATE.md",
    "design": Path("sdd-design") / "DESIGN_TEMPLATE.md",
}


def roda_define(texto, *args):
    """Grava o texto num arquivo temporário, roda o gate e devolve (exit, saída)."""
    with tempfile.TemporaryDirectory() as d:
        arq = Path(d) / "DEFINE_TESTE.md"
        arq.write_text(texto, encoding="utf-8")
        buf = io.StringIO()
        with redirect_stdout(buf):
            codigo = define.main([str(arq), *args])
        return codigo, buf.getvalue()


def roda_tasks(textos, *args):
    """Grava TASKS, DEFINE e (se houver) DESIGN numa pasta temporária e roda o gate tasks."""
    with tempfile.TemporaryDirectory() as d:
        for tipo, texto in textos.items():
            if texto is not None:
                (Path(d) / f"{tipo.upper()}_PEDIDOS_DIARIOS.md").write_text(texto, encoding="utf-8")
        buf = io.StringIO()
        with redirect_stdout(buf):
            codigo = tasks.main([str(Path(d) / "TASKS_PEDIDOS_DIARIOS.md"), *args])
        return codigo, buf.getvalue()


def aprova(texto):
    """O texto com o hash da linha **Aprovado** recalculado: a variante de uma fixture que é
    para passar (ou para reprovar por outro motivo) não pode reprovar só pelo hash."""
    h = md.hash_artefato(texto)
    return re.sub(r"(\*\*Aprovado\*\*:[^\n]*?)\s*[—–-]\s*sha256:\s*[0-9a-fA-F]+", rf"\1 — sha256: {h}", texto)


def sem_hash(texto):
    return re.sub(r"\s*[—–-]\s*sha256:\s*[0-9a-fA-F]+", "", texto)


def troca(texto, antigo, novo):
    assert antigo in texto, f"mutação não aplicável: {antigo[:60]!r}"
    return texto.replace(antigo, novo, 1)


def remove_secao(texto, titulo):
    padrao = re.compile(rf"^## {re.escape(titulo)}\n.*?(?=^## |\Z)", re.M | re.S)
    assert padrao.search(texto), f"seção não encontrada: {titulo}"
    return padrao.sub("", texto, count=1)


# (nome, função que estraga o texto, argumentos do gate, trecho esperado na saída)
MUTANTES_DEFINE = [
    ("critério mudado depois da aprovação, sem versão nova",
     lambda t: troca(t, "DEVE manter só o de maior `atualizado_em`", "DEVE manter só o de menor `atualizado_em`"),
     ["--aprovado"], "mudou depois da aprovação"),
    ("linha 'Jira' fora da Identificação mudada depois da aprovação",
     lambda t: troca(aprova(troca(t, "| **Compute** | serverless |", "| **Compute** | serverless |\n| **Jira** | lê só o projeto DADOS |")),
                     "lê só o projeto DADOS", "lê todos os projetos"),
     ["--aprovado"], "mudou depois da aprovação"),
    ("aprovação sem o hash (estrito)",
     sem_hash, ["--aprovado", "--estrito"], "sem o hash do conteúdo aprovado"),
    ("critério sem DEVE",
     lambda t: troca(t, "ENTÃO o pipeline DEVE manter só", "ENTÃO o pipeline mantém só"),
     [], "R1.1 sem DEVE"),
    ("ID de critério repetido",
     lambda t: troca(t, "- **R1.2** O pipeline", "- **R1.1** O pipeline"),
     [], "R1.1 repetido"),
    ("critério sob o requisito errado",
     lambda t: troca(t, "- **R2.3** O pipeline", "- **R1.9** O pipeline"),
     [], "R1.9 fora do requisito"),
    ("nenhum critério",
     lambda t: re.sub(r"^- \*\*R\d+\.\d+\*\*.*\n", "", t, flags=re.M),
     [], "nenhum critério de aceite"),
    ("fora do escopo vazio",
     lambda t: troca(t, "- Camada gold de receita (feature separada)\n- Correção dos dados históricos antes de 2026-01-01\n", ""),
     [], "Fora do escopo' vazio"),
    ("seção obrigatória ausente",
     lambda t: remove_secao(t, "Problema"),
     [], "falta a seção '## Problema'"),
    ("dimensão implícita ausente",
     lambda t: troca(t, "| Duplicidade | R1.1, R1.2 |\n", ""),
     [], "falta a dimensão 'Duplicidade'"),
    ("dimensão implícita sem destino",
     lambda t: troca(t, "| Freshness e SLA | R2.3 |", "| Freshness e SLA |  |"),
     [], "'Freshness e SLA' sem destino"),
    ("dimensão aponta para critério inexistente",
     lambda t: troca(t, "| Freshness e SLA | R2.3 |", "| Freshness e SLA | R2.9 |"),
     [], "aponta para R2.9"),
    ("suposição sem motivo",
     lambda t: troca(t, "| Combina com o fechamento às 7h |", "|  |"),
     [], "S-1 sem 'Motivo'"),
    ("critério sem rastreabilidade",
     lambda t: troca(t, "| R2.3 | pedido: \"até as 7h\" |\n", ""),
     [], "R2.3 sem linha na Rastreabilidade"),
    ("rastreabilidade de critério inexistente",
     lambda t: troca(t, "| R2.3 | pedido: \"até as 7h\" |", "| R2.3 | pedido: \"até as 7h\" |\n| R3.1 | pedido |"),
     [], "cita R3.1"),
    ("diferença com a fonte sem aprovação",
     lambda t: troca(t, "## Suposições", "## Diferenças em relação à fonte\n\n| O que a fonte diz | O que esta spec faz | Por quê | Aprovado por |\n|---|---|---|---|\n| Carga às 04h | Carga às 05h | Origem fecha às 04h30 |  |\n\n## Suposições"),
     [], "sem 'Aprovado por'"),
    ("aprovação ausente (gate do Build)",
     lambda t: troca(t, '**Aprovado**: 2026-11-02 — v1.0 — usuário: "pode seguir com essa spec"', ""),
     ["--aprovado"], "sem aprovação"),
    ("aprovação sem as palavras do usuário",
     lambda t: troca(t, '**Aprovado**: 2026-11-02 — v1.0 — usuário: "pode seguir com essa spec"', "**Aprovado**: 2026-11-02 — v1.0"),
     ["--aprovado"], "sem aprovação"),
    ("aprovação sem a versão",
     lambda t: troca(t, "— v1.0 — usuário:", "— usuário:"),
     ["--aprovado"], "aprovação sem a versão aprovada"),
    ("spec mudou depois de aprovada",
     lambda t: troca(t, "| 1.0 | 2026-11-02 | Versão inicial |", "| 1.0 | 2026-11-02 | Versão inicial |\n| 1.1 | 2026-11-03 | R2.3 passa para 06h |"),
     ["--aprovado"], "a aprovação é da v1.0, mas a última versão"),
    ("pergunta em aberto no gate do Build",
     lambda t: troca(t, "- Nenhuma.", "- A carga roda no feriado?"),
     ["--aprovado"], "pergunta em aberto"),
    ("pergunta em aberto numerada no gate do Build",
     lambda t: troca(t, "- Nenhuma.", "1. A carga roda no feriado?"),
     ["--aprovado"], "pergunta em aberto"),
    ("seção do registro ausente",
     lambda t: remove_secao(t, "Registro do pedido e das respostas"),
     [], "falta a seção '## Registro do pedido e das respostas'"),
    ("pedido original vazio",
     lambda t: troca(t, '> "quero a silver de pedidos sem duplicado até as 7h"\n', ""),
     [], "'### Pedido original' vazio"),
    ("pergunta do registro sem resposta no gate do Build",
     lambda t: troca(t, '| "você decide" |', "| aguardando |"),
     ["--aprovado"], "Q1.2 sem resposta"),
    ("origem cita Qn.m que não está no registro",
     lambda t: troca(t, "| R1.3 | rubrica: idempotência |", '| R1.3 | Q9.9: "sim" |'),
     [], "cita Q9.9"),
    ("frase atribuída ao pedido que não está nele",
     lambda t: troca(t, 'pedido: "até as 7h"', 'pedido: "até as 6h"'),
     [], "não está em pedido original"),
    ("frase atribuída a uma resposta que não está nela",
     lambda t: troca(t, "| R2.2 | Confluence › Fontes de Dados |", '| R2.2 | Q1.2: "pode ser no dia seguinte" |'),
     [], "não está em Q1.2"),
    ("origem que não aponta para nada verificável",
     lambda t: troca(t, "| R1.3 | rubrica: idempotência |", '| R1.3 | resposta final: "ok" |'),
     [], "não aponta para pedido"),
    ("suposição com origem inventada",
     lambda t: troca(t, "| código: `resources/pedidos.pipeline.yml` |", "| usuário, em conversa |"),
     [], "S-3: origem 'usuário, em conversa' não vale"),
    ("suposição 'código' sem o arquivo",
     lambda t: troca(t, "| código: `src/pipelines/pedidos/pipeline.py` |", "| código |"),
     [], "S-2: origem 'código' sem o caminho"),
    ("suposição delegada sem a pergunta",
     lambda t: troca(t, '| usuário delegou (Q1.2: "você decide") |', "| usuário delegou |"),
     [], "S-1: origem 'usuário delegou' sem o Qn.m"),
    ("dimensão esperando pergunta no gate do Build",
     lambda t: troca(t, "| Volume, custo e compute | S-3 |", "| Volume, custo e compute | pergunta em aberto 1 |"),
     ["--aprovado"], "'Volume, custo e compute' aguarda uma pergunta em aberto"),
    ("suposições com o cabeçalho trocado",
     lambda t: troca(t, "| ID | Padrão escolhido | Motivo | Origem | Se estiver errada |", "| ID | Suposição | Origem | Motivo | Se estiver errada |"),
     [], "Suposições: tabela sem a coluna 'Padrão escolhido'"),
    ("suposições sem a coluna Origem",
     lambda t: troca(t, "| Motivo | Origem | Se estiver errada |", "| Motivo | Fonte | Se estiver errada |"),
     [], "Suposições: tabela sem a coluna 'Origem'"),
    ("suposições em lista, fora da tabela",
     lambda t: re.sub(r"(^## Suposições\n).*?(?=^## )", "\\1\n- S-1: execução que falha não avança o ponto de leitura (decisão minha)\n\n", t, count=1, flags=re.M | re.S),
     [], "Suposições: use a tabela do template"),
    ("diferença com a fonte sem a coluna Aprovado por",
     lambda t: troca(t, "## Suposições", "## Diferenças em relação à fonte\n\n| O que a fonte diz | O que esta spec faz | Por quê |\n|---|---|---|\n| Carga às 04h | Carga às 05h | Origem fecha às 04h30 |\n\n## Suposições"),
     [], "Diferenças em relação à fonte: tabela sem a coluna 'Aprovado por'"),
    ("registro com o cabeçalho trocado",
     lambda t: troca(t, "| Resposta do usuário |", "| Retorno |"),
     [], "tabela sem a coluna 'Resposta'"),
    ("rastreabilidade com o cabeçalho trocado",
     lambda t: troca(t, "| Critério | Origem |", "| Critério | Fonte |"),
     [], "Rastreabilidade: tabela sem a coluna 'Origem'"),
    ("trecho do pedido sem destino (estrito)",
     lambda t: troca(t, "sem duplicado até as 7h\"\n", "sem duplicado até as 7h, com receita por canal no dashboard\"\n"),
     ["--estrito"], "trecho do pedido sem destino"),
    ("termo vago sem número (estrito)",
     lambda t: troca(t, "DEVE terminar a carga diária até 06h30 (America/Sao_Paulo)", "DEVE terminar a carga de forma rápida"),
     ["--estrito"], "termo vago"),
    ("placeholder esquecido (estrito)",
     lambda t: troca(t, "Finanças fecha a receita diária", "{Quem tem o problema} fecha a receita diária"),
     ["--estrito"], "placeholder"),
    ("Provas num DEFINE Grande (estrito)",
     lambda t: troca(t, "## Aprovação", PROVAS_MEDIO + "\n## Aprovação"),
     ["--estrito"], "num DEFINE grande"),
    ("--executar num DEFINE Grande",
     lambda t: t,
     ["--executar"], "vale só para o tamanho Médio"),
    ("Identificação sem Tamanho (estrito)",
     lambda t: re.sub(r"^\| \*\*Tamanho\*\* \|.*\n", "", t, count=1, flags=re.M),
     ["--estrito"], "sem 'Tamanho'"),
]

# Uma prova por critério do DEFINE de exemplo (R1.1–R2.3), para a variante Média.
PROVAS_MEDIO = """## Provas

**Build**: `python3 -c "print('build ok')"`
**Run unit**: `PYTHONDONTWRITEBYTECODE=1 python3 -m pytest tests/unit -v -p no:cacheprovider`

**P1** — Dois eventos do mesmo `pedido_id` viram uma linha, a de maior `atualizado_em` (R1.1)
Prova: run unit | tests/unit/test_dedup.py::test_r1_1_fica_o_evento_mais_recente PASSED

**P2** — No máximo uma linha por `pedido_id` (R1.2)
Prova: run unit | tests/unit/test_dedup.py::test_r1_2_uma_linha_por_pedido PASSED

**P3** — Rodar duas vezes sobre a mesma partição deixa a mesma contagem (R1.3)
Prova: run unit | tests/unit/test_dedup.py::test_r1_3_reprocessa_mesma_particao PASSED

**P4** — `valor_total` nulo ou negativo some, e o event log do update no `dev` conta o descarte (R2.1)
Prova: `python3 tests/integracao/confere_descarte.py --target dev`

**P5** — Evento do dia anterior até 02h entra na carga das 05h (R2.2)
Prova: run unit | tests/unit/test_janela.py::test_r2_2_ate_02h_entra_na_carga PASSED

**P6** — O update das 05h no `dev` termina antes das 06h30 (R2.3)
Prova: `python3 tests/integracao/confere_horario.py --target dev --ate 06:30`
"""


# As mesmas provas, com comandos que rodam em qualquer lugar: o gate provas roda cada um.
PROVAS_EXEC = """## Provas

**Build**: `python3 -c "print('build ok')"`
**Run unit**: `python3 -c "print('t::r1_1 PASSED'); print('t::r1_2 PASSED'); print('t::r1_3 PASSED'); print('t::r2_2 PASSED')"`

**P1** — Dois eventos do mesmo `pedido_id` viram uma linha, a de maior `atualizado_em` (R1.1)
Prova: run unit | t::r1_1 PASSED

**P2** — No máximo uma linha por `pedido_id` (R1.2)
Prova: run unit | t::r1_2 PASSED

**P3** — Rodar duas vezes sobre a mesma partição deixa a mesma contagem (R1.3)
Prova: run unit | t::r1_3 PASSED

**P4** — `valor_total` nulo ou negativo some, e o event log do update no `dev` conta o descarte (R2.1)
Prova: `python3 -c "raise SystemExit(0)"`

**P5** — Evento do dia anterior até 02h entra na carga das 05h (R2.2)
Prova: run unit | t::r2_2 PASSED

**P6** — O update das 05h no `dev` termina antes das 06h30 (R2.3)
Prova: `python3 -c "print('terminou 06:02')"`
"""
P4_VERMELHA = ('Prova: `python3 -c "raise SystemExit(0)"`', 'Prova: `python3 -c "raise SystemExit(1)"`')
BUILD_VERDE = "**Build**: `python3 -c \"print('build ok')\"`"
# Dois comandos, o segundo (o lint) vermelho: o gate precisa rodar a linha inteira
BUILD_VERMELHO = BUILD_VERDE + "; `python3 -c \"raise SystemExit('lint: 1 erro')\"`"
TEM_GIT = shutil.which("git") is not None


def com_provas_exec(texto):
    """O artefato (DEFINE Médio ou TASKS) com a seção Provas trocada por PROVAS_EXEC."""
    t = re.sub(r"^## Provas\b.*?(?=^## )", PROVAS_EXEC + "\n", texto, count=1, flags=re.M | re.S)
    return aprova(t)


def roda_provas(arquivos, alvo, args, git=True, sujo=False):
    """Grava os arquivos numa pasta temporária (um repo git, se `git`) e roda o gate provas no `alvo`."""
    with tempfile.TemporaryDirectory() as d:
        for nome, texto in arquivos.items():
            (Path(d) / nome).write_text(texto, encoding="utf-8")
        if git and TEM_GIT:
            for cmd in (["git", "init", "-q"], ["git", "add", "-A"],
                        ["git", "-c", "user.email=selftest@exemplo", "-c", "user.name=selftest", "commit", "-qm", "base"]):
                subprocess.run(cmd, cwd=d, check=True, capture_output=True)
        if sujo:
            (Path(d) / "mudanca.txt").write_text("não commitada", encoding="utf-8")
        buf = io.StringIO()
        with redirect_stdout(buf):
            codigo = provas.main([str(Path(d) / alvo), "--repo", d, *args])
        return codigo, buf.getvalue()


def define_medio(texto):
    """O DEFINE de exemplo no tamanho Médio: mesma spec, com a seção Provas."""
    t = re.sub(r"^\| \*\*Tamanho\*\* \|.*$", "| **Tamanho** | Médio — tabela nova num pipeline que já existe |",
               texto, count=1, flags=re.M)
    return aprova(troca(t, "## Aprovação", PROVAS_MEDIO + "\n## Aprovação"))


def com_criterios(texto, total):
    """O DEFINE Médio de exemplo (6 critérios) com critérios a mais até `total`, cada um com
    origem e prova: a única diferença para a fixture é a quantidade."""
    extras = [f"R2.{n}" for n in range(4, total - 2)]
    t = troca(texto, "até 06h30 (America/Sao_Paulo).\n", "até 06h30 (America/Sao_Paulo).\n" + "".join(
        f"- **{c}** O pipeline DEVE gravar a coluna `c{c[3:]}` sem nulos.\n" for c in extras))
    t = troca(t, '| R2.3 | pedido: "até as 7h" |\n', '| R2.3 | pedido: "até as 7h" |\n' + "".join(
        f"| {c} | Confluence › Qualidade de Dados |\n" for c in extras))
    return aprova(troca(t, "\n## Aprovação", "".join(
        f"\n**P{c[3:]}0** — A coluna `c{c[3:]}` não tem nulo ({c})\nProva: `python3 tests/integracao/confere_nulos.py c{c[3:]}`\n"
        for c in extras) + "\n## Aprovação"))


MUTANTES_DEFINE_MEDIO = [
    ("Médio com mais critérios que o teto do Build",
     lambda t: com_criterios(t, define.MAX_CRITERIOS_MEDIO + 1),
     [], "tamanho Médio com 10 critérios (máximo 9)"),
    ("Médio sem Provas",
     lambda t: remove_secao(t, "Provas"),
     [], "no tamanho Médio, a spec leva a seção '## Provas'"),
    ("Médio com critério sem prova",
     lambda t: re.sub(r"^\*\*P5\*\*.*\nProva:.*\n", "", t, flags=re.M),
     [], "critério R2.2 do DEFINE sem prova"),
    ("Médio com run sem a linha Run",
     lambda t: troca(t, "Prova: run unit | tests/unit/test_janela.py", "Prova: run integ | tests/unit/test_janela.py"),
     [], "sem a linha **Run integ**"),
    ("Médio --executar com o build vermelho",
     lambda t: aprova(re.sub(r"^\*\*Build\*\*:.*$", '**Build**: `python3 -c "raise SystemExit(3)"`', t, count=1, flags=re.M)),
     ["--executar"], "build vermelho antes de qualquer mudança"),
    ("Médio --executar sem aprovação",
     lambda t: troca(t, '**Aprovado**: 2026-11-02 — v1.0 — usuário: "pode seguir com essa spec"', ""),
     ["--executar"], "sem aprovação"),
]


# (nome, artefato estragado, função que estraga, argumentos do gate, trecho esperado na saída)
# (nome, artefato: "medio" | "tasks" | "grande", estraga, args, opções de roda_provas, esperado)
MUTANTES_PROVAS = [
    ("linha esperada ausente da saída do Run", "medio",
     lambda t: troca(t, "print('t::r1_2 PASSED')", "print('t::r1_2 FAILED')"), [], {}, "não apareceu na saída de Run unit"),
    ("linha colorida de um teste que falhou", "medio",
     lambda t: troca(t, "print('t::r1_2 PASSED')", "print('t::r1_2 \\x1b[31mFAILED\\x1b[0m')"), [], {},
     "a linha 't::r1_2 PASSED' não apareceu na saída de Run unit"),
    ("prova solta vermelha", "medio",
     lambda t: troca(t, *P4_VERMELHA), [], {}, "P4 (R2.1) não passou"),
    ("passeio não roda por código (estrito)", "medio",
     lambda t: troca(t, "Prova: `python3 -c \"print('terminou 06:02')\"`", "Prova: passeio — a consulta no dev mostra o fim às 06h02"),
     ["--estrito"], {}, "é passeio e não roda por código"),
    ("fora de um repositório git (estrito)", "medio", lambda t: t, ["--estrito"], {"git": False},
     "não é um repositório git"),
    ("critério que não existe", "medio", lambda t: t, ["--criterio", "R9.9"], {}, "critério R9.9 não existe no DEFINE"),
    ("--task num DEFINE Médio", "medio", lambda t: t, ["--task", "T2"], {}, "--task vale só no TASKS"),
    ("prova em formato desconhecido", "medio",
     lambda t: troca(t, "Prova: run unit | t::r1_1 PASSED", "Prova: rode os testes"), [], {}, "erro de formato"),
    ("DEFINE Grande", "grande", lambda t: t, [], {}, "as provas ficam no TASKS"),
    ("task que não existe", "tasks", lambda t: t, ["--task", "T9"], {}, "task T9 não existe no plano"),
    ("--task T4 com a prova dela vermelha", "tasks",
     lambda t: troca(t, *P4_VERMELHA), ["--task", "T4"], {}, "P4 (R2.1) não passou"),
    ("build vermelho, sem filtro", "medio",
     lambda t: troca(t, BUILD_VERDE, BUILD_VERMELHO), [], {}, "última linha: lint: 1 erro"),
    ("build vermelho com --criterio e a prova verde", "medio",
     lambda t: troca(t, BUILD_VERDE, BUILD_VERMELHO), ["--criterio", "R1.1"], {}, "build vermelho"),
    ("build vermelho com --task e a prova verde", "tasks",
     lambda t: troca(t, BUILD_VERDE, BUILD_VERMELHO), ["--task", "T2"], {}, "build vermelho"),
    ("build vermelho numa task que não cobre critério", "tasks",
     lambda t: troca(t, BUILD_VERDE, BUILD_VERMELHO), ["--task", "T1"], {}, "build vermelho"),
] + ([("árvore com mudança não commitada (estrito)", "medio", lambda t: t, ["--estrito"], {"sujo": True},
       "mudança não commitada")] if TEM_GIT else [])

MUTANTES_TASKS = [
    ("task mudada depois da aprovação, sem versão nova", "tasks",
     lambda t: troca(t, "Janela de atraso: evento do dia anterior até 02h", "Janela de atraso: evento do dia anterior até 03h"),
     ["--aprovado"], "o conteúdo do plano mudou depois da aprovação"),
    ("linha 'Jira:' fora das Histórias mudada depois da aprovação", "tasks",
     lambda t: troca(aprova(troca(t, "## Gates\n", "**Jira:** o teste lê só o projeto DADOS\n\n## Gates\n")),
                     "lê só o projeto DADOS", "lê todos os projetos"),
     ["--aprovado"], "o conteúdo do plano mudou depois da aprovação"),
    ("DEFINE mudado depois da aprovação, sem versão nova", "define",
     lambda t: troca(t, "DEVE manter só o de maior `atualizado_em`", "DEVE manter só o de menor `atualizado_em`"),
     [], "o conteúdo do DEFINE mudou depois da aprovação"),
    ("seção obrigatória ausente", "tasks",
     lambda t: remove_secao(t, "Histórico de revisões"),
     [], "falta a seção '## Histórico de revisões'"),
    ("nenhuma história", "tasks",
     lambda t: remove_secao(t, "Histórias"),
     [], "sem nenhuma história"),
    ("história sem pontos", "tasks",
     lambda t: troca(t, " — 5 pontos", ""),
     [], "H1 sem pontos"),
    ("pontos fora de Fibonacci", "tasks",
     lambda t: troca(t, "— 3 pontos", "— 4 pontos"),
     [], "H2 com 4 pontos"),
    ("história grande demais", "tasks",
     lambda t: troca(t, "— 5 pontos", "— 21 pontos"),
     [], "quebre a história"),
    ("história sem task", "tasks",
     lambda t: troca(t, "---\n\n## Provas", "### H3: Extra — 2 pontos\n\n**Como** Finanças, **quero** mais, **para** testar.\n\n---\n\n## Provas"),
     [], "H3 sem task"),
    ("tabela de tasks com coluna trocada", "tasks",
     lambda t: troca(t, "| Teste | Gate |", "| Prova | Gate |"),
     [], "H1: tabela sem a coluna 'Teste'"),
    ("ID de task malformado", "tasks",
     lambda t: troca(t, "| T4 | Expectation", "| Tarefa 4 | Expectation"),
     [], "com ID malformado"),
    ("task repetida", "tasks",
     lambda t: troca(t, "| T3 | Garante", "| T2 | Garante"),
     [], "task T2 repetida"),
    ("task sem 'O que faz'", "tasks",
     lambda t: troca(t, "| Garante que reprocessar a mesma partição não muda a contagem |", "|  |"),
     [], "task T3 sem 'O que faz'"),
    ("task com critério sem teste", "tasks",
     lambda t: troca(t, "`tests/unit/test_dedup.py::test_r1_3_reprocessa_mesma_particao`", "—"),
     [], "task T3 cobre R1.3 e não diz o teste"),
    ("task sem gate", "tasks",
     lambda t: troca(t, "fica para o dia seguinte | rápido |", "fica para o dia seguinte | — |"),
     [], "task T5 sem 'Gate'"),
    ("task cita critério que não existe", "tasks",
     lambda t: troca(t, "| R1.3 | T2 |", "| R1.3, R3.1 | T2 |"),
     [], "task T3 cita R3.1"),
    ("critério do DEFINE sem task", "tasks",
     lambda t: troca(t, "| R2.2 | T2 |", "| — | T2 |"),
     [], "critério R2.2 do DEFINE sem task"),
    ("dependência para a frente", "tasks",
     lambda t: troca(t, "| R1.1, R1.2 | T1 |", "| R1.1, R1.2 | T3 |"),
     [], "task T2 depende de T3, que não vem antes"),
    ("task depende de si mesma", "tasks",
     lambda t: troca(t, "| R1.3 | T2 |", "| R1.3 | T3 |"),
     [], "task T3 depende de si mesma"),
    ("plano sem a versão do DEFINE", "tasks",
     lambda t: troca(t, "`docs/specs/DEFINE_PEDIDOS_DIARIOS.md` — v1.0", "`docs/specs/DEFINE_PEDIDOS_DIARIOS.md`"),
     [], "não diz a versão da spec"),
    ("plano sobre outra versão do DEFINE", "tasks",
     lambda t: troca(t, "`docs/specs/DEFINE_PEDIDOS_DIARIOS.md` — v1.0", "`docs/specs/DEFINE_PEDIDOS_DIARIOS.md` — v0.9"),
     [], "o plano foi feito sobre a v0.9"),
    ("DEFINE sem aprovação", "define",
     lambda t: troca(t, '**Aprovado**: 2026-11-02 — v1.0 — usuário: "pode seguir com essa spec"', ""),
     [], "o DEFINE não tem aprovação com versão"),
    ("DEFINE mudou depois de aprovado", "define",
     lambda t: troca(t, "| 1.0 | 2026-11-02 | Versão inicial |", "| 1.0 | 2026-11-02 | Versão inicial |\n| 1.1 | 2026-11-03 | R2.3 passa para 06h |"),
     [], "o DEFINE mudou depois de aprovado"),
    ("plano sem aprovação no gate do Build", "tasks",
     lambda t: troca(t, '**Aprovado**: 2026-11-02 — v1.0 — usuário: "plano aprovado, pode criar no Jira"', ""),
     ["--aprovado"], "sem aprovação"),
    ("plano mudou depois de aprovado", "tasks",
     lambda t: troca(t, "| 1.0 | 2026-11-02 | Versão inicial |", "| 1.0 | 2026-11-02 | Versão inicial |\n| 1.1 | 2026-11-03 | T7 nova |"),
     ["--aprovado"], "o plano mudou depois de aprovado"),
    ("DESIGN cita task que não existe", "design",
     lambda t: troca(t, "| T1, T6 |", "| T1, T6, T9 |"),
     [], "cita T9, que não existe no plano"),
    ("DESIGN cita critério que não existe", "design",
     lambda t: troca(t, "| R2.3 | T1, T6 |", "| R2.3, R4.1 | T1, T6 |"),
     [], "cita R4.1, que não existe no DEFINE"),
    ("DESIGN com a coluna Tasks trocada", "design",
     lambda t: troca(t, "| Critérios | Tasks | Constrói com |", "| Critérios | Trabalho | Constrói com |"),
     [], "DESIGN › Componentes: tabela sem a coluna 'Tasks'"),
    ("task fora de todo componente (estrito)", "design",
     lambda t: troca(t, "| T2, T3, T5 |", "| T2, T3 |"),
     ["--estrito"], "task T5 não aparece em nenhum componente"),
    ("sem a seção Provas", "tasks",
     lambda t: remove_secao(t, "Provas"),
     [], "falta a seção '## Provas'"),
    ("sem a seção Gates", "tasks",
     lambda t: remove_secao(t, "Gates"),
     [], "falta a seção '## Gates'"),
    ("sem a Matriz de testes", "tasks",
     lambda t: remove_secao(t, "Matriz de testes"),
     [], "falta a seção '## Matriz de testes'"),
    ("matriz com coluna trocada", "tasks",
     lambda t: troca(t, "| Camada | Teste | Profundidade | Onde | Nível |", "| Camada | Teste | Profundidade | Local | Nível |"),
     [], "Matriz de testes: tabela sem a coluna 'Onde'"),
    ("matriz vazia", "tasks",
     lambda t: re.sub(r"^\| (Regras de pedidos|Pipeline Lakeflow|Recurso do bundle).*\n", "", t, flags=re.M),
     [], "Matriz de testes vazia"),
    ("matriz com nível que não existe", "tasks",
     lambda t: troca(t, "| `tests/unit/` | rápido |", "| `tests/unit/` | lento |"),
     [], "com nível 'lento'"),
    ("Gates sem o nível build", "tasks",
     lambda t: re.sub(r"^\| build \| Última task.*\n", "", t, count=1, flags=re.M),
     [], "falta o nível 'build'"),
    ("Gates com nível inventado", "tasks",
     lambda t: troca(t, "| completo | Task com integração", "| médio | Task com integração"),
     [], "nível 'médio' não existe"),
    ("task usa nível sem comando", "tasks",
     lambda t: troca(t, "| `PYTHONDONTWRITEBYTECODE=1 python3 -m pytest tests/unit tests/integracao -q -p no:cacheprovider` |", "| nenhum — sem integração neste repo |"),
     [], "usa o nível 'completo', que não tem comando"),
    ("gate da task com comando no lugar do nível", "tasks",
     lambda t: troca(t, "fica para o dia seguinte | rápido |", "fica para o dia seguinte | `pytest tests/unit/test_janela.py` |"),
     [], "não é um nível da seção Gates"),
    ("critério do DEFINE sem prova", "tasks",
     lambda t: re.sub(r"^\*\*P5\*\*.*\nProva:.*\n", "", t, flags=re.M),
     [], "critério R2.2 do DEFINE sem prova"),
    ("prova cita critério que não existe", "tasks",
     lambda t: troca(t, "o das 02h01, não (R2.2)", "o das 02h01, não (R2.2, R9.9)"),
     [], "prova P5 cita R9.9"),
    ("prova sem critério", "tasks",
     lambda t: troca(t, "uma linha por `pedido_id` (R1.2)", "uma linha por `pedido_id`"),
     [], "prova P2 não cita o critério"),
    ("prova sem a linha Prova", "tasks",
     lambda t: troca(t, "Prova: run unit | tests/unit/test_dedup.py::test_r1_2_uma_linha_por_pedido PASSED\n", ""),
     [], "prova P2 sem 'Prova:'"),
    ("run sem a linha Run", "tasks",
     lambda t: troca(t, "Prova: run unit | tests/unit/test_janela.py", "Prova: run integ | tests/unit/test_janela.py"),
     [], "sem a linha **Run integ**"),
    ("run sem a linha esperada", "tasks",
     lambda t: troca(t, "run unit | tests/unit/test_janela.py::test_r2_2_ate_02h_entra_na_carga PASSED", "run unit |"),
     [], "sem a linha que o teste imprime"),
    ("linha esperada sem marcador de passou", "tasks",
     lambda t: troca(t, "test_r2_2_ate_02h_entra_na_carga PASSED", "test_r2_2_ate_02h_entra_na_carga"),
     [], "não tem o marcador de passou"),
    ("prova em formato desconhecido", "tasks",
     lambda t: troca(t, "Prova: `python3 tests/integracao/confere_horario.py --target dev --ate 06:30`", "Prova: rodar a query de horário no dev"),
     [], "não é 'run <nome>"),
    ("sem a linha Build", "tasks",
     lambda t: re.sub(r"^\*\*Build\*\*:.*\n", "", t, count=1, flags=re.M),
     [], "falta a linha '**Build**:'"),
    ("Build 'nenhum' sem o motivo", "tasks",
     lambda t: re.sub(r"^\*\*Build\*\*:.*$", "**Build**: nenhum", t, count=1, flags=re.M),
     [], "sem o motivo"),
    ("Build sem crases", "tasks",
     lambda t: re.sub(r"^\*\*Build\*\*:.*$", "**Build**: databricks bundle validate -t dev", t, count=1, flags=re.M),
     [], "sem comando entre crases"),
    ("Run sem comando entre crases", "tasks",
     lambda t: re.sub(r"^\*\*Run unit\*\*:.*$", "**Run unit**: pytest", t, count=1, flags=re.M),
     [], "Run unit sem o comando entre crases"),
    ("--executar sem aprovação", "tasks",
     lambda t: troca(t, '**Aprovado**: 2026-11-02 — v1.0 — usuário: "plano aprovado, pode criar no Jira"', ""),
     ["--executar"], "sem aprovação"),
    ("--executar sem o DESIGN", "design",
     lambda t: None,
     ["--executar"], "falta o DESIGN"),
    ("--executar com o build vermelho", "tasks",
     lambda t: aprova(re.sub(r"^\*\*Build\*\*:.*$", '**Build**: `python3 -c "raise SystemExit(3)"`', t, count=1, flags=re.M)),
     ["--executar"], "build vermelho antes de qualquer mudança"),
    ("DESIGN sem Abordagens", "design",
     lambda t: remove_secao(t, "Abordagens"),
     [], "DESIGN sem a seção '## Abordagens'"),
    ("DESIGN com uma abordagem só", "design",
     lambda t: re.sub(r"^\| A2 \|.*\n", "", t, count=1, flags=re.M),
     [], "apresente 2 ou 3 abordagens"),
    ("abordagem sem a confirmação do usuário", "design",
     lambda t: re.sub(r"^\*\*Confirmada\*\*:.*\n", "", t, count=1, flags=re.M),
     [], "sem a confirmação do usuário"),
    ("confirmação sem as palavras do usuário", "design",
     lambda t: troca(t, '**Confirmada**: A1 — usuário: "vai de view, com a regra testável"', "**Confirmada**: A1"),
     [], "sem a confirmação do usuário"),
    ("confirmação de abordagem que não existe", "design",
     lambda t: troca(t, "**Confirmada**: A1", "**Confirmada**: A3"),
     [], "a confirmação cita A3"),
    ("componentes sem a coluna Onde fica", "design",
     lambda t: troca(t, "| Componente | Tipo | Onde fica |", "| Componente | Tipo | Local |"),
     [], "DESIGN › Componentes: tabela sem a coluna 'Onde fica'"),
    ("task em componentes de lugares diferentes (estrito)", "design",
     lambda t: troca(t, "| R2.1 | T4 |", "| R2.1 | T4, T2 |"),
     ["--estrito"], "task T2 cai em componentes de lugares diferentes"),
    ("DESIGN sem Onde a regra roda", "design",
     lambda t: remove_secao(t, "Onde a regra roda"),
     [], "DESIGN sem a seção '## Onde a regra roda'"),
    ("regra cita critério que não existe", "design",
     lambda t: troca(t, "| R2.2 | `src/pedidos/regras.py::dentro_da_janela`", "| R2.9 | `src/pedidos/regras.py::dentro_da_janela`"),
     [], "Onde a regra roda: cita R2.9"),
    ("regra sem dizer onde roda", "design",
     lambda t: troca(t, "| `src/pedidos/regras.py::dentro_da_janela` |", "|  |"),
     [], "sem dizer onde a regra roda"),
    ("risco sem mitigação", "design",
     lambda t: troca(t, "| R1.3 testa reprocessar a mesma partição; empate vira pergunta ao usuário se aparecer |", "|  |"),
     [], "sem mitigação"),
    ("riscos vazios", "design",
     lambda t: re.sub(r"(^## Riscos e pontos de atenção\n).*?(?=^## )", "\\1\n", t, count=1, flags=re.M | re.S),
     [], "Riscos e pontos de atenção: vazio"),
    ("dado ruim sem tratamento", "design",
     lambda t: troca(t, "| Expectation descarta e conta (R2.1) |", "|  |"),
     [], "sem tratamento"),
    ("DESIGN sem Dado ruim e falhas", "design",
     lambda t: remove_secao(t, "Dado ruim e falhas"),
     [], "DESIGN sem a seção '## Dado ruim e falhas'"),
    ("última task da história fora do build (estrito)", "tasks",
     lambda t: troca(t, "test_r1_3_reprocessa_mesma_particao` | build |", "test_r1_3_reprocessa_mesma_particao` | rápido |"),
     ["--estrito"], "a última task (T3) não roda o nível build"),
    ("Run que nenhuma prova usa (estrito)", "tasks",
     lambda t: troca(t, "**Run unit**:", "**Run extra**: `pytest tests/extra -v`\n**Run unit**:"),
     ["--estrito"], "Run extra não é usado"),
    ("história sem 'Como … quero … para' (estrito)", "tasks",
     lambda t: troca(t, "**Como** Finanças, **quero** uma linha por pedido em `silver.pedidos`, **para** fechar a receita sem corrigir duplicados à mão.\n", ""),
     ["--estrito"], "H1 sem 'Como"),
]


def faltas_de_colunas(linhas, secao, colunas, artefato):
    """Colunas que o gate lê e que a primeira tabela da seção do template não tem."""
    tabs = md.tabelas(md.secao(linhas, secao, nivel=2) or [])
    if not tabs:
        return [f"{artefato} › {secao}: sem a tabela do template"]
    cab = tabs[0][0]
    return [f"{artefato} › {secao}: sem a coluna '{c}'" for c in colunas if md.coluna(cab, c) is None]


def faltas_de_provas(linhas, artefato):
    """O template mostra o formato das provas: Build, Run, P<n> e Prova (fora dos comentários)."""
    sec = md.secao(linhas, "Provas", nivel=2) or []
    faltas = []
    for nome, rx in (("**Build**:", md.BUILD_RE), ("**Run <nome>**:", md.RUN_RE),
                     ("**P1** —", md.PROVA_ID_RE), ("Prova:", md.PROVA_RE)):
        if not any(rx.match(l.strip()) for l in sec):
            faltas.append(f"{artefato} › Provas: sem o exemplo da linha {nome}")
    return faltas


def checa_templates(repo, template_define, verbose):
    """Cada template precisa ter as seções, dimensões e colunas que os gates exigem."""
    caminhos = {}
    if repo is not None:
        caminhos = {k: repo / v for k, v in TEMPLATES.items()}
    if template_define is not None:
        caminhos["define"] = template_define
    if not caminhos:
        print("  aviso  templates não checados: rode do clone do repo ou passe --repo")
        return True
    faltas = []
    for tipo, caminho in caminhos.items():
        if not caminho.is_file():
            faltas.append(f"{caminho} não encontrado")
            continue
        texto = caminho.read_text(encoding="utf-8")
        tem_secao = lambda s, texto=texto: re.search(rf"^## {re.escape(s)}\b", texto, re.M)
        linhas = md.prepara(texto)
        if tipo == "define":
            faltas += [f"DEFINE sem a seção '## {s}'" for s in define.SECOES if not tem_secao(s)]
            faltas += [f"DEFINE sem a dimensão '{d}'" for d in define.DIMENSOES if f"| {d}" not in texto]
            if not re.search(r"^### Pedido original\b", texto, re.M):
                faltas.append("DEFINE sem '### Pedido original' dentro do Registro")
            if not tem_secao("Provas"):
                faltas.append("DEFINE sem a seção '## Provas' (a do tamanho Médio)")
            faltas += faltas_de_provas(linhas, "DEFINE")
        elif tipo == "tasks":
            faltas += [f"TASKS sem a seção '## {s}'" for s in tasks.SECOES if not tem_secao(s)]
            if "| " + " | ".join(tasks.COLUNAS_TASK) + " |" not in texto:
                faltas.append("TASKS sem o cabeçalho da tabela de tasks: | " + " | ".join(tasks.COLUNAS_TASK) + " |")
            if not tasks.HISTORIA_RE.search("\n".join(l for l in texto.splitlines() if l.startswith("### H"))):
                faltas.append("TASKS sem um exemplo de história '### H1: …'")
            faltas += faltas_de_colunas(linhas, "Matriz de testes", tasks.COLUNAS_MATRIZ, "TASKS")
            faltas += faltas_de_colunas(linhas, "Gates", tasks.COLUNAS_GATES, "TASKS")
            faltas += faltas_de_provas(linhas, "TASKS")
        elif tipo == "design":
            faltas += [f"DESIGN sem a seção '## {s}'" for s in tasks.SECOES_DESIGN if not tem_secao(s)]
            for sec, cols in (("Abordagens", tasks.COLUNAS_ABORDAGEM), ("Componentes", tasks.COLUNAS_COMPONENTE),
                              ("Onde a regra roda", tasks.COLUNAS_REGRA),
                              ("Riscos e pontos de atenção", tasks.COLUNAS_RISCO),
                              ("Dado ruim e falhas", tasks.COLUNAS_DADO_RUIM)):
                faltas += faltas_de_colunas(linhas, sec, cols, "DESIGN")
            if not any(l.lstrip().startswith("**Confirmada**:") for l in linhas):
                faltas.append("DESIGN sem o exemplo da linha '**Confirmada**: A<n> — usuário: \"…\"'")
    for f in faltas:
        print(f"  FALHA  template: {f}")
    if verbose and not faltas:
        print(f"  ok     templates ({', '.join(sorted(caminhos))}) têm o que os gates leem")
    return not faltas


def roda_mutantes(nome_gate, mutantes, roda, verbose):
    ok = True
    for nome, estraga, args, esperado in mutantes:
        codigo, saida = roda(estraga, args)
        if not (codigo == 1 and esperado in saida):
            ok = False
            print(f"  FALHA  mutante sobreviveu ({nome_gate}): {nome} (exit {codigo}; esperava '{esperado}')\n{saida}")
        elif verbose:
            print(f"  ok     {nome_gate}: {nome}")
    return ok


def main(argv=None):
    p = argparse.ArgumentParser(prog="python3 -m sdd_gates selftest", description="Testa os gates por mutação.")
    p.add_argument("-v", "--verbose", action="store_true", help="mostra cada mutante")
    p.add_argument("--repo", type=Path, help="raiz do repo das skills (confere os templates)")
    p.add_argument("--template", type=Path, help="só o DEFINE_TEMPLATE.md da skill sdd-define")
    a = p.parse_args(argv)
    repo = a.repo or (REPO_PADRAO if (REPO_PADRAO / TEMPLATES["define"]).is_file() else None)
    if a.repo is not None and not a.repo.is_dir():
        print(f"repo não encontrado: {a.repo}", file=sys.stderr)
        return 2
    if a.template is not None and not a.template.is_file():
        print(f"template não encontrado: {a.template}", file=sys.stderr)
        return 2

    base = {"define": FIXTURE_DEFINE.read_text(encoding="utf-8"),
            "tasks": FIXTURE_TASKS.read_text(encoding="utf-8"),
            "design": FIXTURE_DESIGN.read_text(encoding="utf-8")}

    codigo, saida = roda_define(base["define"], "--aprovado", "--estrito")
    if codigo != 0:
        print("  FALHA  a fixture do DEFINE deveria passar limpa:\n" + saida)
        return 1
    codigo, saida = roda_tasks(base, "--aprovado", "--estrito")
    if codigo != 0:
        print("  FALHA  as fixtures do TASKS e do DESIGN deveriam passar limpas:\n" + saida)
        return 1
    medio = define_medio(base["define"])
    tasks_com_build = aprova(re.sub(r"^\*\*Build\*\*:.*$", '**Build**: `python3 -c "print(\'build ok\')"`',
                                    base["tasks"], count=1, flags=re.M))
    positivos = [
        ("o TASKS com --executar (Build: nenhum)", roda_tasks(base, "--executar", "--estrito")),
        ("o TASKS com --executar rodando o build", roda_tasks({**base, "tasks": tasks_com_build}, "--executar", "--estrito")),
        ("o DEFINE Médio com --aprovado", roda_define(medio, "--aprovado", "--estrito")),
        ("o DEFINE Médio com --executar rodando o build", roda_define(medio, "--executar", "--estrito")),
    ]
    status_mudado = aprova(base["define"]).replace("| **Status** | Aprovado |", "| **Status** | Em revisão |")
    positivos.append(("o DEFINE com o Status mudado depois de aprovar (o hash não muda)",
                      roda_define(status_mudado, "--aprovado", "--estrito")))
    # As chaves do Jira chegam depois da aprovação: gravar uma não pode invalidar o que foi aprovado
    tasks_com_jira = troca(troca(base["tasks"], "| **Épico (Jira)** | DADOS-412 |", "| **Épico (Jira)** | DADOS-900 |"),
                           "**Jira:** DADOS-413", "**Jira:** DADOS-901 (T1 DADOS-902, T2 DADOS-903, T3 DADOS-904)")
    define_com_jira = troca(base["define"], "| **Jira** | DADOS-412 |", "| **Jira** | DADOS-900 |")
    # Aprovação gravada pela 0.6.0, que punha as linhas do Jira no hash: subir os gates não a derruba
    com_hash_antigo = lambda t: troca(t, md.hash_artefato(t), md.hash_artefato(t, com_jira=True))
    positivos += [
        ("o TASKS com as chaves do Jira gravadas depois de aprovar",
         roda_tasks({**base, "tasks": tasks_com_jira}, "--aprovado", "--estrito")),
        ("o DEFINE com a chave do Jira gravada depois de aprovar",
         roda_define(define_com_jira, "--aprovado", "--estrito")),
        ("o plano sobre um DEFINE com a chave do Jira gravada depois de aprovar",
         roda_tasks({**base, "define": define_com_jira}, "--aprovado", "--estrito")),
        ("o TASKS e o DEFINE aprovados com o hash da 0.6.0",
         roda_tasks({**base, "tasks": com_hash_antigo(base["tasks"]), "define": com_hash_antigo(base["define"])},
                    "--aprovado", "--estrito")),
        (f"o DEFINE Médio com {define.MAX_CRITERIOS_MEDIO} critérios, o teto",
         roda_define(com_criterios(medio, define.MAX_CRITERIOS_MEDIO), "--estrito")),
        ("o DEFINE Médio acima do teto, já aprovado (só avisa)",
         roda_define(com_criterios(medio, define.MAX_CRITERIOS_MEDIO + 1), "--aprovado")),
    ]
    medio_exec = com_provas_exec(medio)
    tasks_exec = com_provas_exec(base["tasks"])
    arq_medio = lambda t: {"DEFINE_PEDIDOS_DIARIOS.md": t}
    arq_tasks = lambda t: {"TASKS_PEDIDOS_DIARIOS.md": t, "DEFINE_PEDIDOS_DIARIOS.md": base["define"]}
    positivos += [
        ("o gate provas no DEFINE Médio", roda_provas(arq_medio(medio_exec), "DEFINE_PEDIDOS_DIARIOS.md", [])),
        ("o gate provas com a saída do teste colorida",
         roda_provas(arq_medio(troca(medio_exec, "print('t::r1_1 PASSED')",
                                     "print('t::r1_1 \\x1b[32mPASSED\\x1b[0m\\x1b[32m [ 25%]\\x1b[0m')")),
                     "DEFINE_PEDIDOS_DIARIOS.md", [])),
        ("o gate provas só no R1.1, com a P4 vermelha",
         roda_provas(arq_medio(troca(medio_exec, *P4_VERMELHA)), "DEFINE_PEDIDOS_DIARIOS.md", ["--criterio", "R1.1"])),
        ("o gate provas no TASKS, só na T2, com a P4 vermelha",
         roda_provas(arq_tasks(troca(tasks_exec, *P4_VERMELHA)), "TASKS_PEDIDOS_DIARIOS.md", ["--task", "T2"])),
        ("o gate provas numa task que não cobre critério, com o build verde",
         roda_provas(arq_tasks(tasks_exec), "TASKS_PEDIDOS_DIARIOS.md", ["--task", "T1", "--estrito"])),
        ("o gate provas com Build: nenhum — motivo",
         roda_provas(arq_medio(troca(medio_exec, BUILD_VERDE, "**Build**: nenhum — repo novo")),
                     "DEFINE_PEDIDOS_DIARIOS.md", ["--estrito"])),
    ]
    codigo, saida = roda_provas(arq_medio(medio_exec), "DEFINE_PEDIDOS_DIARIOS.md", ["--json"])
    try:
        j = json.loads(saida)
        bom_json = j["ok"] and len(j["provas"]) == 6 and all(x["ok"] for x in j["provas"]) and j["artefato_sha256"] \
            and [b["ok"] for b in j["build"]] == [True]
    except (ValueError, KeyError, TypeError):
        bom_json = False
    positivos.append(("o gate provas com --json (o build e 6 provas, todos ok)", (0 if bom_json and codigo == 0 else 1, saida)))
    for nome, (codigo, saida) in positivos:
        if codigo != 0:
            print(f"  FALHA  {nome} deveria passar limpo:\n" + saida)
            return 1
    if a.verbose:
        print("  ok     fixtures do DEFINE (Grande e Médio), TASKS e DESIGN passam com --aprovado e --executar")

    ok = checa_templates(repo, a.template, a.verbose)
    ok &= roda_mutantes("define", MUTANTES_DEFINE,
                        lambda estraga, args: roda_define(estraga(base["define"]), *args), a.verbose)
    ok &= roda_mutantes("define (Médio)", MUTANTES_DEFINE_MEDIO,
                        lambda estraga, args: roda_define(estraga(medio), *args), a.verbose)

    def roda_um_tasks(alvo_estraga, args):
        alvo, estraga = alvo_estraga
        textos = dict(base)
        textos[alvo] = estraga(textos[alvo])
        return roda_tasks(textos, *args)

    ok &= roda_mutantes("tasks", [(n, (alvo, f), args, esp) for n, alvo, f, args, esp in MUTANTES_TASKS],
                        roda_um_tasks, a.verbose)

    artefatos = {"medio": ("DEFINE_PEDIDOS_DIARIOS.md", medio_exec, arq_medio),
                 "grande": ("DEFINE_PEDIDOS_DIARIOS.md", base["define"], arq_medio),
                 "tasks": ("TASKS_PEDIDOS_DIARIOS.md", tasks_exec, arq_tasks)}

    def roda_um_provas(alvo_estraga, args):
        alvo, estraga, opcoes = alvo_estraga
        nome_arq, texto, arquivos = artefatos[alvo]
        return roda_provas(arquivos(estraga(texto)), nome_arq, args, **opcoes)

    ok &= roda_mutantes("provas", [(n, (alvo, f, o), args, esp) for n, alvo, f, args, o, esp in MUTANTES_PROVAS],
                        roda_um_provas, a.verbose)

    n_define = len(MUTANTES_DEFINE) + len(MUTANTES_DEFINE_MEDIO)
    total = n_define + len(MUTANTES_TASKS) + len(MUTANTES_PROVAS)
    print(f"selftest: {'OK' if ok else 'FALHOU'} — {total} mutantes "
          f"({n_define} do gate define, {len(MUTANTES_TASKS)} do gate tasks, {len(MUTANTES_PROVAS)} do gate provas)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
