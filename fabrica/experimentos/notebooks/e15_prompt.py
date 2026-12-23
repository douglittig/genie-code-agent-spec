# Databricks notebook source
# E15 · O prompt inteiro chega ao agente por task value? É como a tarefa `entrada` do Job A o entrega.
# Tarefa deste notebook, antes da tarefa Genie Code "agente", cujo campo Prompt tem só
#   {{tasks.e15_prompt.values.prompt}}
# Monta o prompt de triagem de verdade, com uma issue inventada do tamanho máximo. A resposta do agente
# passa pela e02_resposta, que mostra a `versao_prompt` copiada: ela está no fim do prompt.

# COMMAND ----------

# MAGIC %run ./_caminho

# COMMAND ----------

import json

from fabrica_core import prompts, sanitiza

linha = "A tabela vendas.pedidos inclui pedidos cancelados, e a apuração do mês não bate. "
issue = sanitiza.texto("TESTE-15: filtro de cancelados. O trecho {{job.id}} precisa chegar com as chaves separadas.\n\n"
                       + linha * 120)
prompt = prompts.monta("triagem", issue_id="TESTE-15", issue_texto=issue)
dbutils.jobs.taskValues.set(key="prompt", value=prompt)
saida = {"experimento": "E15", "versao_prompt": prompts.identidade("triagem"), "caracteres": len(prompt),
         "em_json": prompts.tamanho_em_json(prompt), "limite": prompts.LIMITE_REFERENCIA,
         "termina_com": prompt[-40:]}
print(json.dumps(saida, ensure_ascii=False, indent=2))

# COMMAND ----------

dbutils.notebook.exit(json.dumps(saida, ensure_ascii=False))
