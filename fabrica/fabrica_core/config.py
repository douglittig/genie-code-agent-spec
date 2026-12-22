"""config.py — `ambiente/variaveis.json`, no clone privado de quem adota (D15).

Não tem segredo: tokens ficam em secret scopes, e aqui vai só o nome do scope e da
chave. Modelo em `fabrica/exemplos/ambiente/variaveis.json`.
"""

import json
import re
from pathlib import Path

FASES = ("triagem", "spec", "adr", "plano", "design", "build")
FONTES = ("tabela", "api")
OBRIGATORIOS = ("catalogo_dev", "schema_fabrica", "jira", "segredos", "git", "fases_habilitadas")
SHA_RE = re.compile(r"^[0-9a-f]{40}$")
PLACEHOLDER_RE = re.compile(r"<[^<>]+>")


def raiz_do_repo(de=None):
    """Pasta que tem `fabrica/` e `ambiente/`, subindo a partir de `de` (ou deste arquivo)."""
    p = Path(de or __file__).resolve()
    for d in [p, *p.parents]:
        if (d / "fabrica").is_dir() and (d / "ambiente").is_dir():
            return d
    raise FileNotFoundError("não achei a raiz do clone (pasta com fabrica/ e ambiente/): "
                            "copie fabrica/exemplos/ambiente/ para ambiente/ e preencha")


def carrega(raiz=None, arquivo="variaveis.json"):
    """JSON de `ambiente/`. Recusa `<placeholder>` esquecido em qualquer ponto do valor, também
    dentro de URL e de lista: um ativo crítico escrito como `<catalogo_prod>.x` nunca casaria,
    e a mudança passaria como rotina sem aviso."""
    caminho = (Path(raiz) if raiz else raiz_do_repo()) / "ambiente" / arquivo
    cfg = json.loads(caminho.read_text(encoding="utf-8"))
    if arquivo == "variaveis.json":
        faltam = [c for c in OBRIGATORIOS if c not in cfg]
        if faltam:
            raise ValueError(f"{caminho}: faltam {', '.join(faltam)}")
        ruins = [f for f in cfg["fases_habilitadas"] if f not in FASES]
        if ruins:
            raise ValueError(f"{caminho}: fases desconhecidas em fases_habilitadas: {ruins}")
        erros = _confere_jira(cfg)
        if erros:
            raise ValueError(f"{caminho}: {'; '.join(erros)}")
    sobrou = [k for k, v in _folhas(cfg) if isinstance(v, str) and PLACEHOLDER_RE.search(v)]
    if sobrou:
        raise ValueError(f"{caminho}: placeholder não preenchido em {', '.join(sobrou)}")
    return cfg


def _confere_jira(cfg):
    erros = []
    for bloco, campo in (("jira", "comenta"), ("disparo", "ligado")):
        v = (cfg.get(bloco) or {}).get(campo, False)
        if not isinstance(v, bool):  # "false", entre aspas, seria verdadeiro
            erros.append(f"{bloco}.{campo} precisa ser true ou false, sem aspas")
    if fonte(cfg) not in FONTES:
        erros.append(f"jira.fonte desconhecida: {fonte(cfg)!r} (use {' ou '.join(FONTES)})")
    try:
        frescor_max_horas(cfg)
    except ValueError as e:
        erros.append(str(e))
    if disparo_ligado(cfg):
        if fonte(cfg) != "tabela":
            erros.append("disparo.ligado só vale com jira.fonte = tabela; com a API, quem dispara é a automação do Jira")
        for le in (disparo_max, disparo_tentativas):
            try:
                le(cfg)
            except ValueError as e:
                erros.append(str(e))
    return erros


def fonte(cfg):
    """De onde a issue vem: "tabela" (padrão) ou "api"."""
    return cfg["jira"].get("fonte", "tabela")


def comenta_no_jira(cfg):
    return cfg["jira"].get("comenta", False) is True


def disparo_ligado(cfg):
    return (cfg.get("disparo") or {}).get("ligado", False) is True


def disparo_max(cfg):
    return _inteiro(cfg, "disparo", "max_por_ronda", 5)


def disparo_tentativas(cfg):
    """Quantos runs que caíram uma issue pode ter antes de sair da fila."""
    return _inteiro(cfg, "disparo", "max_tentativas", 3)


def frescor_max_horas(cfg):
    """Quanto tempo o projeto pode ficar sem nenhuma novidade nas issues antes de a fábrica
    suspeitar da extração. Precisa cobrir o fim de semana."""
    return _inteiro(cfg, "jira", "frescor_max_horas", 72)


def _inteiro(cfg, bloco, campo, padrao):
    n = (cfg.get(bloco) or {}).get(campo, padrao)
    if isinstance(n, bool) or not isinstance(n, int) or n < 1:
        raise ValueError(f"{bloco}.{campo} precisa ser um inteiro a partir de 1")
    return n


def _folhas(d, prefixo=""):
    for k, v in (d.items() if isinstance(d, dict) else enumerate(d)):
        if isinstance(v, (dict, list)):
            yield from _folhas(v, f"{prefixo}{k}.")
        else:
            yield f"{prefixo}{k}", v


def tabela(cfg, nome):
    return f"{cfg['catalogo_dev']}.{cfg['schema_fabrica']}.{nome}"


def job_a(cfg):
    """(job_id, commit) do Job A, do bloco `job_a` de variaveis.json.

    O bloco é opcional para carregar: o commit que o Job A fixa não tem como conter o
    próprio SHA, nem o ID de um job que ainda não existe. Ele é preenchido num commit
    seguinte, que só o Job B lê (fabrica/degraus/1-triagem.md). Fica no arquivo, e não em
    parâmetro de job, porque parâmetro se sobrescreve no `run-now`.
    """
    j = cfg.get("job_a") or {}
    job_id, commit = str(j.get("id") or "").strip(), str(j.get("commit") or "").strip().lower()
    if not job_id.isdigit():
        raise ValueError("variaveis.json: job_a.id vazio ou não numérico (preencha depois de criar o Job A)")
    if not SHA_RE.match(commit):
        raise ValueError("variaveis.json: job_a.commit precisa ser o SHA completo (40 caracteres) que o Job A fixa")
    return job_id, commit


def job_a_run_as(cfg):
    """O application ID com que o Job A tem de rodar (o <sp_agente>)."""
    run_as = str((cfg.get("job_a") or {}).get("run_as") or "").strip()
    if not run_as:
        raise ValueError("variaveis.json: job_a.run_as vazio (o application ID do <sp_agente>)")
    return run_as
