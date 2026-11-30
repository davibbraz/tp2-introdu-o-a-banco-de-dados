"""Duas formulações por consulta, aquecimento, cinco medições alternadas e planos reais."""
from collections import Counter
from pathlib import Path
import datetime
import hashlib
import json
import platform
import statistics
import time
from banco import ROOT, conectar, query, scalar, contagens, csv_save, json_save


def catalogo():
    dados = json.loads((ROOT/'consultas/catalogo.json').read_text(encoding='utf-8'))
    assert len(dados) == 10 and len({q['id'] for q in dados}) == 10
    assert Counter(q['categoria'] for q in dados) == {
        'selecao_projecao': 2, 'juncao_duas': 3, 'juncao_tres_mais': 3, 'agregacao_juncao': 2}
    return dados


def exportar_sql(dados, destino):
    sql = ['USE gestao_pesquisa;\n']
    for q in dados:
        sql.append(f"-- {q['id']} | {q['categoria']}\n-- {q['descricao']}\n-- {q['comparacao']}")
        for v in 'AB':
            sql.append(f"-- Formulação {v}\n{q[v]};\n")
    with Path(destino).open('x', encoding='utf-8') as f:
        f.write('\n'.join(sql))


INDICES = [('Artigo', 'idx_artigo_data', 'data_publicacao'),
           ('Aluno', 'idx_aluno_curso_nivel', 'curso,nivel'),
           ('PalavraChave', 'idx_palavra_termo', 'palavra_chave')]


def preparar(c):
    """Etapa explícita e separada: pode criar índices e atualizar estatísticas."""
    adicionados = []
    for tabela, nome, col in INDICES:
        existe = scalar(c, 'SELECT COUNT(*) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME=%s AND INDEX_NAME=%s', (tabela, nome))
        if not existe:
            query(c, f'CREATE INDEX `{nome}` ON `{tabela}`({col})')
            adicionados.append(nome)
    for tabela in contagens(c):
        result = query(c, f'ANALYZE TABLE `{tabela}`')[1]
        if not any(r[2] == 'status' and r[3] == 'OK' for r in result):
            raise RuntimeError(f'ANALYZE TABLE não confirmou OK: {tabela}')
    return adicionados


def ambiente(c):
    """Somente leitura; a medição não prepara nem modifica o banco."""
    for tabela, nome, col in INDICES:
        reais = query(c, 'SELECT COLUMN_NAME FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME=%s AND INDEX_NAME=%s ORDER BY SEQ_IN_INDEX', (tabela, nome))[1]
        if [r[0] for r in reais] != col.split(','):
            raise RuntimeError(f'Índice ausente ou diferente: {nome}; use a preparação separada.')
    if scalar(c, 'SELECT @@foreign_key_checks') != 1:
        raise RuntimeError('FKs precisam estar ativas.')
    return {'instante_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'mysql': scalar(c, 'SELECT VERSION()'), 'python': platform.python_version(),
            'sistema': platform.platform(), 'contagens': contagens(c),
            'sql_mode': scalar(c, 'SELECT @@sql_mode'),
            'isolamento': scalar(c, 'SELECT @@transaction_isolation'),
            'foreign_key_checks': scalar(c, 'SELECT @@foreign_key_checks'),
            'buffer_pool_bytes': scalar(c, 'SELECT @@innodb_buffer_pool_size'),
            'optimizer_switch': scalar(c, 'SELECT @@optimizer_switch'),
            'medicao': 'perf_counter_ns antes de execute até após fetchall; inclui transferência e decodificação; exclui arquivos, comparação e EXPLAIN',
            'aquecimentos_por_formulacao': 1, 'repeticoes_por_formulacao': 5,
            'ordem': 'AB,BA,AB,BA,AB; Q01 a Q10; sem limpeza de cache',
            'indices': {t: dict(zip(['colunas', 'linhas'], query(c, f'SHOW INDEX FROM `{t}`'))) for t in contagens(c)}}


def reservar(pasta):
    """Falha antes de qualquer SQL/exportação, inclusive para campanha parcial."""
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=False)
    return pasta


def exportar(pasta, arquivos):
    """Exporta somente dados já coletados; nunca escreve no SQL original."""
    for relativo, tipo, valor in arquivos:
        destino = pasta / relativo
        if tipo == 'csv':
            csv_save(destino, *valor)
        elif tipo == 'json':
            json_save(destino, valor)
        else:
            destino.parent.mkdir(parents=True, exist_ok=True)
            with destino.open('x', encoding='utf-8') as f:
                f.write(valor)


def run(c, pasta=None):
    pasta = reservar(pasta or ROOT/'resultados/benchmark')
    try:
        arquivos, resumos = executar(c)
        exportar(pasta, arquivos)
        json_save(pasta/'estado.json', {'status': 'concluido'})
        return resumos
    except BaseException as exc:
        json_save(pasta/'estado.json', {'status': 'falhou', 'tipo': type(exc).__name__})
        raise


def executar(c):
    dados = catalogo()
    arquivos = [('ambiente.json', 'json', ambiente(c)),
                ('catalogo.json', 'json', dados)]
    individuais = []
    resumos = []
    equivalencias = []
    for q in dados:
        referencia = None
        tempos = {'A': [], 'B': []}
        for v in 'AB':
            header, rows = query(c, q[v])
            atual = Counter(rows)
            if referencia is None:
                referencia = atual
            assert atual == referencia, f"Resultados diferentes no aquecimento {q['id']} {v}"
            arquivos.append((f'{q["id"]}/{v}_resultado.csv', 'csv', (header, rows)))
        for repeticao in range(1, 6):
            for v in ('AB' if repeticao % 2 else 'BA'):
                with c.cursor() as cur:
                    t0 = time.perf_counter_ns()
                    cur.execute(q[v])
                    rows = cur.fetchall()
                    ms = (time.perf_counter_ns()-t0)/1e6
                assert Counter(rows) == referencia, f"Resultado instável {q['id']} {v}"
                tempos[v].append(ms)
                individuais.append((q['id'], v, repeticao, ms, len(rows)))
        # EXPLAIN ANALYZE executa a consulta: suas durações não entram na média.
        for v in 'AB':
            _, plano = query(c, 'EXPLAIN ANALYZE '+q[v])
            arquivos.append((f'{q["id"]}/{v}_explain_analyze.txt', 'txt', '\n'.join(str(r[0]) for r in plano)+'\n'))
            header, plano_json = query(c, 'EXPLAIN FORMAT=JSON '+q[v])
            arquivos.append((f'{q["id"]}/{v}_explain.json', 'txt', str(plano_json[0][0])+'\n'))
            ts = tempos[v]
            resumos.append((q['id'], v, len(ts), statistics.mean(ts), statistics.median(ts),
                            statistics.stdev(ts), min(ts), max(ts), sum(referencia.values())))
        # Representação ordenada compara multiconjuntos, incluindo multiplicidades.
        digest = hashlib.sha256(repr(sorted(referencia.items(), key=lambda x: repr(x[0]))).encode()).hexdigest()
        equivalencias.append({'consulta': q['id'], 'equivalentes_na_carga': True,
                              'linhas': sum(referencia.values()), 'sha256_multiconjunto': digest})
        print(q['id'], {v: round(statistics.mean(tempos[v]), 3) for v in 'AB'}, 'ms; linhas:', sum(referencia.values()), flush=True)
    arquivos += [('medicoes.csv', 'csv', (['consulta', 'formulacao', 'repeticao', 'ms', 'linhas'], individuais)),
                 ('resumo.csv', 'csv', (['consulta', 'formulacao', 'repeticoes', 'media_ms', 'mediana_ms', 'desvio_padrao_ms', 'min_ms', 'max_ms', 'linhas'], resumos)),
                 ('equivalencia.json', 'json', equivalencias)]
    return arquivos, resumos



if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_mutually_exclusive_group(required=True)
    actions.add_argument('--preparar', action='store_true', help='DDL/ANALYZE: executar somente após autorização')
    actions.add_argument('--campanha', help='Novo nome, dentro de resultados/campanhas')
    actions.add_argument('--exportar-sql', type=Path, help='Novo arquivo; não sobrescreve')
    args = parser.parse_args()
    if args.exportar_sql:
        exportar_sql(catalogo(), args.exportar_sql)
    else:
        if args.campanha and (not args.campanha.replace('-', '').replace('_', '').isalnum()):
            parser.error('Nome de campanha inválido.')
        if args.campanha and (ROOT/'resultados/campanhas'/args.campanha).exists():
            parser.error('Campanha existente; nenhum SQL foi executado.')
        with conectar() as c:
            if args.preparar:
                print('Índices adicionados:', preparar(c))
            else:
                run(c, ROOT/'resultados/campanhas'/args.campanha)
