# Dez consultas: resultados efetivos e planos

Campanha original de 29/11/2026, preservada. Os testes complementares não substituem esses resultados. Ver [correções e estado atual](05_finalizacao_tecnica.md).

A distribuição é 2 de seleção/projeção, 3 de junção de duas relações, 3 de junção de três ou mais e 2 de agregação sobre junção. Cada formulação teve um aquecimento e cinco medições; as médias abaixo incluem execute/fetchall no cliente TCP. Ver [metodologia](02_execucao_validada.md).

| Consulta | Linhas | Média A (ms) | Média B (ms) | Desvio A (ms) | Desvio B (ms) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Q01 | 1791 | 13.765 | 14.838 | 0.602 | 0.636 |
| Q02 | 838 | 6.995 | 7.469 | 0.859 | 0.483 |
| Q03 | 383 | 6.410 | 6.149 | 1.010 | 0.741 |
| Q04 | 2750 | 15.292 | 16.026 | 1.127 | 1.908 |
| Q05 | 416 | 4.452 | 4.270 | 0.779 | 0.146 |
| Q06 | 568 | 54.990 | 54.177 | 2.353 | 1.499 |
| Q07 | 24 | 0.600 | 0.540 | 0.223 | 0.113 |
| Q08 | 4160 | 37.600 | 28.117 | 3.172 | 1.390 |
| Q09 | 200 | 4.835 | 2.557 | 0.275 | 0.095 |
| Q10 | 2000 | 334.575 | 74.781 | 10.281 | 1.662 |

Os vinte resultados completos, cem tempos individuais, equivalências e planos estão em `resultados/benchmark/`. As amostras abaixo contêm até três linhas reais, sem ordenação prometida. Os resultados completos não têm LIMIT. A comparação usa multiconjuntos, não a ordem física das linhas.

## Q01 — selecao_projecao

Listar os artigos publicados em 2024 para revisão da produção bibliográfica desse ano.

Relações: Artigo.

Intervalo de datas que pode usar índice versus aplicação de YEAR à coluna.

Médias de cinco execuções: A = 13.765 ms; B = 14.838 ms.

Formulação A:

```sql
SELECT id_artigo, titulo, data_publicacao FROM Artigo WHERE data_publicacao >= '2024-01-01' AND data_publicacao < '2025-01-01';
```

Formulação B:

```sql
SELECT id_artigo, titulo, data_publicacao FROM Artigo WHERE YEAR(data_publicacao) = 2024;
```

Equivalência: Para datas válidas, pertencer ao intervalo de 2024 equivale a YEAR=2024; a coluna é NOT NULL.

Resultado real (amostra de A):

| id_artigo | titulo | data_publicacao |
| --- | --- | --- |
| 1577 | Análise comparativa de materiais: estudo 1576 | 2024-01-01 |
| 8229 | Estudo longitudinal de segurança da informação: estudo 8228 | 2024-01-01 |
| 16814 | Modelagem de microbiologia: estudo 16813 | 2024-01-01 |

Total: 1791 linhas. [Resultado completo A](../resultados/benchmark/Q01/A_resultado.csv) e [B](../resultados/benchmark/Q01/B_resultado.csv).

Interpretação dos planos: A usa idx_artigo_data e retorna 1.791 linhas por intervalo; B aplica YEAR e varre os 30.000 artigos. A redução de trabalho aparece no plano, mas a diferença do tempo total é moderada porque há o mesmo resultado para transferir.

[EXPLAIN ANALYZE A](../resultados/benchmark/Q01/A_explain_analyze.txt) e [B](../resultados/benchmark/Q01/B_explain_analyze.txt).

## Q02 — selecao_projecao

Listar nome e contato dos mestrandos e doutorandos de Computação para divulgação de seminários.

Relações: Aluno.

IN versus disjunção OR; o otimizador pode produzir o mesmo acesso.

Médias de cinco execuções: A = 6.995 ms; B = 7.469 ms.

Formulação A:

```sql
SELECT matricula, nome, email FROM Aluno WHERE curso = 'Computação' AND nivel IN ('Mestrado', 'Doutorado');
```

Formulação B:

```sql
SELECT matricula, nome, email FROM Aluno WHERE curso = 'Computação' AND (nivel = 'Mestrado' OR nivel = 'Doutorado');
```

Equivalência: IN de dois valores equivale à disjunção das duas igualdades, mantendo curso como condição comum.

Resultado real (amostra de A):

| matricula | nome | email |
| --- | --- | --- |
| A0000005 | Marcos Lima Carvalho | discente5@example.invalid |
| A0000009 | Elisa Martins Martins | discente9@example.invalid |
| A0000015 | Tiago Gomes Oliveira | discente15@example.invalid |

Total: 838 linhas. [Resultado completo A](../resultados/benchmark/Q02/A_resultado.csv) e [B](../resultados/benchmark/Q02/B_resultado.csv).

Interpretação dos planos: Ambas usam idx_aluno_curso_nivel com os mesmos dois intervalos e 838 linhas. IN e OR não trouxeram mudança estrutural de plano; a diferença pequena desta campanha não sustenta superioridade geral.

[EXPLAIN ANALYZE A](../resultados/benchmark/Q02/A_explain_analyze.txt) e [B](../resultados/benchmark/Q02/B_explain_analyze.txt).

## Q03 — juncao_duas

Listar os doutorandos orientados por professores de Computação e seus orientadores.

Relações: Aluno, Professor.

JOIN explícito versus produto com condição de junção no WHERE.

Médias de cinco execuções: A = 6.410 ms; B = 6.149 ms.

Formulação A:

```sql
SELECT a.matricula, a.nome AS aluno, p.nome AS orientador FROM Aluno a JOIN Professor p ON p.siape = a.siape_professor WHERE p.area = 'Computação' AND a.nivel = 'Doutorado';
```

Formulação B:

```sql
SELECT a.matricula, a.nome AS aluno, p.nome AS orientador FROM Professor p, Aluno a WHERE a.siape_professor = p.siape AND a.nivel = 'Doutorado' AND p.area = 'Computação';
```

Equivalência: INNER JOIN equivale ao produto filtrado pela mesma igualdade de chaves e mesmos predicados.

Resultado real (amostra de A):

| matricula | aluno | orientador |
| --- | --- | --- |
| A0000455 | Gabriela Dias Nascimento | Bruno Vieira Silva |
| A0000607 | Yuri Dias Ferreira | Bruno Vieira Silva |
| A0001415 | Natália Nascimento Ribeiro | Bruno Vieira Silva |

Total: 383 linhas. [Resultado completo A](../resultados/benchmark/Q03/A_resultado.csv) e [B](../resultados/benchmark/Q03/B_resultado.csv).

Interpretação dos planos: Ambas varrem 200 professores, filtram 76 e procuram alunos por siape_professor, produzindo 383 linhas. Trocar JOIN por vírgula e inverter FROM não impediu o otimizador de escolher o mesmo plano; a dispersão é maior que a diferença de médias.

[EXPLAIN ANALYZE A](../resultados/benchmark/Q03/A_explain_analyze.txt) e [B](../resultados/benchmark/Q03/B_explain_analyze.txt).

## Q04 — juncao_duas

Localizar artigos catalogados com a palavra-chave aprendizado de máquina.

Relações: Artigo, PalavraChave.

Junção filtrada por palavra-chave versus EXISTS. A PK impede duas palavras iguais no mesmo artigo.

Médias de cinco execuções: A = 15.292 ms; B = 16.026 ms.

Formulação A:

```sql
SELECT a.id_artigo, a.titulo FROM Artigo a JOIN PalavraChave pc ON pc.id_artigo = a.id_artigo WHERE pc.palavra_chave = 'aprendizado de máquina';
```

Formulação B:

```sql
SELECT a.id_artigo, a.titulo FROM Artigo a WHERE EXISTS (SELECT 1 FROM PalavraChave pc WHERE pc.id_artigo = a.id_artigo AND pc.palavra_chave = 'aprendizado de máquina');
```

Equivalência: A PK (id_artigo,palavra_chave) garante no máximo uma correspondência com a palavra fixa; assim JOIN não multiplica linhas e equivale a EXISTS.

Resultado real (amostra de A):

| id_artigo | titulo |
| --- | --- |
| 43 | Métodos computacionais de aprendizado de máquina: estudo 42 |
| 47 | Análise comparativa de aprendizado de máquina: estudo 46 |
| 55 | Métodos computacionais de aprendizado de máquina: estudo 54 |

Total: 2750 linhas. [Resultado completo A](../resultados/benchmark/Q04/A_resultado.csv) e [B](../resultados/benchmark/Q04/B_resultado.csv).

Interpretação dos planos: Os planos são iguais: busca coberta em idx_palavra_termo e 2.750 buscas na PK de Artigo. O EXISTS foi transformado em acesso equivalente à junção. Não há ganho estrutural observado.

[EXPLAIN ANALYZE A](../resultados/benchmark/Q04/A_explain_analyze.txt) e [B](../resultados/benchmark/Q04/B_explain_analyze.txt).

## Q05 — juncao_duas

Listar pesquisas em andamento vinculadas a projetos financiados pelo CNPq.

Relações: Pesquisa, Projeto.

Junção por FK versus pertinência IN a subconsulta de projetos.

Médias de cinco execuções: A = 4.452 ms; B = 4.270 ms.

Formulação A:

```sql
SELECT p.id_pesquisa, p.titulo, p.id_projeto FROM Pesquisa p JOIN Projeto j ON j.id_projeto = p.id_projeto WHERE p.status = 'Em andamento' AND j.agencia_fomento = 'CNPq';
```

Formulação B:

```sql
SELECT p.id_pesquisa, p.titulo, p.id_projeto FROM Pesquisa p WHERE p.status = 'Em andamento' AND p.id_projeto IN (SELECT j.id_projeto FROM Projeto j WHERE j.agencia_fomento = 'CNPq');
```

Equivalência: Projeto.id_projeto é único: JOIN e IN selecionam a mesma pesquisa. id_projeto NULL não satisfaz nenhum dos dois.

Resultado real (amostra de A):

| id_pesquisa | titulo | id_projeto |
| --- | --- | --- |
| 214 | Análise comparativa em bancos de dados — pesquisa 210 | 2 |
| 290 | Estudo longitudinal em materiais — pesquisa 286 | 4 |
| 1292 | Estudo longitudinal em robótica — pesquisa 1288 | 4 |

Total: 416 linhas. [Resultado completo A](../resultados/benchmark/Q05/A_resultado.csv) e [B](../resultados/benchmark/Q05/B_resultado.csv).

Interpretação dos planos: Ambas varrem 600 projetos, selecionam 244 financiados pelo CNPq e usam a FK id_projeto para encontrar pesquisas, retornando 416 em andamento. IN foi otimizado para o mesmo encadeamento; os tempos próximos são coerentes com isso.

[EXPLAIN ANALYZE A](../resultados/benchmark/Q05/A_explain_analyze.txt) e [B](../resultados/benchmark/Q05/B_explain_analyze.txt).

## Q06 — juncao_tres_mais

Listar leituras de artigos publicados em 2024 avaliadas com nota pelo menos 9 por alunos de Computação.

Relações: Leitura, Aluno, Artigo.

Junção de três tabelas versus junção de alunos/leituras com subconsulta correlacionada para o título e IN para o ano.

Médias de cinco execuções: A = 54.990 ms; B = 54.177 ms.

Formulação A:

```sql
SELECT l.matricula, l.id_artigo, a.nome AS aluno, r.titulo, l.nota FROM Leitura l JOIN Aluno a ON a.matricula = l.matricula JOIN Artigo r ON r.id_artigo = l.id_artigo WHERE a.curso = 'Computação' AND l.nota >= 9 AND r.data_publicacao >= '2024-01-01' AND r.data_publicacao < '2025-01-01';
```

Formulação B:

```sql
SELECT l.matricula, l.id_artigo, a.nome AS aluno, (SELECT r.titulo FROM Artigo r WHERE r.id_artigo = l.id_artigo) AS titulo, l.nota FROM Aluno a JOIN Leitura l ON l.matricula = a.matricula WHERE a.curso = 'Computação' AND l.nota >= 9 AND l.id_artigo IN (SELECT r.id_artigo FROM Artigo r WHERE r.data_publicacao >= '2024-01-01' AND r.data_publicacao < '2025-01-01');
```

Equivalência: A PK de Artigo torna escalar a busca do título; IN garante a existência e o ano. As mesmas chaves e filtros preservam cada leitura uma vez.

Resultado real (amostra de A):

| matricula | id_artigo | aluno | titulo | nota |
| --- | --- | --- | --- | --- |
| A0002584 | 1577 | Camila Silva Martins | Análise comparativa de materiais: estudo 1576 | 9.99 |
| A0003518 | 6544 | Sofia Ribeiro Barbosa | Modelagem de bancos de dados: estudo 6543 | 9.98 |
| A0002660 | 22723 | Paula Barbosa Almeida | Estudo longitudinal de bancos de dados: estudo 22722 | 9.30 |

Total: 568 linhas. [Resultado completo A](../resultados/benchmark/Q06/A_resultado.csv) e [B](../resultados/benchmark/Q06/B_resultado.csv).

Interpretação dos planos: A lê títulos durante o intervalo de 1.791 artigos. B faz esse intervalo coberto pelo índice e só busca o título por PK para as 568 linhas finais, mas acrescenta uma subconsulta escalar. Ambas fazem 1.791 buscas de leituras e 1.485 de alunos; o custo dominante é semelhante e a diferença de médias é pequena.

[EXPLAIN ANALYZE A](../resultados/benchmark/Q06/A_explain_analyze.txt) e [B](../resultados/benchmark/Q06/B_explain_analyze.txt).

## Q07 — juncao_tres_mais

Listar as pesquisas que contam com pelo menos um orientando do professor S000001.

Relações: Pesquisa, Participa, Aluno.

JOIN com DISTINCT versus EXISTS; várias participações da mesma pesquisa não devem duplicar o resultado.

Médias de cinco execuções: A = 0.600 ms; B = 0.540 ms.

Formulação A:

```sql
SELECT DISTINCT p.id_pesquisa, p.titulo FROM Pesquisa p JOIN Participa pa ON pa.id_pesquisa = p.id_pesquisa JOIN Aluno a ON a.matricula = pa.matricula WHERE a.siape_professor = 'S000001';
```

Formulação B:

```sql
SELECT p.id_pesquisa, p.titulo FROM Pesquisa p WHERE EXISTS (SELECT 1 FROM Participa pa JOIN Aluno a ON a.matricula = pa.matricula WHERE pa.id_pesquisa = p.id_pesquisa AND a.siape_professor = 'S000001');
```

Equivalência: DISTINCT faz a pergunta existencial, removendo multiplicação por alunos; EXISTS retorna a pesquisa uma vez mesmo com vários orientandos participantes.

Resultado real (amostra de A):

| id_pesquisa | titulo |
| --- | --- |
| 163 | Métodos computacionais em aprendizado de máquina — pesquisa 159 |
| 1125 | Estudo longitudinal em aprendizado de máquina — pesquisa 1121 |
| 1369 | Estudo longitudinal em aprendizado de máquina — pesquisa 1365 |

Total: 24 linhas. [Resultado completo A](../resultados/benchmark/Q07/A_resultado.csv) e [B](../resultados/benchmark/Q07/B_resultado.csv).

Interpretação dos planos: Conclusão: inconclusiva quanto à superioridade de uma formulação. A elimina duplicatas em tabela temporária após a junção; B materializa identificadores antes de buscar Pesquisa. Nesta carga as 24 combinações já são distintas. Os tempos abaixo de 1 ms e a dispersão elevada impedem uma conclusão robusta de desempenho; não usar a razão das médias como ganho comprovado.

[EXPLAIN ANALYZE A](../resultados/benchmark/Q07/A_explain_analyze.txt) e [B](../resultados/benchmark/Q07/B_explain_analyze.txt).

## Q08 — juncao_tres_mais

Listar artigos citados com relevância pelo menos 8 por alguma pesquisa de Computação.

Relações: Artigo, Citacao, Pesquisa.

Junção e eliminação de duplicatas versus teste existencial sobre citações e pesquisas.

Médias de cinco execuções: A = 37.600 ms; B = 28.117 ms.

Formulação A:

```sql
SELECT DISTINCT a.id_artigo, a.titulo FROM Artigo a JOIN Citacao ci ON ci.id_artigo = a.id_artigo JOIN Pesquisa p ON p.id_pesquisa = ci.id_pesquisa WHERE p.area = 'Computação' AND ci.relevancia >= 8;
```

Formulação B:

```sql
SELECT a.id_artigo, a.titulo FROM Artigo a WHERE EXISTS (SELECT 1 FROM Citacao ci JOIN Pesquisa p ON p.id_pesquisa = ci.id_pesquisa WHERE ci.id_artigo = a.id_artigo AND ci.relevancia >= 8 AND p.area = 'Computação');
```

Equivalência: DISTINCT remove multiplicação por citações; EXISTS expressa a mesma existência. A projeção inclui a PK de Artigo, sem colapsar artigos diferentes com título igual.

Resultado real (amostra de A):

| id_artigo | titulo |
| --- | --- |
| 3406 | Estudo longitudinal de sistemas distribuídos: estudo 3405 |
| 4215 | Análise comparativa de bancos de dados: estudo 4214 |
| 12318 | Estudo longitudinal de segurança da informação: estudo 12317 |

Total: 4160 linhas. [Resultado completo A](../resultados/benchmark/Q08/A_resultado.csv) e [B](../resultados/benchmark/Q08/B_resultado.csv).

Interpretação dos planos: A busca Artigo para 5.232 citações qualificadas e depois deduplica títulos/IDs para 4.160 linhas. B materializa e deduplica IDs primeiro e faz somente 4.160 buscas em Artigo. O menor número de buscas e a deduplicação de identificadores antes dos títulos fundamentam o menor tempo observado de B.

[EXPLAIN ANALYZE A](../resultados/benchmark/Q08/A_explain_analyze.txt) e [B](../resultados/benchmark/Q08/B_explain_analyze.txt).

## Q09 — agregacao_juncao

Contar orientandos por professor, incluindo professores sem orientandos.

Relações: Professor, Aluno.

LEFT JOIN com COUNT da PK não nula do aluno versus contagem correlacionada por professor.

Médias de cinco execuções: A = 4.835 ms; B = 2.557 ms.

Formulação A:

```sql
SELECT p.siape, p.nome, COUNT(a.matricula) AS total_orientandos FROM Professor p LEFT JOIN Aluno a ON a.siape_professor = p.siape GROUP BY p.siape, p.nome;
```

Formulação B:

```sql
SELECT p.siape, p.nome, (SELECT COUNT(*) FROM Aluno a WHERE a.siape_professor = p.siape) AS total_orientandos FROM Professor p;
```

Equivalência: COUNT(a.matricula) no LEFT JOIN resulta em zero sem orientandos, assim como COUNT(*) na subconsulta. A PK do professor impede mistura de grupos.

Resultado real (amostra de A):

| siape | nome | total_orientandos |
| --- | --- | --- |
| S000001 | Bruno Vieira Silva | 15 |
| S000002 | Larissa Ferreira Vieira | 24 |
| S000003 | Natália Almeida Pereira | 29 |

Total: 200 linhas. [Resultado completo A](../resultados/benchmark/Q09/A_resultado.csv) e [B](../resultados/benchmark/Q09/B_resultado.csv).

Interpretação dos planos: A agrega 4.000 linhas da junção em tabela temporária; B faz 200 contagens correlacionadas com o índice coberto siape_professor, sem a agregação global temporária. B foi mais rápida nesta carga; subconsulta correlacionada não é necessariamente pior quando a busca é bem indexada.

[EXPLAIN ANALYZE A](../resultados/benchmark/Q09/A_explain_analyze.txt) e [B](../resultados/benchmark/Q09/B_explain_analyze.txt).

## Q10 — agregacao_juncao

Contar leituras com nota pelo menos 8 feitas pelos participantes de cada pesquisa e calcular sua nota média com duas casas decimais. Uma leitura conta uma vez por pesquisa de que o aluno participa.

Relações: Pesquisa, Participa, Leitura.

Agregar após juntar todas as leituras versus pré-agregar por aluno e combinar soma e contagem para preservar a média ponderada.

Médias de cinco execuções: A = 334.575 ms; B = 74.781 ms.

Formulação A:

```sql
SELECT p.id_pesquisa, p.titulo, COUNT(*) AS total_leituras, CAST(AVG(l.nota) AS DECIMAL(10,2)) AS media_notas FROM Pesquisa p JOIN Participa pa ON pa.id_pesquisa = p.id_pesquisa JOIN Leitura l ON l.matricula = pa.matricula WHERE l.nota >= 8 GROUP BY p.id_pesquisa, p.titulo;
```

Formulação B:

```sql
SELECT p.id_pesquisa, p.titulo, CAST(SUM(x.total) AS UNSIGNED) AS total_leituras, CAST(SUM(x.soma) / SUM(x.total) AS DECIMAL(10,2)) AS media_notas FROM Pesquisa p JOIN Participa pa ON pa.id_pesquisa = p.id_pesquisa JOIN (SELECT matricula, COUNT(*) AS total, SUM(nota) AS soma FROM Leitura WHERE nota >= 8 GROUP BY matricula) x ON x.matricula = pa.matricula GROUP BY p.id_pesquisa, p.titulo;
```

Equivalência: A soma das contagens parciais preserva COUNT; soma das notas dividida pela soma das contagens preserva AVG ponderada. O filtro nota>=8 exclui NULL em ambos. Grupos sem leitura qualificada são omitidos em ambas as junções internas; a especificação arredonda a média para duas casas.

Resultado real (amostra de A):

| id_pesquisa | titulo | total_leituras | media_notas |
| --- | --- | --- | --- |
| 406 | Métodos computacionais em segurança da informação — pesquisa 402 | 84 | 9.00 |
| 487 | Estudo longitudinal em bancos de dados — pesquisa 483 | 28 | 9.14 |
| 830 | Avaliação experimental em segurança da informação — pesquisa 826 | 53 | 9.15 |

Total: 2000 linhas. [Resultado completo A](../resultados/benchmark/Q10/A_resultado.csv) e [B](../resultados/benchmark/Q10/B_resultado.csv).

Interpretação dos planos: A procura 45 leituras por participação, em 5.896 loops (cerca de 265.320 leituras visitadas), e agrega 86.218 combinações qualificadas. B varre 180.000 leituras uma vez, filtra 58.782, materializa 4.000 agregados de alunos e junta 5.896 agregados antes do agrupamento final. A redução do trabalho repetido e da cardinalidade intermediária fundamenta a vantagem de B. Os tempos do EXPLAIN são de execuções separadas, não as cinco medições do cliente.

[EXPLAIN ANALYZE A](../resultados/benchmark/Q10/A_explain_analyze.txt) e [B](../resultados/benchmark/Q10/B_explain_analyze.txt).
