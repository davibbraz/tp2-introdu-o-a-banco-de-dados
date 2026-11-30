USE gestao_pesquisa;

-- Somente leitura. Executar todas as instruções no Workbench.
-- Um DATE não contém horário; comparar os componentes e a string enviada pelo servidor.
SELECT VERSION(), @@session.time_zone, @@system_time_zone;

SELECT CAST('2026-04-07' AS DATE) AS data_date,
       CAST(CAST('2026-04-07' AS DATE) AS CHAR) AS texto_iso,
       DATE_FORMAT('2026-04-07', '%d/%m/%Y') AS texto_brasileiro,
       YEAR('2026-04-07') AS ano,
       MONTH('2026-04-07') AS mes,
       DAYOFMONTH('2026-04-07') AS dia;
-- Esperado: 2026-04-07; "2026-04-07"; "07/04/2026"; 2026; 4; 7.

SELECT matricula, data_ingresso,
       CAST(data_ingresso AS CHAR) AS texto_iso,
       DATE_FORMAT(data_ingresso, '%d/%m/%Y') AS texto_brasileiro,
       YEAR(data_ingresso) AS ano, MONTH(data_ingresso) AS mes,
       DAYOFMONTH(data_ingresso) AS dia
FROM Aluno
ORDER BY matricula
LIMIT 10;
