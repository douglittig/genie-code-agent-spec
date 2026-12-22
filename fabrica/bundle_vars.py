"""Exporta as variáveis do bundle a partir de ambiente/variaveis.json (bloco "bundle").

Uso, de dentro de fabrica/:  vars="$(python3 bundle_vars.py)" && eval "$vars"
(em duas partes porque `eval "$(...)"` engole o erro e o deploy seguiria sem as variáveis)
Assim o valor real fica só em ambiente/, e o databricks.yml do framework só tem variáveis.
"""

import shlex
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from fabrica_core import config  # noqa: E402

OBRIGATORIAS = ("sp_entrega", "sp_deploy", "grupo_operacao", "aviso_email", "node_type_id")


def exports(cfg):
    b = cfg.get("bundle") or {}
    faltam = [k for k in OBRIGATORIAS if not str(b.get(k) or "").strip()]
    if faltam:
        raise ValueError(f"ambiente/variaveis.json: preencha bundle.{', bundle.'.join(faltam)}")
    return [f"export BUNDLE_VAR_{k}={shlex.quote(str(v))}" for k, v in sorted(b.items()) if str(v).strip()]


if __name__ == "__main__":
    print("\n".join(exports(config.carrega(config.raiz_do_repo(Path(__file__).parent)))))
