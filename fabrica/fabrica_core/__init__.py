"""fabrica_core — código da fábrica agêntica de dados que não depende do Databricks.

Só biblioteca padrão: roda no cluster do job sem `pip install` (handoff, D10) e é testado
fora do Databricks (`python3 -m unittest discover -s fabrica/tests`). Os notebooks em
`fabrica/notebooks/` só leem parâmetros, chamam estas funções e devolvem o resultado.
"""

__version__ = "0.2.0"
