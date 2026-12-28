"""Contrato do controle por setas com o compilador e a VM reais."""
import json
import threading
import unittest
from http.client import HTTPConnection
from http.server import HTTPServer
from controle import controlar
from servidor import Servidor


class ControleManual(unittest.TestCase):
    def test_inicio(self):
        result = controlar('inicio')
        self.assertEqual(result['final']['pos'], [0, 0])
        self.assertEqual(result['final']['rumo'], 0)
        self.assertEqual(result['final']['sensores']['distancia'], 4)

    def test_quatro_direcoes(self):
        for tecla, pos, rumo in [('ArrowRight', [3, 1], 0), ('ArrowUp', [2, 2], 1),
                                  ('ArrowLeft', [1, 1], 2), ('ArrowDown', [2, 0], 3)]:
            with self.subTest(tecla=tecla):
                result = controlar(tecla, {'pos': [2, 1], 'rumo': 0})
                self.assertIsNone(result['erro'])
                self.assertEqual(result['final']['pos'], pos)
                self.assertEqual(result['final']['rumo'], rumo)
                self.assertTrue(any(e['tipo'] == 'movimento' for e in result['eventos']))

    def test_parede_e_bordas(self):
        for tecla, pos in [('ArrowRight', [3, 0]), ('ArrowLeft', [0, 0]),
                           ('ArrowDown', [0, 0]), ('ArrowUp', [0, 2])]:
            with self.subTest(tecla=tecla, pos=pos):
                result = controlar(tecla, {'pos': pos, 'rumo': 0})
                self.assertEqual(result['final']['pos'], pos)
                self.assertEqual(result['erro']['fase'], 'Execução')
                self.assertEqual(result['eventos'][-1]['tipo'], 'erro')
                self.assertFalse(any(e['tipo'] == 'movimento' for e in result['eventos']))

    def test_continuar_apos_bloqueio(self):
        blocked = controlar('ArrowLeft', controlar('inicio')['final'])
        result = controlar('ArrowUp', blocked['final'])
        self.assertIsNone(result['erro'])
        self.assertEqual(result['final']['pos'], [0, 1])

    def test_chegar_a_meta(self):
        estado = controlar('inicio')['final']
        for tecla in ['ArrowUp'] * 2 + ['ArrowRight'] * 5 + ['ArrowDown'] * 2:
            result = controlar(tecla, estado)
            self.assertIsNone(result['erro'])
            estado = result['final']
        self.assertEqual(estado['pos'], [5, 0])

    def test_preservar_articulacoes(self):
        angulos = dict(braco_direito=90, braco_esquerdo=45, cabeca=-30)
        result = controlar('ArrowRight', dict(pos=[0, 0], rumo=0, angulos=angulos))
        self.assertEqual(result['final']['angulos'], angulos)

    def test_rejeitar_estado_invalido(self):
        for estado in [None, {}, {'pos': [4, 0], 'rumo': 0}, {'pos': [0, 0], 'rumo': 4},
                       {'pos': [True, 0], 'rumo': 0}, {'pos': [0, 0], 'rumo': False},
                       {'pos': [0, 0], 'rumo': 0, 'angulos': {'cabeca': 200}}]:
            with self.subTest(estado=estado), self.assertRaises(ValueError):
                controlar('ArrowRight', estado)
        with self.assertRaises(ValueError):
            controlar('x', {'pos': [0, 0], 'rumo': 0})

    def test_movimentos_relativos_e_giros(self):
        estado = controlar('ArrowUp', controlar('inicio')['final'])['final']
        estado = controlar('avancar', estado)['final']
        self.assertEqual(estado['pos'], [0, 2])
        estado = controlar('recuar', estado)['final']
        self.assertEqual(estado['pos'], [0, 1])
        estado = controlar('girar_direita', estado)['final']
        self.assertEqual((estado['pos'], estado['rumo']), ([0, 1], 0))
        estado = controlar('girar_esquerda', estado)['final']
        self.assertEqual((estado['pos'], estado['rumo']), ([0, 1], 1))

    def test_poses_e_limites(self):
        estado = controlar('inicio')['final']
        for membro, angulo in [('braco_direito', 180), ('braco_esquerdo', 90), ('cabeca', -90)]:
            estado = controlar(membro, estado, angulo)['final']
            self.assertEqual(estado['angulos'][membro], angulo)
        for membro, angulo in [('braco_direito', -1), ('braco_esquerdo', 181), ('cabeca', 91), ('cabeca', True)]:
            with self.subTest(membro=membro, angulo=angulo), self.assertRaises(ValueError):
                controlar(membro, estado, angulo)
        estado = controlar('repouso', estado)['final']
        self.assertEqual(set(estado['angulos'].values()), {0})
        self.assertEqual(estado['pos'], [0, 0])

    def test_cumprimento_e_fala(self):
        result = controlar('cumprimentar', controlar('inicio')['final'])
        self.assertEqual(result['final']['angulos']['braco_direito'], 90)
        self.assertEqual(result['final']['saida'], ['Olá!'])
        result = controlar('falar', result['final'], 'Bom dia!')
        self.assertEqual(result['final']['saida'], ['Olá!', 'Bom dia!'])
        for texto in ['', 'x' * 161, 'oi\nandar 1;', '"; andar 1; falar "']:
            with self.subTest(texto=texto), self.assertRaises(ValueError):
                controlar('falar', result['final'], texto)

    def test_leitura_sensores(self):
        estado = controlar('ArrowRight', controlar('inicio')['final'])['final']
        result = controlar('sensores', estado)
        self.assertEqual(result['final']['pos'], [1, 0])
        self.assertEqual(result['final']['saida'], ['3', '1', '0'])

    def test_endpoint_http(self):
        server = HTTPServer(('127.0.0.1', 0), Servidor)
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        conn = HTTPConnection('127.0.0.1', server.server_port)
        try:
            for payload, status in [({'tecla': 'inicio'}, 200),
                                    ({'tecla': 'ArrowRight', 'estado': {'pos': [0, 0], 'rumo': 0}}, 200),
                                    ({'tecla': 'invalida'}, 400), ([], 400)]:
                conn.request('POST', '/api/controle', json.dumps(payload), {'Content-Type': 'application/json'})
                response = conn.getresponse()
                result = json.loads(response.read())
                self.assertEqual(response.status, status)
                if payload == {'tecla': 'inicio'}:
                    self.assertEqual(result['final']['pos'], [0, 0])
        finally:
            conn.close()
            server.shutdown()
            server.server_close()
            worker.join()


if __name__ == '__main__':
    unittest.main()
