"""Inspeção autenticada, sem escrita no banco."""
import datetime
import difflib
from pathlib import Path
from banco import ROOT, TABELAS, conectar, query, contagens, json_save
from inspecionar import consultas


def run(c, pasta=None):
    pasta = Path(pasta or ROOT / 'resultados' / 'finalizacao' /
                 datetime.datetime.now(datetime.timezone.utc).strftime('inspecao_%Y%m%dT%H%M%S%fZ'))
    dados = {'instante_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
             'contagens': contagens(c), 'consultas': []}
    for nome, bloco in consultas():
        # As consultas da inspeção não contêm ; dentro de literais.
        for n, sql in enumerate(bloco.split(';')):
            if not sql.strip():
                continue
            try:
                cols, rows = query(c, sql)
                dados['consultas'].append({'nome': f'{nome}_{n}', 'sql': sql,
                                           'colunas': cols, 'linhas': rows})
            except Exception as e:
                dados['consultas'].append({'nome': f'{nome}_{n}', 'erro': str(e)})
    # Identificar explicitamente os registros pré-existentes antes de qualquer limpeza.
    for t in TABELAS:
        cols, rows = query(c, f'SELECT * FROM `{t}` LIMIT 100')
        dados['consultas'].append({'nome': f'amostra_{t}', 'colunas': cols, 'linhas': rows})
    json_save(pasta / 'auditoria.json', dados)
    print('Contagens:', dados['contagens'])
    for item in dados['consultas']:
        if item['nome'].startswith(('ambiente', 'rotina_', 'amostra_')):
            print(item)
    print('Auditoria salva em', pasta)
    return dados


if __name__ == '__main__':
    with conectar() as c:
        run(c)
