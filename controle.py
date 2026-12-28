"""Controle manual: traduz as setas para comandos compilados pela DSL."""
from ambiente import LIVRES
from compilador import compilar
from frente import MEMBROS, Erros
from maquina import Maquina

DIRECOES = {'ArrowRight': 0, 'ArrowUp': 1, 'ArrowLeft': 2, 'ArrowDown': 3}


ACOES = {
    'avancar': 'andar 1;',
    'recuar': 'recuar 1;',
    'girar_esquerda': 'girar 90;',
    'girar_direita': 'girar -90;',
    'repouso': 'articular braco_direito 0; articular braco_esquerdo 0; articular cabeca 0;',
    'cumprimentar': 'articular braco_direito 90; falar "Olá!";',
    'sensores': 'mostrar sensor distancia; mostrar sensor posicao_x; mostrar sensor posicao_y;',
}


def controlar(tecla, estado=None, valor=None):
    vm = Maquina()
    if tecla == 'inicio':
        vm.evento('inicio')
        return {'eventos': vm.eventos, 'final': vm.estado()}
    if not isinstance(tecla, str) or tecla not in {*DIRECOES, *ACOES, *MEMBROS, 'falar'}:
        raise ValueError('Ação manual inválida')
    if not isinstance(estado, dict):
        raise ValueError('Estado do robô ausente')
    pos, rumo = estado.get('pos'), estado.get('rumo')
    if (not isinstance(pos, list) or len(pos) != 2
            or any(type(v) is not int for v in pos) or tuple(pos) not in LIVRES):
        raise ValueError('Posição inválida')
    if type(rumo) is not int or rumo not in range(4):
        raise ValueError('Direção inválida')
    angulos = estado.get('angulos', dict.fromkeys(MEMBROS, 0))
    if (not isinstance(angulos, dict) or set(angulos) != set(MEMBROS)
            or any(type(angulos[k]) is not int or not lo <= angulos[k] <= hi
                   for k, (lo, hi) in MEMBROS.items())):
        raise ValueError('Ângulos inválidos')
    vm.pos, vm.rumo, vm.angulos = tuple(pos), rumo, dict(angulos)
    saida = estado.get('saida', [])
    if not isinstance(saida, list) or len(saida) > 1000 or any(not isinstance(v, str) or len(v) > 1000 for v in saida):
        raise ValueError('Saída inválida')
    vm.saida = list(saida[-200:])
    vm.rota = [vm.pos]
    if tecla in DIRECOES:
        giro = ((DIRECOES[tecla] - rumo + 2) % 4 - 2) * 90
        fonte = (f'girar {giro};\n' if giro else '') + 'andar 1;'
    elif tecla in ACOES:
        fonte = ACOES[tecla]
    elif tecla in MEMBROS:
        lo, hi = MEMBROS[tecla]
        if type(valor) is not int or not lo <= valor <= hi:
            raise ValueError(f'Ângulo deve ser inteiro entre {lo} e {hi}')
        fonte = f'articular {tecla} {valor};'
    else:
        if (not isinstance(valor, str) or not valor.strip() or len(valor) > 160
                or any(c in valor for c in ('"', '\n', '\r'))):
            raise ValueError('Fala deve ter de 1 a 160 caracteres, sem aspas ou quebras de linha')
        fonte = f'falar "{valor}";'

    try:
        vm.rodar(compilar(fonte)[-1])
        erro = None
    except Erros as exc:
        erro = {'fase': exc.fase, 'mensagens': exc.mensagens}
    for evento in vm.eventos:
        evento['comando'] = fonte
    return {'eventos': vm.eventos, 'final': vm.estado(), 'erro': erro}
