"""hash.py — imprime o hash do conteúdo de um artefato, para a linha **Aprovado**.

Rode na hora em que o usuário aprovar, e grave o valor no fim da linha:
  **Aprovado**: 2026-11-02 — v1.2 — usuário: "pode seguir" — sha256: <hash>

Com --aprovado e --executar, os gates define e tasks recalculam o hash e reprovam o
artefato que mudou depois de aprovado sem versão nova. O hash não diz quem aprovou.

O Status e as chaves do Jira (a linha da Identificação e a **Jira:** de cada história) mudam
depois da aprovação e ficam fora do hash.

Uso:
  python3 -m sdd_gates hash docs/specs/DEFINE_<FEATURE>.md
"""

import argparse
import sys
from pathlib import Path

from . import md


def main(argv=None):
    p = argparse.ArgumentParser(prog="python3 -m sdd_gates hash", description="Hash do conteúdo aprovado de um artefato.")
    p.add_argument("arquivo")
    a = p.parse_args(argv)
    caminho = Path(a.arquivo)
    if not caminho.is_file():
        print(f"arquivo não encontrado: {caminho}", file=sys.stderr)
        return 2
    print(md.hash_artefato(caminho.read_text(encoding="utf-8")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
