-- Degrau 0, passo 0.3 · Tabelas da fábrica. Roda o admin; o <sp_entrega> só escreve nelas.
-- execucoes, linha_base e triagens saem de fabrica_core/ (o teste confere que batem).
-- Troque <catalogo_dev>.

CREATE TABLE IF NOT EXISTS <catalogo_dev>.fabrica.execucoes (job_run_id STRING, job_id STRING, etapa STRING, issue_id STRING, fase STRING, pr_id STRING, rodada INT, tamanho STRING, resultado STRING, veredito STRING, decisao_humana STRING, aprovado_por STRING, artefato_sha256 STRING, revertido_30d BOOLEAN, contrato_valido BOOLEAN, erro STRING, versao_prompt STRING, versao_gates STRING, inicio TIMESTAMP, fim TIMESTAMP, dbus DECIMAL(18,6), custo_usd_lista DECIMAL(18,2), data_carga TIMESTAMP);

CREATE TABLE IF NOT EXISTS <catalogo_dev>.fabrica.linha_base (item_id STRING, etapa STRING, inicio TIMESTAMP, fim TIMESTAMP, horas_espera DOUBLE, fonte STRING, data_carga TIMESTAMP);

CREATE TABLE IF NOT EXISTS <catalogo_dev>.fabrica.triagens (job_run_id STRING, issue_id STRING, sinal STRING, tamanho STRING, confianca STRING, diagnostico STRING, ativos ARRAY<STRING>, criterios ARRAY<STRUCT<id: STRING, texto: STRING>>, perguntas_abertas ARRAY<STRING>, avisos ARRAY<STRING>, versao_prompt STRING, run_url STRING, data_carga TIMESTAMP);

-- A decisão do time, gravada ANTES de ver a triagem: quem vê a sugestão antes tende a concordar com
-- ela, e a comparação deixa de medir o agente. Vale a primeira decisão de cada issue, pelo mesmo motivo.
-- sinal: sinal, ruido ou pergunta. tamanho: S, M, L ou C (fabrica/prompts/triagem.md diz o que é cada um).
CREATE TABLE IF NOT EXISTS <catalogo_dev>.fabrica.decisoes_triagem (issue_id STRING NOT NULL, sinal STRING NOT NULL, tamanho STRING NOT NULL, decidido_por STRING, decidido_em TIMESTAMP, observacao STRING);

-- O que falta decidir: só a chave, sem a sugestão.
CREATE OR REPLACE VIEW <catalogo_dev>.fabrica.triagem_a_decidir AS
SELECT DISTINCT t.issue_id FROM <catalogo_dev>.fabrica.triagens t
LEFT ANTI JOIN <catalogo_dev>.fabrica.decisoes_triagem d ON d.issue_id = t.issue_id;

-- A sugestão ao lado da decisão. Issue sem decisão não aparece. É por aqui que o time lê a triagem;
-- ninguém do time recebe SELECT em `triagens`.
CREATE OR REPLACE VIEW <catalogo_dev>.fabrica.triagem_comparada AS
WITH t AS (
  SELECT * FROM <catalogo_dev>.fabrica.triagens
  QUALIFY row_number() OVER (PARTITION BY issue_id ORDER BY data_carga DESC, job_run_id DESC) = 1
), d AS (
  SELECT * FROM <catalogo_dev>.fabrica.decisoes_triagem
  QUALIFY row_number() OVER (PARTITION BY issue_id ORDER BY decidido_em ASC NULLS LAST) = 1
)
SELECT t.issue_id, d.sinal AS sinal_time, t.sinal AS sinal_fabrica, d.sinal = t.sinal AS bateu_sinal,
       d.tamanho AS tamanho_time, t.tamanho AS tamanho_fabrica, d.tamanho = t.tamanho AS bateu_tamanho,
       t.confianca, t.diagnostico, t.ativos, t.criterios, t.perguntas_abertas, t.avisos,
       d.decidido_por, d.decidido_em, d.observacao, t.versao_prompt, t.run_url
FROM t JOIN d ON d.issue_id = t.issue_id;
