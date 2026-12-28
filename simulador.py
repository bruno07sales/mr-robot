"""Contrato JSON entre o compilador Python e a reprodução gráfica."""
import json
from pathlib import Path
from compilador import compilar, Erros
from maquina import Maquina
from ambiente import LARGURA, ALTURA, PAREDES, INICIO, META, RUMOS

RAIZ = Path(__file__).resolve().parent

def exemplos():
    return {p.name: p.read_text(encoding="utf-8-sig") for p in sorted((RAIZ / "exemplos/validos").glob("*.robot"))}

def executar(fonte, nome="programa.robot", semente=42, otimizar=True, compilado=None, maquina=None):
    # Importação tardia mantém a CLI e o gerador HTML independentes.
    from main import descrever
    dados = dict(nome=nome, fonte=fonte, semente=semente, exemplos=exemplos(), eventos=[], paineis={},
        ambiente=dict(largura=LARGURA, altura=ALTURA, paredes=sorted(PAREDES), inicio=INICIO, meta=META, rumos=RUMOS))
    try:
        tokens, raiz, simbolos, codigo = compilado or compilar(fonte, otimizar)
    except (Erros, RecursionError) as erro:
        dados['erro'] = diagnostico(erro)
        return dados
    vm = maquina or Maquina(semente)
    try:
        if maquina is None:
            vm.rodar(codigo)
    except Erros as erro:
        dados['erro'] = diagnostico(erro)
    dados.update(eventos=vm.eventos, simbolos=[dict(nome=s.nome, endereco=s.endereco, bloco=s.bloco, tipo=s.tipo) for s in simbolos],
        paineis=dict(descrever(tokens, raiz, simbolos, codigo, vm)), final=vm.estado())
    linhas = fonte.splitlines()
    for e in vm.eventos:
        n = e['linha']
        e['comando'] = linhas[n-1].strip() if n and n <= len(linhas) else ''
    return dados

def diagnostico(erro):
    import re
    mensagens = getattr(erro, 'mensagens', ['Programa excedeu a profundidade suportada.'])
    m = re.match(r'(\d+):(\d+)', mensagens[0])
    return dict(fase=getattr(erro, 'fase', 'Sintático'), mensagens=mensagens,
                linha=int(m[1]) if m else None, coluna=int(m[2]) if m else None)

def pagina(dados=None):
    template = (RAIZ / 'web/index.html').read_text(encoding='utf-8')
    payload = json.dumps(dados, ensure_ascii=True).replace('<', '\\u003c')
    return template.replace('/*ESTILO*/', (RAIZ / 'web/style.css').read_text(encoding='utf-8')).replace(
        '/*DADOS*/null', payload).replace('/*SCRIPT*/', (RAIZ / 'web/app.js').read_text(encoding='utf-8'))

def exportar(destino, fonte, nome='programa.robot', semente=42):
    Path(destino).write_text(pagina(executar(fonte, nome, semente)), encoding='utf-8')
