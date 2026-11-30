# TP2 — Grupo 20: inspeção preliminar

## Estado da execução

Leitura integral dos dois PDFs (incluindo as quatro páginas renderizadas) e do
RTF concluída. Scripts SQL lidos integralmente. A conexão TCP com o servidor
respondeu `ERROR 1045 (28000)` para `ibd`, sem senha. Isso comprova resposta do
servidor, mas não comprova versão, conteúdo, permissões ou definição das rotinas.
Nenhuma instrução de escrita foi executada no banco. A população e os benchmarks
aguardam a inspeção autenticada e os testes de integridade.

## Fontes principais

- `ibd26-2-tp2.docx.pdf`, páginas 1–2: requisitos, distribuição das consultas,
  comparação de alternativas, cinco execuções e média, relatório e vídeo.
- `entregaDoEsquemaERdoTP2Grupo20.pdf`, páginas 1–2: descrição da aplicação e ER
  entregue, com atenção às linhas duplas de participação total no diagrama.
- `ErrosComunsTP2.rtf`: requisitos textuais, totalidade, justificativa dos
  mapeamentos e políticas de remoção, notação da disciplina, resultados reais,
  explicação dos tempos e autoavaliação com benefícios e dificuldades.

## Correspondência estática entre ER e scripts

O ER contém cinco entidades e sete relacionamentos. Os scripts contêm as cinco
tabelas de entidade, três de relacionamentos M:N e uma de atributo multivalorado.
A correspondência abaixo é com os arquivos, ainda não com o banco real.

| Elemento do ER | Mapeamento em `01_schema.sql` | Integridade e remoção |
| --- | --- | --- |
| Professor | Professor, PK siape | Atributos nome, email e area presentes |
| Aluno | Aluno, PK matricula | nome, email, nivel, curso, data_ingresso presentes |
| Projeto | Projeto, PK id_projeto | titulo, agencia_fomento, data_inicio, data_fim presentes |
| Pesquisa | Pesquisa, PK id_pesquisa | titulo, area, sub_area, data_inicio, status presentes |
| Artigo | Artigo, PK id_artigo | titulo, veiculo, data_publicacao, doi, tipo presentes |
| Orienta, Professor 1:N Aluno; total em Aluno | Aluno.siape_professor NOT NULL | RESTRICT impede apagar orientador referenciado |
| Coordena, Professor 1:N Projeto; total em Projeto | Projeto.siape_professor NOT NULL | RESTRICT impede apagar coordenador referenciado |
| Pertence a, Projeto 1:N Pesquisa; parcial em Pesquisa | Pesquisa.id_projeto aceita NULL | SET NULL preserva pesquisa quando projeto é removido |
| Cadastra, Aluno 1:N Artigo; total em Artigo | Artigo.matricula_aluno NOT NULL e data_cadastro | RESTRICT preserva vínculo obrigatório e autoria do cadastro |
| Participa de, Aluno M:N Pesquisa; total em Pesquisa | Participa, PK (matricula, id_pesquisa), papel, data_entrada | RESTRICT para Aluno; CASCADE para Pesquisa |
| Lê, Aluno M:N Artigo | Leitura, PK (matricula, id_artigo), data_leitura, nota, comentario | CASCADE em ambas as FKs: leitura depende dos dois extremos |
| Cita, Pesquisa M:N Artigo | Citacao, PK (id_pesquisa, id_artigo), secao, relevancia | CASCADE para Pesquisa; RESTRICT para Artigo preserva referências |
| PalavraChave multivalorada de Artigo | PalavraChave, PK (id_artigo, palavra_chave) | CASCADE remove palavras dependentes de artigo removido |

Há onze FKs nos scripts. Componentes de PK são implicitamente NOT NULL no MySQL.
Os identificadores AUTO_INCREMENT preservam as chaves do modelo. O relacionamento
Cadastra é absorvido por Artigo, incluindo seu atributo DataCadastro.

As políticas de remoção são decisões do projeto lógico: não estão especificadas
explicitamente pelo ER e devem ser justificadas no relatório. Não foi acrescentada
unicidade de email ou DOI, nem escala obrigatória de nota/relevância: essas regras
não foram fornecidas pelos documentos. Os NOT NULL adicionais nos atributos
simples também são decisões de implementação, não inferências de linhas duplas
dos relacionamentos. Não houve alteração do esquema conceitual.

## Totalidade e procedimentos: pontos a verificar

Uma FK não garante que cada Pesquisa possua pelo menos um Participa. CriarPesquisa
faz as duas inserções na mesma transação e possui handler com ROLLBACK/RESIGNAL.
RemoverParticipante bloqueia a Pesquisa com FOR UPDATE, remove a participação,
verifica a contagem e desfaz a remoção se ela deixaria a pesquisa sem participantes.
Isso precisa ser exercitado no servidor, inclusive com duas sessões concorrentes.

O usuário da aplicação precisa ser impedido de inserir Pesquisa diretamente e
de apagar ou mover Participa diretamente. UPDATE de Pesquisa.id_pesquisa também
precisa ser restringido. Os caminhos autorizados devem usar procedimentos com
SQL SECURITY DEFINER e definidor com os privilégios necessários. Uma concessão
global, no banco ou por role pode tornar ineficaz a ausência de concessão na
tabela: é necessário inspecionar SHOW GRANTS e roles. Não executar GRANT/REVOKE,
criar contas ou trocar definidores antes de preparar uma proposta concreta e obter
autorização para essa alteração administrativa.

Os procedimentos atuais controlam a transação inteira. Não envolver CALL em uma
transação externa esperando que um ROLLBACK do chamador desfaça o COMMIT da rotina:
START TRANSACTION causa commit implícito de transação preexistente. Ver
[manual MySQL 8.4](https://dev.mysql.com/doc/refman/8.4/en/implicit-commit.html).
Os testes devem usar registros exclusivos e limpeza explícita, conferindo os
dados após cada falha. Não usar TRUNCATE, desativar FKs nem resetar AUTO_INCREMENT.

## Plano dos testes efetivos, antes da população

1. Salvar SHOW CREATE TABLE/PROCEDURE, índices, FKs, grants, isolamento, modos SQL,
   contagens e identificação dos registros temporários existentes.
2. Criar Professor e dois Alunos com identificadores exclusivos de teste.
3. Chamar CriarPesquisa com sucesso e verificar exatamente uma pesquisa e vínculo.
4. Chamar com aluno inexistente: a segunda inserção deve falhar e a primeira deve
   desaparecer por rollback. Repetir com projeto inexistente e atributo NOT NULL.
5. Tentar remover o único participante: erro e vínculo preservado.
6. Adicionar segundo participante, remover um com sucesso e conferir o remanescente.
7. Tentar remover participante inexistente e de pesquisa inexistente; conferir
   ausência de alterações. Testar serialização de remoções concorrentes.
8. Em transações descartáveis, testar FK, PK duplicada, NOT NULL e cada política
   de remoção. Registrar SQL, erro esperado, erro real e verificações posteriores.
9. Provar se escrita direta permite violar totalidade usando transação com
   ROLLBACK. Conferir permissões necessárias sem alterar contas.
10. Remover exclusivamente os registros dos testes. Identificar os temporários
    anteriores antes de removê-los; preservar quaisquer dados não identificados.

## Datas do Workbench

Não há evidência suficiente para atribuir a divergência ao Workbench. Comparar o
mesmo registro pela interface, pelo cliente mysql e por CAST/DATE_FORMAT, incluindo
YEAR, MONTH e DAYOFMONTH. Todas as colunas temporais dos scripts são DATE.
O fuso de sessão não altera valores DATE; não usar uma mudança de fuso como
correção sem diagnóstico. Ver [manual MySQL 8.4 sobre fusos](https://dev.mysql.com/doc/refman/8.4/en/time-zone-support.html).
Datas literais de testes e do futuro gerador devem usar ISO YYYY-MM-DD. Uma
exibição diferente não demonstra armazenamento diferente. A conferência visual
da interface ainda está pendente.

## Requisitos para as próximas etapas

Após passar pelos testes, desenvolver gerador Python com semente fixa, datas e
vínculos coerentes, sem FK desativada, pesquisas sempre com participante e carga
identificável. Dimensionar por medições reais, não apenas por contagem de linhas.

Preparar exatamente dez perguntas: duas seleção/projeção, três junções de duas
relações, três junções de três ou mais, duas agregações sobre junção de pelo menos
duas. Comparar pelo menos duas formulações por pergunta preservando duplicatas,
NULL e semântica; salvar resultados completos e verificar equivalência.

Separar aquecimento de pelo menos cinco medições por formulação, alternar a ordem,
registrar tempos individuais e média, metodologia, volume, índices e ambiente.
Salvar EXPLAIN ANALYZE e relacionar tempos com linhas, loops e acessos observados.
Nenhum tempo ou resultado foi produzido até o momento.

O enunciado exige MySQL Workbench para definição/criação e MySQL para execução;
a automação Python foi solicitada pelo usuário e será auxiliar. O texto pede
consultar o professor para outras ferramentas; isso deve ser tratado pelo grupo
na aceitação acadêmica do processo, mantendo os scripts utilizáveis no Workbench.

O relatório tem limite de 12 páginas, incluindo resultados. Deve conter requisitos
textuais, ER, esquema relacional na notação da aula, justificativas, dez consultas,
alternativas, resultados e interpretação das medições. A notação exata da aula
não foi fornecida: conferir com o material da disciplina. A autoavaliação deve
trazer tarefas, benefícios e dificuldades reais de cada integrante, sem inventar
contribuições. O vídeo tem limite de 20 minutos. Prazo indicado: 02/12, 23h59.
