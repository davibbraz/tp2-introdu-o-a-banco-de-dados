# Correções técnicas e estado verificável — 30/11/2026

## Estado desta etapa

A conexão com o MySQL local foi restabelecida usando o perfil já existente
`ibd@127.0.0.1:3306`. O perfil `tp2` usado anteriormente não existia. A senha do
perfil é lida somente em memória; não foi criada cópia em arquivo, variável de
ambiente ou argumento de processo. Também existe autenticação administrativa
local de root por socket; ela foi usada apenas para leitura de metadados.

**O usuário decidiu: “Apenas preparar os arquivos, sem alterações administrativas”.**
Por isso a conta operacional e o banco de testes **não foram criados**, nenhum
GRANT foi aplicado e os testes MySQL com escrita descritos adiante **não foram
executados**. A brecha de totalidade da conta ibd permanece até a instalação.
Não apresentar os scripts preparados como uma correção já aplicada no servidor.

Evidência dessa situação: [administração não aplicada](../resultados/finalizacao/administracao_nao_aplicada.json).

## Verificações efetivamente executadas

| Verificação | Resultado | Evidência |
| --- | --- | --- |
| Servidor e autenticação | MySQL 8.4.13, ibd@localhost | [Inspeção atual](../resultados/finalizacao/20261130T171306603353Z/inspecao_atual/auditoria.json) |
| Esquema e integridade | 51 verificações aprovadas: colunas, PKs, onze FKs, corpos das duas rotinas, cronologia, escalas e ausência de órfãos | [Validação atual](../resultados/finalizacao/20261130T171306603353Z/validacao_principal_atual.json) |
| Conjunto de objetos | Exatamente nove tabelas e dois procedimentos | Mesma inspeção atual e executor `finalizar_tecnico.py --verificar` |
| Leitura integral da carga | Hash SHA-256 de cada tabela, com linhas ordenadas pela PK | [Fotografia atual](../resultados/finalizacao/20261130T171306603353Z/principal_atual.json) |
| Resultados atuais versus campanha original | Vinte SELECTs atuais iguais aos CSVs originais, como multiconjuntos; dez pares A/B equivalentes | [Conferência das evidências](../resultados/finalizacao/evidencias_20261130T171306484795Z.json) |
| Estatísticas originais | 100 medições; cinco por formulação; médias, medianas, desvios, mínimos e máximos corretos | Mesma conferência das evidências |
| Preservação dos arquivos | 68 arquivos originais com SHA-256 inalterado, incluindo SQLs 01–04 e todos os arquivos do benchmark | [Manifesto de preservação](../resultados/finalizacao/originais_sha256.json) |
| Regressões do executor | Seis testes locais aprovados, sem acesso ao banco | [Saída dos testes](../resultados/finalizacao/testes_executor.txt) |

As verificações atuais no banco usaram `START TRANSACTION READ ONLY`, SELECT,
SHOW e ROLLBACK. Nenhum teste de escrita foi realizado na base principal.
Os hashes atuais das linhas são uma referência para futuras comparações; não
existia um hash integral anterior para comparar retroativamente. A igualdade com
os CSVs originais, as contagens e o código somente de leitura são evidências
complementares, não uma alegação de comparação com um hash histórico inexistente.

| Tabela | Contagem atual |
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
| **Total** | **351.014** |

Continuam disponíveis os [40 testes históricos de integridade](../resultados/integridade/testes.json).
Eles incluem rollback e concorrência executados em 29/11/2026, e demonstrações
da brecha de escrita direta da conta ibd. Não foram reclassificados como testes
atuais da futura conta restrita.

## Conta operacional: instalação preparada, não executada

Plano concreto: [07_instalacao_operacional.sql](../07_instalacao_operacional.sql),
executado pelo [orquestrador](../scripts/finalizar_tecnico.py), somente após nova
autorização explícita do usuário. O arquivo SQL não deve ser executado sozinho:
o orquestrador cria os objetos da base de testes antes dos GRANTs de suas rotinas.

O plano cria `tp2_operacional@localhost` e `gestao_pesquisa_testes_tp2`, sem alterar
ibd, suas permissões ou as rotinas do banco principal. A base isolada recebe as
nove tabelas e os dois procedimentos originais, sem os índices auxiliares de
benchmark, que não são necessários aos testes de correção. As rotinas da base
isolada terão o administrador instalador como DEFINER; as principais mantêm ibd.
O instalador recusa conta ou banco de testes preexistentes e não apaga nada para
repetir uma instalação parcial. Não usa DROP, TRUNCATE ou desativação de FKs na
instalação; o teste negativo de TRUNCATE deve receber erro de permissão.

Permissões planejadas, iguais nos dois bancos:

- SELECT e EXECUTE nos dois procedimentos;
- INSERT/UPDATE/DELETE nas sete tabelas cujas operações são protegidas pelas PKs,
  FKs e NOT NULL existentes;
- DELETE em Pesquisa e UPDATE apenas de seus atributos não identificadores;
- INSERT em Participa e UPDATE somente de `papel` e `data_entrada`;
- nenhum INSERT direto em Pesquisa, DELETE de Participa, UPDATE de suas chaves,
  DDL, GRANT OPTION ou privilégio administrativo.

A proposta original `06_proposta_permissoes.sql` permanece como documento
histórico não aplicado. O plano novo usa concessões diretas à conta nova, sem
necessidade de role e sem somar permissões à conta ibd.

A proteção pretendida vale para o uso da conta operacional com as restrições
ativas. A conta administrativa continuará capaz de modificar o banco: sua
preservação é uma exigência desta tarefa. Não se deve usar ibd como conta da
aplicação nem alegar proteção contra intervenções de um administrador.

O instalador recebe a senha aleatória de CREATE USER somente em memória, não
registra a resposta e a utiliza nas conexões de teste. Após o processo, a senha
não é entregue pelo chat nem salva em arquivo. Para uso posterior será necessário
que o usuário defina uma senha conhecida com o prompt local sem eco, também após
autorizar essa operação administrativa. O extra `rsa` do PyMySQL foi adicionado
para suportar a autenticação caching_sha2 de uma conta nova sem enfraquecer o
mecanismo de autenticação do servidor.

Comandos preparados, **não executados nesta etapa**:

```sh
# Primeiro revisar o SQL e obter autorização administrativa.
.venv/bin/python -B scripts/finalizar_tecnico.py --aplicar-administracao
# Depois, quando autorizado, escolher a senha em terminal local, sem eco.
.venv/bin/python -B scripts/finalizar_tecnico.py --definir-senha
```

## Testes MySQL preparados e pendentes

O orquestrador executará a suíte histórica na base isolada, seguida de fixtures
complementares. A suíte de escrita agora recusa explicitamente a base principal.
A execução guardará evidências em uma pasta nova com timestamp, sem substituir
os registros históricos.

| Caso | Verificação preparada |
| --- | --- |
| Professor sem orientandos | Q09-A/B retornam o professor com contagem zero |
| Dois orientandos do mesmo professor na mesma pesquisa | Q07-A/B retornam a pesquisa uma vez |
| Pesquisa sem leituras qualificadas | Q10-A/B omitem o grupo, preservando a especificação |
| Agregação com quantidades diferentes | Q10 deve retornar três leituras e média 8,67 para notas 8, 8 e 10; detecta média incorreta de médias |
| Projeto com fim preenchido | Data final posterior à inicial é armazenada e verificada |
| Artigo com DOI | Dois identificadores explicitamente sintéticos preenchidos; não são DOIs reais verificados |
| Quantidades variadas | Alunos com zero, uma e duas leituras; artigos com zero, uma, duas e três palavras-chave |
| Dez pares de consultas | Comparação por multiconjunto também nas fixtures isoladas |
| Permissões efetivas | SHOW GRANTS e CURRENT_ROLE; confirmar conta nova e ausência de roles herdadas |
| Contornos | INSERT direto de Pesquisa, DELETE de Participa, UPDATE das duas chaves e identificador de Pesquisa devem ser negados |
| DDL | TRUNCATE, ALTER, DROP e CREATE TABLE devem ser negados |
| Operações válidas | CALL de criação/remoção, inclusão de participante e atualização de papel/data |
| Rollback | FK inválida na criação não deixa pesquisa parcial; tentativa de remover o último preserva o vínculo |
| Concorrência | Duas sessões operacionais removem participantes distintos: um sucesso, um erro 1644, um vínculo remanescente |

As verificações negativas na produção usam predicados `WHERE 1=0`, sem inserir
fixtures ou remover linhas. O instalador compara antes/depois os hashes integrais,
contagens e SHOW GRANTS de ibd. O banco isolado ficará disponível para revisão;
não há limpeza automática por DROP DATABASE.

Essas são expectativas de teste, **não resultados obtidos**. O executor deixa
um arquivo de falha e preserva o estado parcial caso uma etapa não passe.

## Contrato transacional dos procedimentos

`CriarPesquisa` e `RemoverParticipante` são donos de suas transações: executam
START TRANSACTION e COMMIT internamente. Um erro SQL aciona ROLLBACK e RESIGNAL.
A atomicidade garantida refere-se à operação da própria rotina.

Não chamar uma dessas rotinas no meio de uma transação do chamador esperando
que um ROLLBACK externo desfaça a chamada: no MySQL, iniciar a transação da rotina
pode confirmar uma transação anterior, e o COMMIT da rotina encerra a sua unidade
de trabalho. Usar uma conexão sem transação pendente, normalmente autocommit=1.
Não existe transação aninhada nessa interface. Uma falha pode consumir um valor
AUTO_INCREMENT; lacunas de identificadores não demonstram inconsistência.

`CriarPesquisa` só confirma depois de inserir a primeira participação.
`RemoverParticipante` bloqueia a linha de Pesquisa com FOR UPDATE antes de
remover e contar os vínculos; isso serializa as remoções feitas pela rotina para
a mesma pesquisa. A política depende de impedir caminhos alternativos de escrita
com a conta operacional. Não foram alterados os corpos das rotinas principais.

## Benchmark e documentação das consultas

A campanha original de 29/11/2026 permanece em `resultados/benchmark/` e não foi
reexecutada. A carga principal não foi modificada, portanto não houve necessidade
de substituir medições ou criar nova campanha.

[Dez consultas consolidadas](03_consultas_resultados.md): especificações textuais,
categorias, SQL A/B, amostras reais, totais, médias de cinco execuções, justificativa
semântica e análise dos planos. Q07 está explicitamente classificada como
**inconclusiva quanto à superioridade de uma formulação**. Não foram criadas
condições artificiais para produzir ganho de desempenho.

O executor foi dividido em preparação, coleta e exportação:

1. `--preparar`: pode criar os três índices e executar ANALYZE TABLE. É uma ação
   separada, que precisa de autorização; não foi executada nesta etapa.
2. `--campanha NOME`: exige um diretório novo em `resultados/campanhas/NOME`.
   Recusa diretório existente, mesmo incompleto, antes de coletar ou exportar.
   A coleta só executa SELECT, SHOW e EXPLAIN; confere os índices existentes.
3. A exportação grava os dados coletados depois da execução, sem reescrever
   `04_consultas.sql`. Falhas recebem `estado.json` com status `falhou`.
4. `--exportar-sql CAMINHO`: exportação independente, com abertura exclusiva,
   recusando arquivo existente. Não requer conexão ao banco.

Exemplos para uma eventual campanha futura, sem mover ou apagar a original:

```sh
TP2_LOGIN_PATH='ibd@127.0.0.1:3306' .venv/bin/python -B scripts/benchmark.py --campanha nova_campanha
.venv/bin/python -B scripts/benchmark.py --exportar-sql /tmp/consultas_tp2_novo.sql
```

Os seis testes locais cobrem a recusa da campanha original, proteção de campanha
parcial, falha sem resumo de sucesso, exportação sem sobrescrita, parsing dos SQLs
isolados e recusa de testes com escrita na produção. Não substituem a execução
futura dos testes de privilégio no servidor.

## Reproduzir somente as verificações autorizadas

```sh
.venv/bin/python -B scripts/finalizar_tecnico.py --verificar
.venv/bin/python -B scripts/verificar_evidencias.py --banco
.venv/bin/python -B -m unittest discover -s tests -v
```

Essas verificações não criam usuários, não concedem privilégios e não alteram a
carga. Novas evidências recebem timestamp. O manifesto dos 68 arquivos deve ser
preservado como referência e não regenerado para esconder alterações.

## Pendências

- Autorizar ou executar posteriormente a instalação administrativa revisada e os
  testes isolados; até lá, a totalidade continua vulnerável pela conta ibd.
- Definir localmente a senha operacional após a futura instalação.
- Conferir a notação relacional com o material da disciplina: não foi confirmada.
- Confirmar com o professor a aceitação das ferramentas auxiliares.
- Conferir visualmente as datas no Workbench com `05_datas_workbench.sql`.
- Preparar o relatório acadêmico final e o vídeo. A autoavaliação continua a cargo
  dos integrantes; não foram inventadas contribuições, benefícios ou dificuldades.

## Arquivos alterados e novos

| Arquivo | Alteração |
| --- | --- |
| `README.md` | Estado atual, comandos seguros, evidências e pendências explícitas |
| `requirements.txt` | Extra RSA do PyMySQL para autenticação da futura conta |
| `scripts/banco.py` | Leitura segura de perfil existente em memória, mantendo getpass |
| `scripts/benchmark.py` | Guarda antes de escrita, campanhas separadas e separação das três etapas |
| `scripts/auditar.py` | Destino novo por timestamp ou destino explícito |
| `scripts/validar_carga.py` | Evidências novas sem substituir a validação histórica |
| `scripts/testar_integridade.py` | Escrita restrita ao banco isolado e destino separado |
| `scripts/inspecionar.py` | Perfil correto e saída isolada por timestamp |
| `scripts/documentar_resultados.py` | Q07 explicitamente inconclusiva e médias em cada seção |
| `docs/02_execucao_validada.md` | Identificação do conteúdo histórico e referência ao estado atual |
| `docs/03_consultas_resultados.md` | Documento consolidado atualizado a partir dos resultados originais |
| `docs/05_finalizacao_tecnica.md` | Este registro consolidado |
| `07_instalacao_operacional.sql` | Novo plano administrativo revisável, não executado |
| `scripts/finalizar_tecnico.py` | Verificação de leitura e instalação/testes futuros em base isolada |
| `scripts/verificar_evidencias.py` | Conferência independente de hashes, estatísticas, CSVs e SELECTs atuais |
| `tests/test_seguranca_execucao.py` | Seis regressões locais de segurança do executor |
| `resultados/finalizacao/` | Novas evidências, separadas dos resultados originais |

Os SQLs 01–04, o catálogo e os resultados experimentais originais não foram
reescritos. A dependência adicional foi instalada somente na `.venv` do projeto.
