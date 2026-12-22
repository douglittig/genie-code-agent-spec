"""tempo.py — datas ISO 8601 de Jira, GitHub, Bitbucket e Jobs API num formato só."""

import re
from datetime import datetime, timezone

_FUSO_SEM_DOIS_PONTOS = re.compile(r"([+-]\d{2})(\d{2})$")
_FRACAO = re.compile(r"\.(\d+)")


def data(texto):
    """datetime com fuso (UTC se vier sem), ou None."""
    if not texto:
        return None
    t = texto.strip().replace("Z", "+00:00")
    t = _FUSO_SEM_DOIS_PONTOS.sub(r"\1:\2", t)
    t = _FRACAO.sub(lambda m: "." + m.group(1)[:6].ljust(6, "0"), t)
    d = datetime.fromisoformat(t)
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def de_ms(ms):
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc) if ms else None


def horas(inicio, fim):
    if inicio is None or fim is None:
        return None
    return round((fim - inicio).total_seconds() / 3600, 2)
