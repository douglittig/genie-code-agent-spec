#!/usr/bin/env bash
# Lint do repo: Python (ruff), shell (shellcheck) e workflows (actionlint).
# A CI (.github/workflows/lint.yml) e a máquina local rodam este mesmo script; as versões
# ficam fixadas só aqui. Precisa do uv (https://docs.astral.sh/uv/).
#
# Uso: .github/scripts/lint.sh     (roda os três e sai com 1 se algum reprovar)
set -uo pipefail

RUFF="ruff@0.17.8"
SHELLCHECK="shellcheck-py==0.12.0.1"
ACTIONLINT="actionlint-py==1.7.12.25"

cd "$(dirname "$0")/../.." || exit 2
command -v uvx >/dev/null || { echo "uvx não encontrado: instale o uv" >&2; exit 2; }

falhou=0
passo() {
  local nome=$1
  shift
  echo "== $nome"
  if "$@"; then echo "ok"; else falhou=1; fi
}

passo "ruff" uvx "$RUFF" check .
passo "shellcheck" uvx --from "$SHELLCHECK" shellcheck .github/scripts/*.sh
# Com o shellcheck junto, o actionlint confere também os blocos `run:`
passo "actionlint" uvx --with "$SHELLCHECK" --from "$ACTIONLINT" actionlint \
  .github/workflows/*.yml fabrica/exemplos/ci/github-actions.yml

exit "$falhou"
