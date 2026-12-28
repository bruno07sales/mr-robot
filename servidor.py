"""Servidor local sem dependências. Não expõe arquivos do computador."""
import argparse
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from simulador import executar, pagina, exemplos
from controle import controlar

class Servidor(BaseHTTPRequestHandler):
    def responder(self, status, corpo, tipo):
        corpo = corpo.encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', tipo + '; charset=utf-8')
        self.send_header('Content-Length', str(len(corpo)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):
        if self.path == '/':
            self.responder(200, pagina(executar(exemplos()['V01.robot'], 'V01.robot')), 'text/html')
        elif self.path == '/favicon.ico':
            self.responder(204, '', 'image/x-icon')
        else:
            self.responder(404, 'Não encontrado', 'text/plain')

    def do_POST(self):
        # Apenas a página local pode solicitar compilação; sem CORS ou leitura de caminhos.
        if self.path not in {'/api/compilar', '/api/exportar', '/api/controle'}:
            return self.responder(404, 'Não encontrado', 'text/plain')
        if self.headers.get('Origin') not in {None, 'http://' + self.headers.get('Host', '')}:
            return self.responder(403, 'Origem recusada', 'text/plain')
        try:
            tamanho = int(self.headers.get('Content-Length', 0))
            if not 0 < tamanho <= 131072:
                raise ValueError('Fonte limitada a 128 KiB')
            d = json.loads(self.rfile.read(tamanho))
            if not isinstance(d, dict):
                raise ValueError('Solicitação inválida')
            if self.path == '/api/controle':
                dados = controlar(d.get('tecla'), d.get('estado'), d.get('valor'))
                return self.responder(200, json.dumps(dados), 'application/json')
            if not isinstance(d.get('fonte'), str):
                raise ValueError('Fonte ausente')
            dados = executar(d['fonte'], str(d.get('nome', 'programa.robot'))[:200], int(d.get('semente', 42)))
            corpo = pagina(dados) if self.path.endswith('exportar') else json.dumps(dados)
            self.responder(200, corpo, 'text/html' if self.path.endswith('exportar') else 'application/json')
        except (ValueError, TypeError, KeyError) as erro:
            self.responder(400, json.dumps({'mensagem': str(erro)}), 'application/json')

if __name__ == '__main__':
    p = argparse.ArgumentParser(description='Mr. Robot • simulador local')
    p.add_argument('--porta', type=int, default=8000)
    args = p.parse_args()
    print(f'Mr. Robot: http://127.0.0.1:{args.porta}  (Ctrl+C para encerrar)', flush=True)
    HTTPServer(('127.0.0.1', args.porta), Servidor).serve_forever()
