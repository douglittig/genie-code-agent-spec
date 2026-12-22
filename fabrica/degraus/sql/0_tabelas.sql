-- Degrau 0, passo 0.3 · Tabelas da fábrica. Roda o admin; o <sp_entrega> só escreve nelas.
-- Gerado de fabrica_core/execucoes.py e fabrica_core/linha_base.py (o teste confere que bate).
-- Troque <catalogo_dev>.

CREATE TABLE IF NOT EXISTS <catalogo_dev>.fabrica.execucoes (job_run_id STRING, job_id STRING, etapa STRING, issue_id STRING, fase STRING, pr_id STRING, rodada INT, tamanho STRING, resultado STRING, veredito STRING, decisao_humana STRING, aprovado_por STRING, artefato_sha256 STRING, revertido_30d BOOLEAN, contrato_valido BOOLEAN, erro STRING, versao_prompt STRING, versao_gates STRING, inicio TIMESTAMP, fim TIMESTAMP, dbus DECIMAL(18,6), custo_usd_lista DECIMAL(18,2), data_carga TIMESTAMP);

CREATE TABLE IF NOT EXISTS <catalogo_dev>.fabrica.linha_base (item_id STRING, etapa STRING, inicio TIMESTAMP, fim TIMESTAMP, horas_espera DOUBLE, fonte STRING, data_carga TIMESTAMP);
