"""Regressões que não acessam nem alteram MySQL."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import benchmark
from banco import ROOT
from finalizar_tecnico import script_sql
from testar_integridade import run as integridade


class SegurancaExecucao(unittest.TestCase):
    def test_campanha_original_recusada_antes_de_qualquer_sql_ou_exportacao(self):
        original=ROOT/'04_consultas.sql'
        antes=hashlib.sha256(original.read_bytes()).hexdigest()
        with patch.object(benchmark,'executar') as executar, patch.object(benchmark,'exportar') as exportar:
            with self.assertRaises(FileExistsError):benchmark.run(object())
            executar.assert_not_called();exportar.assert_not_called()
        self.assertEqual(antes,hashlib.sha256(original.read_bytes()).hexdigest())

    def test_diretorio_parcial_tambem_e_protegido(self):
        with tempfile.TemporaryDirectory() as d:
            destino=Path(d)/'campanha';destino.mkdir()
            (destino/'estado.json').write_text('parcial')
            with patch.object(benchmark,'executar') as executar:
                with self.assertRaises(FileExistsError):benchmark.run(object(),destino)
                executar.assert_not_called()
            self.assertEqual((destino/'estado.json').read_text(),'parcial')

    def test_falha_na_medicao_nao_exporta_resumo_de_sucesso(self):
        with tempfile.TemporaryDirectory() as d:
            destino=Path(d)/'nova'
            with patch.object(benchmark,'executar',side_effect=RuntimeError('falha')),patch.object(benchmark,'exportar') as exportar:
                with self.assertRaises(RuntimeError):benchmark.run(object(),destino)
                exportar.assert_not_called()
            self.assertEqual(json.loads((destino/'estado.json').read_text())['status'],'falhou')
            self.assertFalse((destino/'resumo.csv').exists())

    def test_exportacao_sql_nao_sobrescreve(self):
        with tempfile.TemporaryDirectory() as d:
            destino=Path(d)/'consultas.sql';destino.write_text('preservar')
            with self.assertRaises(FileExistsError):benchmark.exportar_sql(benchmark.catalogo(),destino)
            self.assertEqual(destino.read_text(),'preservar')

    def test_sql_isolado_preserva_corpos_das_rotinas(self):
        calls=[]
        with patch('finalizar_tecnico.query',side_effect=lambda c,sql:calls.append(sql)):
            for nome in ['01_schema.sql','02_restricoes.sql']:
                texto=(ROOT/nome).read_text().replace('USE gestao_pesquisa;','USE gestao_pesquisa_testes_tp2;')
                texto='\n'.join(l for l in texto.splitlines() if not l.startswith('DROP PROCEDURE IF EXISTS'))
                script_sql(None,texto)
        self.assertEqual(sum(s.startswith('CREATE TABLE') for s in calls),9)
        self.assertEqual(sum(s.startswith('CREATE PROCEDURE') for s in calls),2)
        self.assertFalse(any(s.startswith('DROP') or s=='USE gestao_pesquisa' for s in calls))
        self.assertTrue(all(s.endswith('END') for s in calls if s.startswith('CREATE PROCEDURE')))

    def test_suite_com_escrita_recusa_base_principal(self):
        class Conexao:
            db=b'gestao_pesquisa'
        with self.assertRaisesRegex(RuntimeError,'base isolada'):integridade(Conexao(),{})


if __name__=='__main__':unittest.main()
