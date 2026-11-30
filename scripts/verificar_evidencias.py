"""Revalida campanha original e, opcionalmente, seus resultados no banco (READ ONLY)."""
import argparse
from collections import Counter
import csv
import datetime
import hashlib
import json
import math
from pathlib import Path
import statistics

from banco import ROOT, conectar, query, json_save


def verificar(banco=False):
    pasta=ROOT/'resultados/benchmark'
    hashes=json.loads((ROOT/'resultados/finalizacao/originais_sha256.json').read_text())
    alterados=[p for p,h in hashes.items() if hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=h]
    if alterados:raise AssertionError('Originais alterados: '+', '.join(alterados))
    qs=json.loads((ROOT/'consultas/catalogo.json').read_text())
    with (pasta/'medicoes.csv').open() as f:med=list(csv.DictReader(f))
    with (pasta/'resumo.csv').open() as f:res=list(csv.DictReader(f))
    if len(med)!=100 or len(res)!=20:raise AssertionError('Quantidade incorreta de medições/resumos.')
    comparacoes=[];esperados={}
    for q in qs:
        csvs=[];headers=[]
        for v in 'AB':
            with (pasta/q['id']/f'{v}_resultado.csv').open() as f:
                r=csv.reader(f);headers.append(next(r));csvs.append(Counter(tuple(x) for x in r))
            m=[r for r in med if r['consulta']==q['id'] and r['formulacao']==v]
            if sorted(int(r['repeticao']) for r in m)!=[1,2,3,4,5]:raise AssertionError('Repetições incorretas.')
            candidatos=[r for r in res if r['consulta']==q['id'] and r['formulacao']==v]
            if len(candidatos)!=1:raise AssertionError('Resumo ausente ou duplicado.')
            s=candidatos[0];ts=[float(r['ms']) for r in m]
            for field,val in [('media_ms',statistics.mean(ts)),('mediana_ms',statistics.median(ts)),('desvio_padrao_ms',statistics.stdev(ts)),('min_ms',min(ts)),('max_ms',max(ts))]:
                if not math.isclose(float(s[field]),val,rel_tol=1e-12):raise AssertionError('Estatística incorreta.')
            n=sum(csvs[-1].values())
            if int(s['linhas'])!=n or any(int(r['linhas'])!=n for r in m):raise AssertionError('Total de linhas incorreto.')
            if q[v]+';' not in (ROOT/'04_consultas.sql').read_text():raise AssertionError('SQL diverge do catálogo.')
            json.loads((pasta/q['id']/f'{v}_explain.json').read_text())
        if headers[0]!=headers[1] or csvs[0]!=csvs[1]:raise AssertionError('CSVs A/B diferentes.')
        esperados[q['id']]=(headers[0],csvs[0])
        comparacoes.append(dict(consulta=q['id'],linhas=sum(csvs[0].values()),csvs_equivalentes=True,estatisticas_corretas=True))
    if banco:
        with conectar('ibd@127.0.0.1:3306') as c:
            query(c,'START TRANSACTION READ ONLY')
            try:
                for q,comp in zip(qs,comparacoes):
                    for v in 'AB':
                        header,rows=query(c,q[v])
                        normal=Counter(tuple('' if x is None else str(x) for x in row) for row in rows)
                        if header!=esperados[q['id']][0] or normal!=esperados[q['id']][1]:raise AssertionError('Banco atual diverge do resultado original: '+q['id']+v)
                    comp['banco_atual_igual_aos_csvs']=True
            finally:c.rollback()
    result={'instante_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'originais_preservados':len(hashes),'medicoes':len(med),'consultas':comparacoes,
            'tipo':'Verificação de correção; não é uma nova campanha de desempenho.'}
    destino=ROOT/'resultados/finalizacao'/datetime.datetime.now(datetime.timezone.utc).strftime('evidencias_%Y%m%dT%H%M%S%fZ.json')
    json_save(destino,result)
    print('Originais preservados:',len(hashes),'| medições conferidas:',len(med),'| pares equivalentes:',len(comparacoes),'| banco atual:',banco)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--banco',action='store_true',help='Executa apenas SELECT, em transação READ ONLY')
    verificar(parser.parse_args().banco)
