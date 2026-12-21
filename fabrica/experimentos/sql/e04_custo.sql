-- E4 · Como o custo da tarefa Genie Code aparece no billing? Rodar ~12 h depois do E1.
-- Troque <job_id_e1> e a janela. Leitura de system.billing pede grant do admin.

-- 1) O que está marcado com o job: produto, SKU e identidade.
SELECT usage_date, sku_name, billing_origin_product, identity_metadata.run_as,
       usage_metadata.job_id, usage_metadata.job_run_id, product_features, SUM(usage_quantity) AS dbus
FROM system.billing.usage
WHERE usage_date >= current_date() - INTERVAL 3 DAYS
  AND usage_metadata.job_id = '<job_id_e1>'
GROUP BY ALL
ORDER BY usage_date;

-- 2) Se a tarefa Genie Code não aparece com o job_id: o que o SP gastou na janela do run.
SELECT usage_start_time, usage_end_time, sku_name, billing_origin_product, usage_metadata, product_features,
       usage_quantity
FROM system.billing.usage
WHERE usage_date >= current_date() - INTERVAL 3 DAYS
  AND identity_metadata.run_as = '<application_id_sp_agente>'
ORDER BY usage_start_time;

-- 3) Preço de lista, para a coluna custo_usd_lista de execucoes.
SELECT u.sku_name, SUM(u.usage_quantity) AS dbus, SUM(u.usage_quantity * p.pricing.default) AS usd_lista
FROM system.billing.usage u
JOIN system.billing.list_prices p
  ON u.sku_name = p.sku_name AND u.usage_start_time >= p.price_start_time
 AND (p.price_end_time IS NULL OR u.usage_start_time < p.price_end_time)
WHERE u.usage_metadata.job_id = '<job_id_e1>'
GROUP BY u.sku_name;
