"""Mede a triagem do agente contra a decisão das pessoas. Roda na sua máquina, no clone privado.

Uso, de dentro de fabrica/:
  python3 avalia.py prompt PROJ-1        o prompt pronto do caso, para colar no Genie Code
  python3 avalia.py prompt               o prompt para colar na UI do job (plano B do E15)
  python3 avalia.py confere RODADA       se cada resposta passa no contrato; não precisa de gabarito
  python3 avalia.py pessoas              quanto as pessoas concordam entre si
  python3 avalia.py nota RODADA          a nota de uma rodada à mão, contra a régua
  python3 avalia.py sombra ARQUIVO.csv   a nota do degrau 1, da view triagem_comparada exportada

Tudo mora em ambiente/evals/triagem/:
  casos/PROJ-1.md                 o texto da issue, com os comentários que valem
  decisoes.csv                    issue_id,quem,sinal,tamanho: uma linha por pessoa; `gabarito` desempata
  regua.json                      os números que valem, fechados antes do primeiro resultado
  respostas/RODADA/PROJ-1.1.json  a resposta do agente, como veio; .2 e .3 são repetições

Sai com 0 se passou na régua, 1 se não passou e 2 se falta alguma coisa para medir.
"""

import csv
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from fabrica_core import config, evals, jira, prompts, sanitiza, triagem  # noqa: E402


def _csv(caminho, colunas):
    texto = caminho.read_text(encoding="utf-8-sig")
    separador = ";" if ";" in texto.split("\n", 1)[0] else ","  # planilha em português salva com ;
    linhas = csv.DictReader(texto.splitlines(keepends=True), delimiter=separador)
    faltam = [c for c in colunas if c not in (linhas.fieldnames or [])]
    if faltam:
        raise ValueError(f"{caminho}: faltam as colunas {', '.join(faltam)}")
    return list(linhas)


def _regua(raiz):
    regua = config.carrega(raiz, "evals/triagem/regua.json")
    erros = evals.confere_regua(regua)
    if erros:
        raise ValueError("regua.json: " + "; ".join(erros))
    return regua


def _uma_versao(versoes, onde):
    if len(set(versoes)) > 1:
        achadas = ", ".join(f"{v} ({n})" for v, n in Counter(versoes).most_common())
        raise ValueError(f"{onde} mistura prompts: {achadas}. A nota é de um prompt só")
    return versoes[0] if versoes else None


def _mostra(titulo, m):
    def fr(v):
        return "não medido" if v is None else f"{v:.0%}"
    print(titulo)
    ic = m["sinal_ic95"]
    print(f"  sinal: {fr(m['sinal'])} ({m['sinal_acertos']} de {m['casos']}"
          + (f"; a taxa real fica entre {fr(ic[0])} e {fr(ic[1])}" if ic else "") + ")")
    print(f"  quem chuta sempre a classe mais comum: {fr(m['sinal_de_quem_chuta'])}")
    print(f"  tamanho: {fr(m['tamanho_exato'])} exato, {fr(m['tamanho_folga_1'])} com folga de 1 nível "
          f"({m['tamanho_casos']} casos em que os dois disseram sinal)")


def _veredito(regras):
    print("\nRégua")
    for regra, ok, medido in regras:
        print(f"  {'passou ' if ok else 'REPROVOU'} {regra}: {medido}")
    return 0 if all(ok for _, ok, _ in regras) else 1


def cmd_prompt(raiz, issue_id=None):
    if issue_id is None:
        # As referências ficam para o job resolver. A versão e o schema já vão no texto.
        print(prompts.monta("triagem", issue_id="{{issue_id}}", issue_texto="{{tasks.entrada.values.issue_texto}}"))
        return 0
    if not jira.chave_valida(issue_id):
        raise ValueError(f"chave de issue inválida: {issue_id!r}")
    caso = raiz / "ambiente" / "evals" / "triagem" / "casos" / f"{issue_id}.md"
    print(prompts.monta("triagem", issue_id=issue_id, issue_texto=sanitiza.texto(caso.read_text(encoding="utf-8"))))
    return 0


def _decisoes(raiz):
    return evals.decisoes(_csv(raiz / "ambiente" / "evals" / "triagem" / "decisoes.csv", ("issue_id", "quem", "sinal", "tamanho")))


def cmd_pessoas(raiz):
    decisoes = _decisoes(raiz)
    m = evals.entre_pessoas(decisoes)
    if not m["casos"]:
        raise ValueError("decisoes.csv: nenhum caso decidido por duas pessoas")
    _mostra("Uma pessoa contra a outra", m)
    sem = evals.gabarito(decisoes)[1]
    if sem:
        print(f"  sem gabarito (discordaram, ou só uma decidiu): {', '.join(sem)}")
    return 0


def _conferidas(raiz, rodada, versao_prompt=None):
    """(arquivo, issue, resultado do gate) de cada resposta da rodada."""
    pasta = raiz / "ambiente" / "evals" / "triagem" / "respostas" / rodada
    arquivos = [(*f.name.split("."), f) for f in pasta.glob("*.json")]
    ruins = [a[-1].name for a in arquivos if len(a) != 4 or not jira.chave_valida(a[0]) or not a[1].isdigit()]
    if ruins or not arquivos:
        raise ValueError(f"{pasta}: " + (f"nome fora do padrão PROJ-1.1.json: {', '.join(ruins)}" if ruins else "sem respostas"))
    return [(f, issue, triagem.confere(f.read_text(encoding="utf-8"), issue, {}, versao_prompt))
            for issue, _, _, f in sorted(arquivos, key=lambda a: (a[0], int(a[1])))]


def cmd_confere(raiz, rodada):
    codigo = 0
    for f, _, r in _conferidas(raiz, rodada, prompts.identidade("triagem")):
        resumo = f"{r['sinal']} · {r['tamanho']} · confiança {r['triagem']['confianca']}" if r["ok"] else "; ".join(r["erros"])
        print(f"{'passou  ' if r['ok'] else 'REPROVOU'} {f.name}: {resumo}")
        for aviso in r["avisos"]:
            print(f"           aviso: {aviso}")
        codigo = codigo if r["ok"] else 1
    return codigo


def cmd_nota(raiz, rodada):
    regua = _regua(raiz)
    decisoes = _decisoes(raiz)
    certo, sem = evals.gabarito(decisoes)
    respostas, versoes, invalidas = {}, [], []
    for f, issue, r in _conferidas(raiz, rodada):
        if r["versao_prompt"]:
            versoes.append(r["versao_prompt"])
        if not r["ok"]:
            invalidas.append(f"{f.name}: {'; '.join(r['erros'])}")
        respostas.setdefault(issue, []).append((r["sinal"], r["tamanho"]) if r["ok"] else None)
    versao = _uma_versao(versoes, f"a rodada {rodada}")
    # Vale a primeira resposta de cada caso: as repetições medem se ela muda, não dão outra chance.
    m = evals.mede([(i, certo[i], respostas[i][0]) for i in sorted(certo) if i in respostas])
    _mostra(f"Rodada {rodada} · prompt {versao}", m)
    entre = evals.entre_pessoas(decisoes)
    if entre["casos"]:
        _mostra("Uma pessoa contra a outra", entre)
    for nome, itens in (("resposta fora do contrato", invalidas), ("sem gabarito, fora da conta", sem),
                        ("sem resposta nesta rodada, fora da conta", sorted(set(certo) - set(respostas))),
                        ("resposta sem decisão em decisoes.csv, fora da conta", sorted(set(respostas) - set(decisoes)))):
        if itens:
            print(f"\n{nome}:\n  " + "\n  ".join(itens))
    codigo = _veredito(evals.julga(m, regua, regua["casos_min"], *evals.repeticao(respostas, regua["repeticao_vezes"])))
    if versao != prompts.identidade("triagem"):
        print(f"\nO prompt deste clone é {prompts.identidade('triagem')}: esta nota não vale para ele.")
        return 1
    return codigo


def cmd_sombra(raiz, arquivo):
    regua = _regua(raiz)
    linhas = _csv(Path(arquivo), ("issue_id", "sinal_time", "tamanho_time", "sinal_fabrica", "tamanho_fabrica", "versao_prompt"))
    versao = _uma_versao([l["versao_prompt"] for l in linhas], arquivo)
    pares = [(l["issue_id"], evals.par(l, "sinal_time", "tamanho_time", l["issue_id"]),
              evals.par(l, "sinal_fabrica", "tamanho_fabrica", l["issue_id"])) for l in linhas]
    m = evals.mede(pares)
    _mostra(f"Sombra · prompt {versao}", m)
    print("\nFora desta conta: as respostas que não passaram no contrato e a repetição. As duas saem das consultas do aceite.")
    return _veredito(evals.julga(m, regua, regua["casos_min_sombra"]))


COMANDOS = {"prompt": (cmd_prompt, (0, 1)), "confere": (cmd_confere, (1,)), "pessoas": (cmd_pessoas, (0,)), "nota": (cmd_nota, (1,)), "sombra": (cmd_sombra, (1,))}


def main(args, raiz=None):
    if not args or args[0] not in COMANDOS or len(args) - 1 not in COMANDOS[args[0]][1]:
        print(__doc__, file=sys.stderr)
        return 2
    try:
        # O prompt do job não depende de ambiente/: sai também do framework.
        raiz = raiz or (None if args == ["prompt"] else config.raiz_do_repo(Path(__file__).parent))
        return COMANDOS[args[0]][0](raiz, *args[1:])
    except (ValueError, OSError) as e:
        print(f"avalia: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
