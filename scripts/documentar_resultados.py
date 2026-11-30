"""Gera apoio Markdown a partir exclusivamente dos CSVs e planos executados."""
import csv
import json
from banco import ROOT

ANALISE = {
    'Q01': 'A usa idx_artigo_data e retorna 1.791 linhas por intervalo; B aplica YEAR e varre os 30.000 artigos. A redução de trabalho aparece no plano, mas a diferença do tempo total é moderada porque há o mesmo resultado para transferir.',
    'Q02': 'Ambas usam idx_aluno_curso_nivel com os mesmos dois intervalos e 838 linhas. IN e OR não trouxeram mudança estrutural de plano; a diferença pequena desta campanha não sustenta superioridade geral.',
    'Q03': 'Ambas varrem 200 professores, filtram 76 e procuram alunos por siape_professor, produzindo 383 linhas. Trocar JOIN por vírgula e inverter FROM não impediu o otimizador de escolher o mesmo plano; a dispersão é maior que a diferença de médias.',
    'Q04': 'Os planos são iguais: busca coberta em idx_palavra_termo e 2.750 buscas na PK de Artigo. O EXISTS foi transformado em acesso equivalente à junção. Não há ganho estrutural observado.',
    'Q05': 'Ambas varrem 600 projetos, selecionam 244 financiados pelo CNPq e usam a FK id_projeto para encontrar pesquisas, retornando 416 em andamento. IN foi otimizado para o mesmo encadeamento; os tempos próximos são coerentes com isso.',
    'Q06': 'A lê títulos durante o intervalo de 1.791 artigos. B faz esse intervalo coberto pelo índice e só busca o título por PK para as 568 linhas finais, mas acrescenta uma subconsulta escalar. Ambas fazem 1.791 buscas de leituras e 1.485 de alunos; o custo dominante é semelhante e a diferença de médias é pequena.',
    'Q07': 'Conclusão: inconclusiva quanto à superioridade de uma formulação. A elimina duplicatas em tabela temporária após a junção; B materializa identificadores antes de buscar Pesquisa. Nesta carga as 24 combinações já são distintas. Os tempos abaixo de 1 ms e a dispersão elevada impedem uma conclusão robusta de desempenho; não usar a razão das médias como ganho comprovado.',
    'Q08': 'A busca Artigo para 5.232 citações qualificadas e depois deduplica títulos/IDs para 4.160 linhas. B materializa e deduplica IDs primeiro e faz somente 4.160 buscas em Artigo. O menor número de buscas e a deduplicação de identificadores antes dos títulos fundamentam o menor tempo observado de B.',
    'Q09': 'A agrega 4.000 linhas da junção em tabela temporária; B faz 200 contagens correlacionadas com o índice coberto siape_professor, sem a agregação global temporária. B foi mais rápida nesta carga; subconsulta correlacionada não é necessariamente pior quando a busca é bem indexada.',
    'Q10': 'A procura 45 leituras por participação, em 5.896 loops (cerca de 265.320 leituras visitadas), e agrega 86.218 combinações qualificadas. B varre 180.000 leituras uma vez, filtra 58.782, materializa 4.000 agregados de alunos e junta 5.896 agregados antes do agrupamento final. A redução do trabalho repetido e da cardinalidade intermediária fundamenta a vantagem de B. Os tempos do EXPLAIN são de execuções separadas, não as cinco medições do cliente.'
}

EQUIVALENCIA = {
    'Q01': 'Para datas válidas, pertencer ao intervalo de 2024 equivale a YEAR=2024; a coluna é NOT NULL.',
    'Q02': 'IN de dois valores equivale à disjunção das duas igualdades, mantendo curso como condição comum.',
    'Q03': 'INNER JOIN equivale ao produto filtrado pela mesma igualdade de chaves e mesmos predicados.',
    'Q04': 'A PK (id_artigo,palavra_chave) garante no máximo uma correspondência com a palavra fixa; assim JOIN não multiplica linhas e equivale a EXISTS.',
    'Q05': 'Projeto.id_projeto é único: JOIN e IN selecionam a mesma pesquisa. id_projeto NULL não satisfaz nenhum dos dois.',
    'Q06': 'A PK de Artigo torna escalar a busca do título; IN garante a existência e o ano. As mesmas chaves e filtros preservam cada leitura uma vez.',
    'Q07': 'DISTINCT faz a pergunta existencial, removendo multiplicação por alunos; EXISTS retorna a pesquisa uma vez mesmo com vários orientandos participantes.',
    'Q08': 'DISTINCT remove multiplicação por citações; EXISTS expressa a mesma existência. A projeção inclui a PK de Artigo, sem colapsar artigos diferentes com título igual.',
    'Q09': 'COUNT(a.matricula) no LEFT JOIN resulta em zero sem orientandos, assim como COUNT(*) na subconsulta. A PK do professor impede mistura de grupos.',
    'Q10': 'A soma das contagens parciais preserva COUNT; soma das notas dividida pela soma das contagens preserva AVG ponderada. O filtro nota>=8 exclui NULL em ambos. Grupos sem leitura qualificada são omitidos em ambas as junções internas; a especificação arredonda a média para duas casas.'
}


def main():
    qs = json.loads((ROOT/'consultas/catalogo.json').read_text(encoding='utf-8'))
    pasta = ROOT/'resultados/benchmark'
    with (pasta/'resumo.csv').open(encoding='utf-8') as f:
        resumo = {(r['consulta'],r['formulacao']):r for r in csv.DictReader(f)}
    lines = ['# Dez consultas: resultados efetivos e planos', '',
             'Campanha original de 29/11/2026, preservada. Os testes complementares '
             'não substituem esses resultados. Ver [correções e estado atual](05_finalizacao_tecnica.md).', '',
             'A distribuição é 2 de seleção/projeção, 3 de junção de duas relações, '
             '3 de junção de três ou mais e 2 de agregação sobre junção. '
             'Cada formulação teve um aquecimento e cinco medições; as médias abaixo '
             'incluem execute/fetchall no cliente TCP. Ver [metodologia](02_execucao_validada.md).', '',
             '| Consulta | Linhas | Média A (ms) | Média B (ms) | Desvio A (ms) | Desvio B (ms) |',
             '| --- | ---: | ---: | ---: | ---: | ---: |']
    for q in qs:
        a,b = [resumo[q['id'],v] for v in 'AB']
        vals = [a['media_ms'],b['media_ms'],a['desvio_padrao_ms'],b['desvio_padrao_ms']]
        lines.append(f"| {q['id']} | {a['linhas']} | "+' | '.join(f'{float(v):.3f}' for v in vals)+' |')
    lines += ['', 'Os vinte resultados completos, cem tempos individuais, equivalências e planos '
              'estão em `resultados/benchmark/`. As amostras abaixo contêm até três linhas reais, '
              'sem ordenação prometida. Os resultados completos não têm LIMIT. '
              'A comparação usa multiconjuntos, não a ordem física das linhas.', '']
    for q in qs:
        qid = q['id']
        lines += [f'## {qid} — {q["categoria"]}', '', q['descricao'], '',
                  'Relações: '+', '.join(q['relacoes'])+'.', '', q['comparacao'], '']
        lines += [f'Médias de cinco execuções: A = {float(resumo[qid,"A"]["media_ms"]):.3f} ms; '
                  f'B = {float(resumo[qid,"B"]["media_ms"]):.3f} ms.', '']
        for v in 'AB':
            lines += [f'Formulação {v}:', '', '```sql', q[v]+';', '```', '']
        lines += ['Equivalência: '+EQUIVALENCIA[qid], '', 'Resultado real (amostra de A):', '']
        with (pasta/qid/'A_resultado.csv').open(encoding='utf-8') as f:
            reader = csv.reader(f)
            header = next(reader)
            sample = [row for _,row in zip(range(3), reader)]
        safe = lambda cell: cell.replace('|', '\\|').replace('\n', ' ')
        lines += ['| '+' | '.join(map(safe, header))+' |', '| '+' | '.join('---' for _ in header)+' |']
        lines += ['| '+' | '.join(map(safe,row))+' |' for row in sample]
        lines += ['', f'Total: {resumo[qid,"A"]["linhas"]} linhas. '
                  f'[Resultado completo A](../resultados/benchmark/{qid}/A_resultado.csv) e '
                  f'[B](../resultados/benchmark/{qid}/B_resultado.csv).', '',
                  'Interpretação dos planos: '+ANALISE[qid], '',
                  f'[EXPLAIN ANALYZE A](../resultados/benchmark/{qid}/A_explain_analyze.txt) e '
                  f'[B](../resultados/benchmark/{qid}/B_explain_analyze.txt).', '']
    (ROOT/'docs/03_consultas_resultados.md').write_text('\n'.join(lines), encoding='utf-8')
    print('Documentação das dez consultas gerada a partir das evidências reais.')


if __name__ == '__main__':
    main()
