# IBD — TP2 — Grupo 20

O banco principal é `gestao_pesquisa`, MySQL 8.4.13. A verificação de 30/11/2026
confirmou nove tabelas, onze FKs, dois procedimentos, **351.014 registros** e
**51 verificações de integridade aprovadas**. Os vinte SELECTs atuais produziram
os mesmos resultados da campanha original de 29/11/2026.

A carga principal e os resultados experimentais foram preservados. Os 68 arquivos
protegidos, incluindo SQLs 01–04 e a campanha original, mantiveram seus hashes.

**Estado administrativo:** o usuário decidiu apenas preparar os arquivos. A conta
restrita e o banco de testes não foram criados, nenhum GRANT foi aplicado e os
novos testes MySQL de permissões, fronteiras e concorrência não foram executados.
A brecha de totalidade da conta ibd continua pendente dessa instalação.

## Documentação e evidências

- [Correções, verificações atuais, contrato transacional e pendências](docs/05_finalizacao_tecnica.md).
- [Dez consultas: texto, SQL A/B, amostras, médias e análise dos planos](docs/03_consultas_resultados.md).
- [Roteiro do relatório e vídeo; autoavaliação a preencher pelo grupo](docs/04_roteiro_relatorio.md).
- [Campanha original: médias](resultados/benchmark/resumo.csv) e [100 medições](resultados/benchmark/medicoes.csv).
- [Evidências novas](resultados/finalizacao/) e [manifesto de preservação](resultados/finalizacao/originais_sha256.json).

Q07 é **inconclusiva quanto à superioridade de uma formulação**. As diferenças
pequenas não foram transformadas em alegações de ganho. Os documentos de execução
de 29/11 são históricos; o estado desta etapa está em `docs/05_finalizacao_tecnica.md`.

## Conexão e verificações de leitura

O perfil local existente é `ibd@127.0.0.1:3306`, não `tp2`. O helper pode usá-lo
sem copiar a senha para arquivos ou argumentos de processo. Sem perfil informado,
as ferramentas comuns solicitam senha por `getpass`, sem eco. Não enviar senhas
pelo chat nem incluí-las nos comandos, logs, `.env` ou repositório.

```sh
.venv/bin/pip install -r requirements.txt
.venv/bin/python -B scripts/finalizar_tecnico.py --verificar
.venv/bin/python -B scripts/verificar_evidencias.py --banco
.venv/bin/python -B -m unittest discover -s tests -v
```

As verificações do banco acima usam transação READ ONLY. As novas evidências são
gravadas separadamente com timestamp. Os seis testes locais não acessam MySQL.

## Instalação preparada, ainda não autorizada

Revisar [07_instalacao_operacional.sql](07_instalacao_operacional.sql) e obter
nova autorização antes de usar `scripts/finalizar_tecnico.py --aplicar-administracao`.
Esse executor criará uma conta operacional separada e a base isolada
`gestao_pesquisa_testes_tp2`, preservando ibd. Não executar o SQL inteiro sozinho;
o executor cria as rotinas de teste antes dos GRANTs correspondentes.

Os testes preparados verificam bloqueios de escrita direta, operações válidas,
rollback, concorrência e os casos de fronteira da auditoria. A suíte com escrita
recusa a base principal. Uma senha inicial aleatória ficará só em memória; o uso
posterior exigirá definir senha por prompt local, também mediante autorização.
`06_proposta_permissoes.sql` é a proposta histórica de role, não aplicada.

Não executar novamente `01_schema.sql` ou `02_restricoes.sql` sobre a produção.
Não repetir o gerador na carga atual. Os procedimentos controlam suas próprias
transações; não presumir que um rollback externo desfará um CALL confirmado.

## Benchmark

A campanha original permanece em `resultados/benchmark/`, com resultados completos
A/B, vinte EXPLAIN ANALYZE e vinte planos JSON. Nenhuma nova campanha foi necessária.

O executor agora separa preparação, medição e exportação. Uma campanha futura
exige nome novo e não sobrescreve a original:

```sh
TP2_LOGIN_PATH='ibd@127.0.0.1:3306' .venv/bin/python -B scripts/benchmark.py --campanha campanha_futura
.venv/bin/python -B scripts/benchmark.py --exportar-sql /tmp/consultas_tp2_novo.sql
```

`--preparar` é uma operação separada que pode criar índices e executar ANALYZE TABLE;
não deve ser executada sem autorização. A medição apenas lê o banco e seus planos.
A exportação SQL recusa arquivo existente. Tempos incluem execute/fetchall via TCP,
um aquecimento e cinco medições alternadas por formulação.

## Pendências acadêmicas

Notação da aula e aceitação das ferramentas auxiliares não foram confirmadas.
Conferência visual das datas no Workbench, relatório final de até 12 páginas,
autoavaliação com contribuições reais e vídeo de até 20 minutos continuam pendentes.
Os PDFs originais e o documento de erros comuns permanecem na raiz.
