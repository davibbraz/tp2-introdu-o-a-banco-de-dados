# Execução validada — Grupo 20

Registro histórico de 29/11/2026. Para as correções, verificações de 30/11 e a
decisão de não aplicar administração nesta etapa, ver
[finalização técnica](05_finalizacao_tecnica.md).

## Estado e fontes

Os dois PDFs e o RTF da raiz foram lidos integralmente, incluindo o ER renderizado.
O mapeamento e as justificativas de remoção estão na
[inspeção preliminar](01_inspecao_preliminar.md). A execução autenticada posterior
está registrada em `resultados/inspecao_autenticada/auditoria.json`.

O servidor respondeu MySQL 8.4.13, conta ibd@localhost, banco gestao_pesquisa,
isolamento REPEATABLE-READ, autocommit=1, foreign_key_checks=1, fuso SYSTEM/-03,
STRICT_TRANS_TABLES e ONLY_FULL_GROUP_BY ativos. Não havia roles ativas.
O transporte foi TCP 127.0.0.1:3306. Ambiente detalhado do benchmark, índices e
estatísticas estão em `resultados/benchmark/ambiente.json`.

As estruturas reais correspondem aos nove mapeamentos do ER. A comparação
automatizada confirmou colunas, ordem, tipos, nulabilidade, AUTO_INCREMENT, PKs,
onze FKs e os corpos dos dois procedimentos contra os SQL originais. Os índices
adicionais são físicos e não alteram o ER. A imposição global da totalidade,
entretanto, tem a limitação de permissões descrita adiante.

## Esquema relacional auxiliar

As chaves são indicadas por chaves abaixo. Conferir a notação da aula antes de
transpor para o relatório; o material específico da aula não foi fornecido.

```text
Professor({siape}, nome, email, area)
Aluno({matricula}, nome, email, nivel, curso, data_ingresso, siape_professor)
Projeto({id_projeto}, titulo, agencia_fomento, data_inicio, data_fim, siape_professor)
Pesquisa({id_pesquisa}, titulo, area, sub_area, data_inicio, status, id_projeto)
Artigo({id_artigo}, titulo, veiculo, data_publicacao, doi, tipo, matricula_aluno, data_cadastro)
Participa({matricula, id_pesquisa}, papel, data_entrada)
Leitura({matricula, id_artigo}, data_leitura, nota, comentario)
Citacao({id_pesquisa, id_artigo}, secao, relevancia)
PalavraChave({id_artigo, palavra_chave})
```

Aluno/Projeto referenciam Professor; Pesquisa referencia Projeto; Artigo referencia
Aluno; Participa referencia Aluno/Pesquisa; Leitura referencia Aluno/Artigo;
Citacao referencia Pesquisa/Artigo; PalavraChave referencia Artigo.

Orienta, Coordena e Cadastra são absorvidos no lado N, com FK NOT NULL para suas
totalidades; DataCadastro permanece em Artigo. Pertence a é parcial em Pesquisa,
com FK opcional. Os três M:N geram tabelas associativas com seus atributos.
PalavraChave gera tabela para o atributo multivalorado. A totalidade de Pesquisa
em Participa exige pelo menos um vínculo e não decorre apenas da FK.

As políticas RESTRICT, CASCADE e SET NULL são decisões justificadas do projeto
lógico, não prescrições explícitas do ER. Não foram inventadas restrições de
unicidade para DOI/email ou escala obrigatória de notas. Os NOT NULL de atributos
simples também são decisões do DDL existente.

## Testes executados e limpeza

`resultados/integridade/testes.json` contém SQL, parâmetros, erros e verificações.
Foram 40 verificações aprovadas, incluindo comprovações da brecha de acesso:

- CriarPesquisa: sucesso; FK inválida na primeira ou segunda inserção e título
  NULL; contagens confirmaram rollback integral das inserções da chamada.
- RemoverParticipante: sucesso com dois participantes; último participante,
  participante inexistente e pesquisa inexistente recusados sem perda de dados.
- Concorrência com duas conexões: uma remoção concluiu, a outra recebeu erro 1644,
  restando uma participação.
- Onze FKs inválidas recusadas (1452), PK duplicada (1062), FK obrigatória NULL
  (1048), exclusões protegidas por RESTRICT (1451), além de CASCADE e SET NULL.
- INSERT direto de Pesquisa sem participante e DELETE direto da última
  participação foram possíveis para ibd. Ambos os testes foram revertidos.
- DATE lido como data, string e componentes manteve corretamente 2026-04-07.

Todas as fixtures exclusivas foram removidas; as contagens voltaram ao estado
original. Depois foram conferidos e removidos os dois registros temporários
TESTE001, Professor Teste e Aluno Teste, em transação. A evidência é
`resultados/integridade/limpeza_temporarios.json`: as nove tabelas ficaram vazias
antes da carga. Não houve TRUNCATE, recriação ou reset de AUTO_INCREMENT.

Os procedimentos controlam suas transações. START TRANSACTION causa commit de
transação anterior; por isso os testes usaram limpeza explícita, sem supor que
ROLLBACK externo desfaria COMMIT da rotina. Ver
[manual MySQL 8.4](https://dev.mysql.com/doc/refman/8.4/en/implicit-commit.html).
Lacunas de AUTO_INCREMENT após falhas e rollback são normais, não órfãos.

## Permissões: brecha confirmada e proposta

SHOW GRANTS revelou ALL PRIVILEGES em gestao_pesquisa.* para ibd. Os procedimentos
preservam totalidade nos caminhos testados, mas essa conta consegue contorná-los.
Portanto, não afirmar no relatório que o esquema atual impede qualquer violação.

`06_proposta_permissoes.sql` prepara uma role de aplicação com SELECT e EXECUTE,
operações comuns protegidas por FKs, INSERT de participantes e UPDATE apenas de
atributos não identificadores em Pesquisa/Participa. Proíbe por ausência de
concessão INSERT direto de Pesquisa, DELETE de Participa, UPDATE de suas chaves,
DDL e TRUNCATE. DELETE de Pesquisa é seguro para a totalidade, pois remove a
entidade obrigada e seus vínculos. O script comenta a atribuição a uma conta
aprovada sem outros privilégios e sua ativação como role padrão.

A role não deve simplesmente ser adicionada a ibd: ALL PRIVILEGES permaneceria.
ibd também é o DEFINER das duas rotinas; deve permanecer como mantenedora.
As rotinas são SQL SECURITY DEFINER, conforme a auditoria. Ver
[controle de acesso de rotinas](https://dev.mysql.com/doc/refman/8.4/en/stored-objects-security.html).

Nenhuma conta, role, GRANT ou REVOKE foi aplicada. A instalação e os testes
positivos/negativos da futura conta dependem de autorização administrativa.

## Datas

O temporário original tinha 2026-01-01 no servidor. A fixture 2026-04-07 retornou
2026, 4, 7 e texto brasileiro 07/04/2026. O armazenamento testado estava correto.
DATE não sofre conversão por fuso de sessão, conforme
[manual de fusos](https://dev.mysql.com/doc/refman/8.4/en/time-zone-support.html).
A origem da divergência visual ainda não foi determinada. O usuário combinou
conferir posteriormente no Workbench com `05_datas_workbench.sql`, comparando
DATE, CAST AS CHAR, DATE_FORMAT e componentes, sem alteração de dados.

## Geração e validação da carga

Semente 202620, referência fixa 2026-11-29 e escala 1. Carga efetiva: 35,797 s.

| Tabela | Registros |
| --- | ---: |
| Professor | 200 |
| Aluno | 4.000 |
| Projeto | 600 |
| Pesquisa | 2.000 |
| Artigo | 30.000 |
| Participa | 5.896 |
| Leitura | 180.000 |
| Citacao | 38.318 |
| PalavraChave | 90.000 |
| Total | 351.014 |

Há cinco áreas com frequências diferentes, níveis acadêmicos ponderados,
orientadores e projetos coerentes com as áreas, projetos sem fomento e pesquisas
sem projeto, um a cinco participantes por pesquisa, três palavras por artigo,
45 leituras distintas por aluno e oito a trinta citações por pesquisa.

Nomes, títulos e veículos são fictícios; emails usam example.invalid e DOI é NULL
para não atribuir identificadores reais às obras. Nota/comentário podem ser NULL.
A escala 0–10 é política sintética, não nova restrição do ER. A distribuição não
pretende reproduzir estatísticas reais da UFMG.

Participações respeitam início da pesquisa e ingresso; cadastros respeitam
publicação e ingresso; leituras respeitam cadastro e ingresso; pesquisas
vinculadas respeitam início do projeto. As 51 verificações de
`resultados/carga/validacao.json` passaram: estrutura, rotinas, FKs sem órfãos,
totalidade, cronologia, escalas sintéticas e remoção dos temporários.

Mesma semente, escala e versão do Python reproduzem a sequência lógica. IDs
numéricos dependem do AUTO_INCREMENT pré-existente e podem diferir. O hash do
manifesto identifica o fluxo físico desta execução, não promete igualdade após
outros testes. O gerador recusa banco não vazio. Em falha preserva e registra
carga parcial para diagnóstico; não apaga dados automaticamente. A carga inteira
não é atômica, porque CriarPesquisa confirma cada chamada. FKs permaneceram ativas.

## Metodologia do benchmark

São exatamente dez perguntas na distribuição 2/3/3/2 e duas formulações cada.
Cada par foi comparado como multiconjunto completo, incluindo multiplicidades,
no aquecimento e após cada medição. Os dez pares passaram. A fundamentação
semântica complementa a equivalência observada na carga, sem confundi-la com
prova universal por testes. CSVs completos foram salvos, sem LIMIT oculto.

Um aquecimento por formulação precedeu cinco medições, em ordem AB/BA alternada.
São 100 medições, com média aritmética, mediana, desvio padrão amostral, mínimo e
máximo. perf_counter_ns mediu execute até fetchall em conexão TCP persistente,
incluindo transferência e decodificação Python; excluiu comparação, arquivos e
EXPLAIN. Não rotular esses tempos como duração exclusiva do servidor ou da grade
do Workbench. A plataforma do cliente consta do arquivo de ambiente; não inferir
hardware do computador do usuário a partir da execução mediada pelo agente.

Três índices físicos foram instalados e ANALYZE TABLE executado para as nove
relações antes da campanha. Ambas as formulações usaram os mesmos índices e
estatísticas. Não houve limpeza de cache ou mudança de configuração global.

Os vinte EXPLAIN ANALYZE são execuções instrumentadas separadas, fora da média.
Os tempos da árvore incluem filhos e não devem ser somados; com loops, considerar
a multiplicidade dos iteradores. Ver
[EXPLAIN Statement](https://dev.mysql.com/doc/refman/8.4/en/explain.html).
Os tempos instrumentados não precisam coincidir com o tempo do cliente.

Q07 retornou só 24 linhas e ficou abaixo de 1 ms: foi mensurada, mas a dispersão
impede conclusão robusta de superioridade. Não generalizar diferenças pequenas
ou afirmar que JOIN é sempre melhor. Q08–Q10 apresentaram diferenças maiores.
As transformações de IN/EXISTS são descritas no
[manual de semijunções](https://dev.mysql.com/doc/refman/8.4/en/semijoins-antijoins.html).

## Pendências

Conferência visual das datas pelo usuário; instalação administrativa e teste de
uma conta restrita, se autorizada; confirmação pelo grupo da notação da aula,
aceitação de ferramentas auxiliares e canal vigente de entrega; redação do
relatório final e autoavaliação com contribuições reais e gravação do vídeo.
