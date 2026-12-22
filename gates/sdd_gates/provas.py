"""provas.py — gate que RODA o Build e as provas de aceite (seção ## Provas).

Os gates define e tasks conferem que cada critério tem uma prova escrita. Este roda a
prova: cada `Run <nome>` uma vez, procurando na saída a linha esperada de cada prova que
usa o grupo, e cada prova solta, pelo código de saída. Passeio no dado não roda por
código: vira aviso, e o resultado fica registrado no state pela pessoa ou pelo agente.

Antes das provas, roda os comandos da linha **Build** (build, lint e validação do repo),
sempre todos: com --task, com --criterio e até na task que não cobre critério. O --executar
já exigiu esse Build verde antes da primeira mudança, então vermelho aqui é coisa do Build.

Onde estão as provas: no DEFINE, no tamanho Médio; no TASKS, no Grande e no Complexo.
No fim de cada task do Build, rode com --task T<n> (as provas dos critérios da task); no
fim do Build, sem filtro (todas).

Erros (exit 1):
  - a seção ## Provas tem erro de formato (o mesmo que os gates define e tasks reprovam)
  - DEFINE Grande ou Complexo (as provas ficam no TASKS), ou DEFINE sem tamanho
  - --task que não existe no plano, ou --criterio que não existe no DEFINE
  - um comando da linha **Build** que saiu com código diferente de 0
  - a linha esperada de uma prova `run` não apareceu na saída do Run
  - prova solta que saiu com código diferente de 0
Avisos (exit 1 só com --estrito):
  - prova de passeio (não roda por código)
  - pasta que não é repositório git, ou árvore com mudança não commitada: a prova vale para
    o que está no disco, e o commit do relatório não diz o que rodou

Uso:
  python3 -m sdd_gates provas docs/planning/TASKS_<FEATURE>.md [--task T3] [--define …]
  python3 -m sdd_gates provas docs/specs/DEFINE_<FEATURE>.md [--criterio R1.2]
        [--repo <raiz do projeto>] [--json] [--estrito]

Os comandos rodam na raiz do projeto (--repo; padrão: a pasta atual), como o projeto os
roda. --json imprime só um objeto JSON com o resultado, para quem lê o gate por código.

Códigos de saída: 0 ok, 1 o build ou alguma prova não passou, 2 erro de uso.
"""

import argparse
import json
import re
import sys
from pathlib import Path

from . import __version__, define, execucao, md, tasks


def _linha_no_texto(esperada, saida):
    alvo = re.sub(r"\s+", " ", esperada).strip()
    return any(alvo in re.sub(r"\s+", " ", linha) for linha in saida.splitlines())


def _ultima_linha(saida):
    linhas = [l.strip() for l in saida.strip().splitlines() if l.strip()]
    return linhas[-1][:120] if linhas else "sem saída"


def _git(repo):
    """(commit ou None, árvore suja?)."""
    codigo, saida = execucao.roda("git rev-parse HEAD", repo)
    if codigo != 0:
        return None, None
    _, status = execucao.roda("git status --porcelain", repo)
    return saida.strip().splitlines()[0], bool(status.strip())


def le_artefato(caminho, def_caminho, rel):
    """(linhas preparadas, criterios do DEFINE, {task: criterios} ou None)."""
    linhas = md.prepara(caminho.read_text(encoding="utf-8"))
    if md.secao(linhas, "Histórias", nivel=2) is not None:
        def_linhas = md.prepara(def_caminho.read_text(encoding="utf-8")) if def_caminho else []
        criterios = define.criterios_do_define(def_linhas)
        if not criterios:
            rel.erro("DEFINE da feature sem critérios de aceite: passe --define")
        mudo = md.Relatorio("")  # o gate tasks já reprova a estrutura do plano; aqui só se lê
        niveis = tasks.le_gates(linhas, mudo)
        mapa, _ = tasks.le_tasks(tasks.historias(linhas), set(criterios), niveis, mudo)
        return linhas, criterios, mapa
    tam = md.tamanho(linhas)
    if tam in ("grande", "complexo"):
        rel.erro(f"DEFINE {tam}: no Grande e no Complexo as provas ficam no TASKS; rode o gate no TASKS_<FEATURE>.md")
    elif tam is None:
        rel.erro("DEFINE sem 'Tamanho' na Identificação: o gate não sabe onde estão as provas")
    return linhas, define.criterios_do_define(linhas), None


def valida(caminho, def_caminho=None, task=None, criterio=None, repo=None):
    rel = md.Relatorio(f"sdd_gates provas {caminho.name}")
    resultado = {"gate": "provas", "versao": __version__, "artefato": caminho.name,
                 "artefato_sha256": md.hash_artefato(caminho.read_text(encoding="utf-8")),
                 "commit": None, "arvore_suja": None, "build": [], "provas": []}
    linhas, criterios, mapa = le_artefato(caminho, def_caminho, rel)
    sec = md.secao(linhas, "Provas", nivel=2)
    if sec is None:
        rel.erro("sem a seção '## Provas'")
    if rel.erros:
        return rel, resultado
    info = md.confere_provas(sec, criterios, rel)
    if rel.erros:
        rel.erros.insert(0, "a seção ## Provas tem erro de formato: corrija (os gates define e tasks dizem o mesmo) e rode de novo")
        return rel, resultado

    # Quais provas rodar
    alvo = None
    if task:
        if mapa is None:
            rel.erro("--task vale só no TASKS; no DEFINE Médio use --criterio")
        elif task not in mapa:
            rel.erro(f"task {task} não existe no plano")
        else:
            alvo = set(mapa[task])
            if not alvo:
                rel.nota(f"{task} não cobre critério: nenhuma prova a rodar (o Build e o nível de gate da task a fecham)")
    if criterio:
        if criterio not in criterios:
            rel.erro(f"critério {criterio} não existe no DEFINE")
        else:
            alvo = (alvo or set()) | {criterio}
    if rel.erros:
        return rel, resultado
    escolhidas = [p for p in info["provas"]
                  if alvo is None or set(md.ID_CRITERIO_RE.findall(p[1])) & alvo]

    # Onde roda
    pasta = Path(repo) if repo else Path.cwd()
    commit, suja = _git(pasta)
    resultado["commit"], resultado["arvore_suja"] = commit, suja
    if commit is None:
        rel.aviso(f"{pasta} não é um repositório git: o relatório não diz em que commit as provas rodaram")
    elif suja:
        rel.aviso(f"árvore com mudança não commitada: as provas valem para o disco, não para o commit {commit[:12]}")
    else:
        rel.nota(f"commit {commit[:12]}, árvore limpa")

    # O Build inteiro, sempre: a task pode quebrar o lint ou o bundle sem quebrar prova nenhuma
    if not info["build"]:
        rel.nota("build: nenhum comando (Build: nenhum — motivo)")
    for cmd in info["build"]:
        codigo, saida = execucao.roda(cmd, pasta)
        item = {"comando": cmd, "ok": codigo == 0, "detalhe": ""}
        if item["ok"]:
            rel.nota(f"build: `{cmd}` passou")
        else:
            item["detalhe"] = f"saiu com {codigo}; última linha: {_ultima_linha(saida)}"
            rel.erro(f"build vermelho: `{cmd}` {item['detalhe']}. Corrija o código, não o comando: mudar a linha "
                     "**Build** é mudar o que foi aprovado")
        resultado["build"].append(item)

    # Cada Run uma vez, só os que as provas escolhidas usam
    saidas = {}
    for pid, afirmacao, lista in escolhidas:
        refs = ", ".join(md.ID_CRITERIO_RE.findall(afirmacao))
        for texto in lista:
            tipo, valor, esperado = md.tipo_da_prova(texto)
            item = {"prova": pid, "criterios": refs, "tipo": tipo, "ok": None, "detalhe": ""}
            if tipo == "run":
                if valor not in saidas:
                    saidas[valor] = execucao.roda(info["runs"][valor], pasta)
                codigo, saida = saidas[valor]
                item["ok"] = _linha_no_texto(esperado, saida)
                if item["ok"]:
                    rel.nota(f"{pid} ({refs}): passou — '{esperado[:60]}' na saída de Run {valor}")
                else:
                    item["detalhe"] = f"saiu com {codigo}; última linha: {_ultima_linha(saida)}"
                    rel.erro(f"{pid} ({refs}) não passou: a linha '{esperado[:60]}' não apareceu na saída de "
                             f"Run {valor} (`{info['runs'][valor]}`, {item['detalhe']})")
            elif tipo == "solta":
                codigo, saida = execucao.roda(valor, pasta)
                item["ok"] = codigo == 0
                if item["ok"]:
                    rel.nota(f"{pid} ({refs}): passou — `{valor[:60]}` saiu com 0")
                else:
                    item["detalhe"] = f"saiu com {codigo}; última linha: {_ultima_linha(saida)}"
                    rel.erro(f"{pid} ({refs}) não passou: `{valor[:60]}` {item['detalhe']}")
            else:
                item["detalhe"] = valor
                rel.aviso(f"{pid} ({refs}) é passeio e não roda por código: registre no state o que a consulta "
                          f"mostrou ({valor[:60]})")
            resultado["provas"].append(item)
    return rel, resultado


def main(argv=None):
    p = argparse.ArgumentParser(prog="python3 -m sdd_gates provas", description="Roda a linha Build e as provas de aceite.")
    p.add_argument("arquivo", help="TASKS_<FEATURE>.md (Grande, Complexo) ou DEFINE_<FEATURE>.md (Médio)")
    p.add_argument("--define", help="caminho do DEFINE (só com TASKS; padrão: procura pelo nome da feature)")
    p.add_argument("--task", help="o Build e só as provas dos critérios desta task (fim de cada task do Build)")
    p.add_argument("--criterio", help="o Build e só as provas deste critério (ex.: R1.2)")
    p.add_argument("--repo", help="raiz do projeto, onde os comandos rodam (padrão: a pasta atual)")
    p.add_argument("--json", action="store_true", help="imprime só o resultado em JSON")
    p.add_argument("--estrito", action="store_true", help="avisos também reprovam")
    a = p.parse_args(argv)
    caminho = Path(a.arquivo)
    if not caminho.is_file():
        print(f"arquivo não encontrado: {caminho}", file=sys.stderr)
        return 2
    def_caminho = None
    m = re.fullmatch(r"TASKS_(.+)\.md", caminho.name)
    if m or a.define:
        def_caminho = tasks.acha("DEFINE", "specs", m.group(1) if m else "", caminho, a.define)
        if def_caminho is None or not def_caminho.is_file():
            print("DEFINE da feature não encontrado; passe --define", file=sys.stderr)
            return 2
    rel, resultado = valida(caminho, def_caminho, a.task, a.criterio, a.repo)
    falhou = bool(rel.erros) or (a.estrito and bool(rel.avisos))
    if a.json:
        resultado.update(ok=not falhou, erros=rel.erros, avisos=rel.avisos)
        print(json.dumps(resultado, ensure_ascii=False))
        return 1 if falhou else 0
    return rel.imprime_e_sai(estrito=a.estrito)


if __name__ == "__main__":
    sys.exit(main())
