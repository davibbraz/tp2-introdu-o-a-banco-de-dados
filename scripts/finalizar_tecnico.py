"""Finalização isolada; instalação administrativa exige autorização prévia.

Credenciais ficam apenas em memória. Não executa DML na carga principal.
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import contextlib
import datetime
import getpass
import hashlib
import io
import importlib.util
import json
from pathlib import Path
import subprocess
import threading

import pymysql
from banco import ROOT, TABELAS, conectar, query, scalar, json_save, contagens
from auditar import run as auditar
from validar_carga import run as validar
from testar_integridade import run as integridade

PRINCIPAL = 'gestao_pesquisa'
TESTE = 'gestao_pesquisa_testes_tp2'
CONTA = 'tp2_operacional'


def script_sql(c, texto):
    """Lê os delimitadores dos SQL originais, sem executar USE no banco principal."""
    delimitador, bloco = ';', []
    for linha in texto.splitlines():
        if linha.strip().upper().startswith('DELIMITER '):
            delimitador = linha.strip().split()[1]
            continue
        if not linha.strip() or linha.lstrip().startswith('--'):
            continue
        bloco.append(linha)
        if linha.rstrip().endswith(delimitador):
            query(c, '\n'.join(bloco).rstrip()[:-len(delimitador)])
            bloco = []
    if bloco:
        raise ValueError('SQL incompleto.')


def root_config():
    # Apenas autenticação local já existente, sem reset de senha ou configuração.
    result = subprocess.run(['mysql', '--no-defaults', '--user=root', '--protocol=SOCKET',
                             '--batch', '--skip-column-names', '--execute', 'SELECT @@socket'],
                            capture_output=True, text=True, timeout=10)
    if result.returncode:
        raise RuntimeError('Autenticação administrativa local indisponível; nenhum reset será feito.')
    return dict(user='root', unix_socket=result.stdout.strip(), charset='utf8mb4',
                autocommit=True, connect_timeout=10)


def fingerprint(c):
    """Hash de todas as linhas ordenadas pela PK; não se limita a contar registros."""
    out = {}
    for tabela in TABELAS:
        pk = [r[0] for r in query(c, 'SELECT COLUMN_NAME FROM information_schema.KEY_COLUMN_USAGE WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME=%s AND CONSTRAINT_NAME=\'PRIMARY\' ORDER BY ORDINAL_POSITION', (tabela,))[1]]
        digest = hashlib.sha256()
        with c.cursor(pymysql.cursors.SSCursor) as cur:
            cur.execute(f'SELECT * FROM `{tabela}` ORDER BY '+','.join(f'`{x}`' for x in pk))
            for row in cur:
                digest.update((json.dumps(row, default=str, ensure_ascii=False)+'\n').encode())
        out[tabela] = digest.hexdigest()
    return {'contagens': contagens(c), 'sha256_linhas_por_pk': out,
            'grants': query(c, 'SHOW GRANTS')[1]}


def conferir_principal(c, pasta, sufixo):
    query(c, 'START TRANSACTION READ ONLY')
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            a = auditar(c, pasta/f'inspecao_{sufixo}')
            v = validar(c, pasta/f'validacao_principal_{sufixo}.json')
        erros = [x for x in a['consultas'] if 'erro' in x]
        if erros:
            raise RuntimeError('Inspeção incompleta; conferir as evidências.')
        tables = query(c, 'SHOW TABLES')[1]
        routines = query(c, 'SELECT ROUTINE_NAME FROM information_schema.ROUTINES WHERE ROUTINE_SCHEMA=DATABASE()')[1]
        if {r[0] for r in tables} != set(TABELAS) or {r[0] for r in routines} != {'CriarPesquisa','RemoverParticipante'}:
            raise RuntimeError('Conjunto inesperado de tabelas ou rotinas.')
        fp = fingerprint(c)
        json_save(pasta/f'principal_{sufixo}.json', fp)
        print(f'Principal {sufixo}: nove tabelas, dois procedimentos, {len(v["testes"])} verificações aprovadas.')
        return fp
    finally:
        c.rollback()


def fronteiras(c, pasta):
    checks = []
    def check(nome, ok, **evidencia):
        checks.append(dict(teste=nome, passou=bool(ok), **evidencia))
        if not ok:
            raise AssertionError(nome)
    # Base pequena, intencionalmente diferente da carga experimental original.
    for siape in ['S000001','SOUTRO','SVAZIO']:
        query(c, 'INSERT INTO Professor VALUES (%s,%s,%s,%s)', (siape, siape, siape+'@example.invalid','Computação'))
    for matricula, prof in [('A1','S000001'),('A2','S000001'),('A3','SOUTRO'),('A4','SOUTRO')]:
        query(c,'INSERT INTO Aluno VALUES (%s,%s,%s,%s,%s,%s,%s)',
              (matricula,matricula,matricula+'@example.invalid','Mestrado','Computação','2020-01-01',prof))
    query(c,"INSERT INTO Projeto(titulo,agencia_fomento,data_inicio,data_fim,siape_professor) VALUES ('Projeto fronteira','CNPq','2020-01-01','2025-12-31','S000001')")
    projeto = scalar(c,'SELECT LAST_INSERT_ID()')
    pesquisas=[]
    for titulo, aluno in [('Com leituras','A1'),('Sem leituras qualificadas','A3')]:
        query(c,'CALL CriarPesquisa(%s,%s,%s,%s,%s,%s,%s,%s,%s)',
              (titulo,'Computação','bancos de dados','2021-01-01','Em andamento',projeto,aluno,'Responsável','2021-01-01'))
        pesquisas.append(scalar(c,'SELECT LAST_INSERT_ID()'))
    query(c,"INSERT INTO Participa VALUES ('A2',%s,'Colaborador','2021-01-01')",(pesquisas[0],))
    artigos=[]
    for i in range(4):
        query(c,'INSERT INTO Artigo(titulo,veiculo,data_publicacao,doi,tipo,matricula_aluno,data_cadastro) VALUES (%s,%s,%s,%s,%s,%s,%s)',
              (f'Artigo fronteira {i}','Veículo sintético','2024-01-01',f'10.0000/tp2-sintetico-{i}' if i<2 else None,'Periódico','A1','2024-01-02'))
        artigos.append(scalar(c,'SELECT LAST_INSERT_ID()'))
    for aluno, ix, nota in [('A1',0,8),('A1',1,8),('A2',0,10),('A3',2,7),('A3',3,None)]:
        query(c,'INSERT INTO Leitura VALUES (%s,%s,%s,%s,%s)',(aluno,artigos[ix],'2024-02-01',nota,None))
    for aid, palavras in zip(artigos,[['aprendizado de máquina'],['aprendizado de máquina','bancos de dados','teste'],[],['sintético','fronteira']]):
        for palavra in palavras:
            query(c,'INSERT INTO PalavraChave VALUES (%s,%s)',(aid,palavra))
    for rid in pesquisas:
        query(c,'INSERT INTO Citacao VALUES (%s,%s,%s,%s)',(rid,artigos[0],'Introdução',9))
    qs=json.loads((ROOT/'consultas/catalogo.json').read_text())
    resultados={}
    for q in qs:
        ha,a=query(c,q['A']); hb,b=query(c,q['B'])
        check(q['id']+' A/B equivalentes',ha==hb and Counter(a)==Counter(b),linhas=len(a))
        resultados[q['id']]={'colunas':ha,'A':a,'B':b}
    check('Q09 professor sem orientandos retorna zero', any(r[0]=='SVAZIO' and r[2]==0 for r in resultados['Q09']['A']))
    check('Q07 múltiplos orientandos não duplicam pesquisa',len(resultados['Q07']['A'])==1 and resultados['Q07']['A'][0][0]==pesquisas[0])
    check('Q10 pesquisa sem leitura qualificada omitida', {r[0] for r in resultados['Q10']['A']}=={pesquisas[0]})
    q10=resultados['Q10']['A'][0]
    check('Q10 média ponderada e contagem',q10[2]==3 and str(q10[3])=='8.67',resultado=q10)
    check('Projeto com fim preenchido e válido',scalar(c,'SELECT COUNT(*) FROM Projeto WHERE data_fim IS NOT NULL AND data_fim>=data_inicio')==1)
    check('DOIs sintéticos preenchidos',scalar(c,'SELECT COUNT(*) FROM Artigo WHERE doi IS NOT NULL')==2)
    leituras=query(c,'SELECT a.matricula,COUNT(l.id_artigo) FROM Aluno a LEFT JOIN Leitura l ON l.matricula=a.matricula GROUP BY a.matricula ORDER BY a.matricula')[1]
    palavras=query(c,'SELECT a.id_artigo,COUNT(pc.palavra_chave) FROM Artigo a LEFT JOIN PalavraChave pc ON pc.id_artigo=a.id_artigo GROUP BY a.id_artigo ORDER BY a.id_artigo')[1]
    check('Quantidades de leituras variadas: 0,1,2',{r[1] for r in leituras}=={0,1,2},linhas=leituras)
    check('Quantidades de palavras variadas: 0,1,2,3',{r[1] for r in palavras}=={0,1,2,3},linhas=palavras)
    json_save(pasta/'fronteiras.json',{'banco':TESTE,'testes':checks,'resultados':resultados,'observacao':'DOIs fictícios; nenhum benchmark cronometrado desta base.'})
    return projeto,pesquisas


def permissoes(config, projeto, pesquisas, pasta):
    checks=[]
    def check(nome,ok,**evidencia):
        checks.append(dict(teste=nome,passou=bool(ok),**evidencia))
        if not ok: raise AssertionError(nome)
    with pymysql.connect(**config) as c:
        check('Conta operacional separada',scalar(c,'SELECT CURRENT_USER()')==CONTA+'@localhost')
        grants=query(c,'SHOW GRANTS')[1]
        check('Sem roles herdadas',scalar(c,'SELECT CURRENT_ROLE()')=='NONE')
        args=('Operacional','Computação','bancos de dados','2021-01-01','Planejada',projeto,'A1','Responsável','2021-01-01')
        call='CALL CriarPesquisa(%s,%s,%s,%s,%s,%s,%s,%s,%s)'
        query(c,call,args)
        rid=scalar(c,"SELECT id_pesquisa FROM Pesquisa WHERE titulo='Operacional'")
        check('CALL criação válido',scalar(c,'SELECT COUNT(*) FROM Participa WHERE id_pesquisa=%s',(rid,))==1)
        def rejeitar(nome,sql,params=None,codigos=(1142,1143)):
            try:query(c,sql,params)
            except pymysql.MySQLError as exc:
                check(nome,exc.args[0] in codigos,sql=sql,codigo=exc.args[0])
            else:raise AssertionError(nome+': operação indevidamente permitida')
        rejeitar('INSERT direto Pesquisa negado',"INSERT INTO Pesquisa(titulo,area,sub_area,data_inicio,status) VALUES ('Contorno','Computação','BD','2021-01-01','Planejada')")
        rejeitar('DELETE direto último participante negado','DELETE FROM Participa WHERE id_pesquisa=%s',(rid,))
        rejeitar('UPDATE pesquisa de Participa negado','UPDATE Participa SET id_pesquisa=%s WHERE id_pesquisa=%s',(pesquisas[1],rid))
        rejeitar('UPDATE matrícula de Participa negado',"UPDATE Participa SET matricula='A2' WHERE id_pesquisa=%s",(rid,))
        rejeitar('UPDATE identificador Pesquisa negado','UPDATE Pesquisa SET id_pesquisa=4000000000 WHERE id_pesquisa=%s',(rid,))
        rejeitar('TRUNCATE negado','TRUNCATE TABLE Participa')
        rejeitar('ALTER negado','ALTER TABLE Participa COMMENT=\'contorno\'')
        rejeitar('DROP negado','DROP TABLE PalavraChave')
        rejeitar('CREATE TABLE negado','CREATE TABLE Contorno(id INT)')
        antes=contagens(c)
        bad=list(args);bad[6]='INEXISTENTE'
        rejeitar('Criação inválida sofre rollback',call,bad,(1452,))
        check('Rollback preserva todas as contagens',contagens(c)==antes)
        rejeitar('Rotina recusa último participante','CALL RemoverParticipante(%s,%s)',('A1',rid),(1644,))
        check('Rollback da remoção preserva último participante',scalar(c,'SELECT COUNT(*) FROM Participa WHERE id_pesquisa=%s',(rid,))==1)
        query(c,"UPDATE Participa SET papel='Voluntário',data_entrada='2021-02-01' WHERE id_pesquisa=%s",(rid,))
        check('UPDATE de atributos permitido',scalar(c,"SELECT COUNT(*) FROM Participa WHERE id_pesquisa=%s AND papel='Voluntário'",(rid,))==1)
        query(c,"INSERT INTO Participa VALUES ('A2',%s,'Colaborador','2021-01-01')",(rid,))
        query(c,'CALL RemoverParticipante(%s,%s)',('A1',rid))
        check('Remoção válida por rotina',scalar(c,'SELECT COUNT(*) FROM Participa WHERE id_pesquisa=%s',(rid,))==1)
        query(c,"INSERT INTO Participa VALUES ('A1',%s,'Colaborador','2021-01-01')",(rid,))
        barrier=threading.Barrier(2)
        def remover(aluno):
            with pymysql.connect(**config) as outra:
                barrier.wait(timeout=10)
                try:
                    query(outra,'CALL RemoverParticipante(%s,%s)',(aluno,rid));return 'sucesso'
                except pymysql.MySQLError as exc:return exc.args[0]
        with ThreadPoolExecutor(max_workers=2) as pool:
            fs=[pool.submit(remover,a) for a in ['A1','A2']]
            resultados=[f.result(timeout=30) for f in fs]
        check('Concorrência operacional preserva um participante',Counter(resultados)==Counter(['sucesso',1644]) and scalar(c,'SELECT COUNT(*) FROM Participa WHERE id_pesquisa=%s',(rid,))==1,resultados=resultados)
        check('Sem pesquisas sem participantes',scalar(c,'SELECT COUNT(*) FROM Pesquisa p WHERE NOT EXISTS (SELECT 1 FROM Participa pa WHERE pa.id_pesquisa=p.id_pesquisa)')==0)
        # Na produção, testes negativos sem possibilidade de atingir linhas.
        query(c,'USE gestao_pesquisa')
        rejeitar('Produção DELETE Participa negado','DELETE FROM Participa WHERE 1=0')
        rejeitar('Produção UPDATE chaves negado','UPDATE Participa SET id_pesquisa=0 WHERE 1=0')
        rejeitar('Produção INSERT Pesquisa negado','INSERT INTO Pesquisa(titulo,area,sub_area,data_inicio,status) SELECT titulo,area,sub_area,data_inicio,status FROM Pesquisa WHERE 1=0')
    json_save(pasta/'permissoes.json',{'conta':CONTA+'@localhost','grants':grants,'testes':checks,'todos_passaram':all(x['passou'] for x in checks)})


def instalar(pasta):
    if importlib.util.find_spec('cryptography') is None:
        raise RuntimeError('Instale requirements.txt antes da administração (autenticação caching_sha2).')
    config=root_config()
    with pymysql.connect(**config) as admin:
        if scalar(admin,'SELECT COUNT(*) FROM information_schema.SCHEMATA WHERE SCHEMA_NAME=%s',(TESTE,)):
            raise RuntimeError('Banco de testes já existe; nada será recriado.')
        if scalar(admin,'SELECT COUNT(*) FROM mysql.user WHERE User=%s',(CONTA,)):
            raise RuntimeError('Conta já existe; nenhuma conta será substituída.')
        main=conectar('ibd@127.0.0.1:3306')
        try:
            antes=conferir_principal(main,pasta,'antes')
            texto=(ROOT/'07_instalacao_operacional.sql').read_text()
            # A primeira fase cria o banco e a conta. A resposta com senha NÃO é logada.
            comandos=[s.strip() for s in '\n'.join(l for l in texto.splitlines() if not l.startswith('--')).split(';') if s.strip()]
            query(admin,comandos[0])
            _,rows=query(admin,comandos[1])
            senha=rows[0][2]
            query(admin,'USE '+TESTE)
            for arq in ['01_schema.sql','02_restricoes.sql']:
                original=(ROOT/arq).read_text().replace('USE gestao_pesquisa;','USE '+TESTE+';')
                # Base recém-criada: não há rotinas a substituir.
                original='\n'.join(l for l in original.splitlines() if not l.startswith('DROP PROCEDURE IF EXISTS'))
                script_sql(admin,original)
            for sql in comandos[2:]:query(admin,sql)
            test_config={**config,'database':TESTE}
            with pymysql.connect(**test_config) as teste:
                integridade(teste,test_config,pasta/'integridade_isolada.json')
                projeto,pesquisas=fronteiras(teste,pasta)
                validar(teste,pasta/'validacao_fronteiras.json')
            op_config=dict(host='127.0.0.1',port=3306,user=CONTA,password=senha,database=TESTE,charset='utf8mb4',autocommit=True,connect_timeout=10)
            permissoes(op_config,projeto,pesquisas,pasta)
            del op_config,senha,rows
            depois=conferir_principal(main,pasta,'depois')
            if antes!=depois:raise AssertionError('A carga ou os privilégios administrativos mudaram.')
            json_save(pasta/'conclusao.json',{'status':'aprovado','principal_preservado':antes==depois,'conta':CONTA+'@localhost','banco_testes':TESTE,'senha':'aleatória, não registrada; definir localmente com --definir-senha','instante_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()})
        finally: main.close()
    print('Instalação e testes concluídos. Carga principal e privilégios ibd preservados.')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    a=parser.add_mutually_exclusive_group(required=True)
    a.add_argument('--verificar',action='store_true')
    a.add_argument('--aplicar-administracao',action='store_true',help='Somente após aprovação de 07_instalacao_operacional.sql')
    a.add_argument('--definir-senha',action='store_true',help='ALTER USER; exige autorização administrativa')
    args=parser.parse_args()
    if args.definir_senha:
        senha=getpass.getpass('Nova senha operacional (sem eco): ')
        if not senha or senha!=getpass.getpass('Repita a senha (sem eco): '):raise SystemExit('Senhas vazias ou diferentes.')
        with pymysql.connect(**root_config()) as c:
            query(c,"ALTER USER 'tp2_operacional'@'localhost' IDENTIFIED BY %s",(senha,))
        print('Senha definida; nenhum segredo gravado pelo script.')
        return
    pasta=ROOT/'resultados/finalizacao'/datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    pasta.mkdir(parents=True,exist_ok=False)
    try:
        if args.aplicar_administracao:instalar(pasta)
        else:
            with conectar('ibd@127.0.0.1:3306') as c:conferir_principal(c,pasta,'atual')
    except BaseException as exc:
        # Não registrar mensagens que possam incorporar argumentos sensíveis.
        json_save(pasta/'falha.json',{'status':'falhou','tipo':type(exc).__name__,'observacao':'Estado parcial preservado para inspeção; nenhum DROP automático.'})
        raise


if __name__=='__main__':main()
