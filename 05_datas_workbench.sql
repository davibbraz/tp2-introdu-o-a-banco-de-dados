USE gestao_pesquisa;


SELECT VERSION(), @@session.time_zone, @@system_time_zone;

SELECT CAST('2026-04-07' AS DATE) AS data_date,
       CAST(CAST('2026-04-07' AS DATE) AS CHAR) AS texto_iso,
       DATE_FORMAT('2026-04-07', '%d/%m/%Y') AS texto_brasileiro,
       YEAR('2026-04-07') AS ano,
       MONTH('2026-04-07') AS mes,
       DAYOFMONTH('2026-04-07') AS dia;


SELECT matricula, data_ingresso,
       CAST(data_ingresso AS CHAR) AS texto_iso,
       DATE_FORMAT(data_ingresso, '%d/%m/%Y') AS texto_brasileiro,
       YEAR(data_ingresso) AS ano, MONTH(data_ingresso) AS mes,
       DAYOFMONTH(data_ingresso) AS dia
FROM Aluno
ORDER BY matricula
LIMIT 10;
