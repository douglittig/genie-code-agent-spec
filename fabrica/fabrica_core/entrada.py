"""entrada.py — tarefa 1 do Job A: decide se o run pode chamar o agente.

Roda com a identidade do agente, mas o código é fixado num commit (D7): o agente não o
muda. Recusar aqui é barato; o que chega ao agente vira prompt.
"""

from . import config, jira, prompts, sanitiza

# Começo da exceção com que a tarefa termina ao recusar. O Job B a procura no erro do run para
# separar recusa (a issue não pode seguir) de queda (o cluster não subiu, a view sumiu).
RECUSA = "entrada recusou o run"

STATUS_FECHADOS = ("done", "concluído", "concluido", "fechado", "closed", "resolvido", "resolved", "cancelado")


def confere(issue_id, fase, issue, cfg):
    """Lista de motivos para recusar (vazia = pode seguir)."""
    erros = []
    if not jira.chave_valida(issue_id):
        return [f"issue_id inválido: {issue_id!r}"]
    if fase not in config.FASES:
        return [f"fase desconhecida: {fase!r} (use {', '.join(config.FASES)})"]
    if fase not in cfg["fases_habilitadas"]:
        erros.append(f"fase '{fase}' não está habilitada neste ambiente (fases_habilitadas: {cfg['fases_habilitadas']})")
    if not issue:
        return erros + [f"{issue_id} não está em issues_fabrica: sem a label, fora do projeto, ou a extração ainda não a trouxe"]
    projeto = cfg["jira"].get("projeto")
    if projeto and not issue_id.startswith(projeto + "-"):
        erros.append(f"issue {issue_id} fora do projeto {projeto}")
    f = issue.get("fields", {})
    label = cfg["jira"]["label_fabrica"]
    if label not in (f.get("labels") or []):
        erros.append(f"issue sem a label '{label}'")
    permitidos = cfg["jira"].get("autores_permitidos") or []
    if not permitidos:
        erros.append("jira.autores_permitidos está vazio: sem a lista, qualquer pessoa dispararia o agente")
    elif jira.label_adicionada_por(issue, label) not in permitidos:
        erros.append("a label não foi posta por um autor permitido (jira.autores_permitidos), ou o histórico não diz por quem")
    status = ((f.get("status") or {}).get("name") or "").lower()
    if status in STATUS_FECHADOS:
        erros.append(f"issue com status '{status}'")
    return erros


def texto(issue, comentarios, cfg):
    """Texto sanitizado da issue. Comentário só de autor permitido."""
    permitidos = set(cfg["jira"].get("autores_permitidos") or [])
    validos = [c for c in comentarios if c["conta"] in permitidos and not c["texto"].startswith("[fábrica")]
    return sanitiza.texto_da_issue(issue, validos)


def prompt(issue_id, fase, texto_):
    """(prompt inteiro da fase, para o task value `prompt`; motivos para recusar)."""
    p = prompts.monta(fase, issue_id=issue_id, issue_texto=texto_)
    n = prompts.tamanho_em_json(p)
    if n >= prompts.LIMITE_REFERENCIA:
        return p, [f"o prompt ocupa {n} caracteres em JSON, e a tarefa do agente só recebe {prompts.LIMITE_REFERENCIA}: encurte a issue"]
    return p, []
