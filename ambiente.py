"""Cenário discreto, transições e Q-learning tabular para o Mr. Robot."""
from collections import deque
from random import Random

LARGURA, ALTURA = 6, 3
INICIO, META = (0, 0), (5, 0)
PAREDES = {(4, 0), (4, 1)}
VETORES = ((1, 0), (0, 1), (-1, 0), (0, -1))
RUMOS = ("leste", "norte", "oeste", "sul")
LIVRES = {(x, y) for x in range(LARGURA) for y in range(ALTURA)} - PAREDES
PARTIDAS = sorted(LIVRES - {META})
ACOES = range(4)
LIMITE, ALFA, GAMA, EPSILON = 20, 0.4, 0.9, 0.2

def proximo(s, a):
    x, y = s
    dx, dy = VETORES[a]
    return x + dx, y + dy

def distancia(s, a):
    """Distância até a primeira célula inacessível, incluindo a borda."""
    d = 1
    while (s := proximo(s, a)) in LIVRES:
        d += 1
    return d

def transicao(s, a):
    destino = proximo(s, a)
    if destino not in LIVRES:
        return s, -5
    return destino, 20 if destino == META else -1

def menor_caminho(inicio):
    """Busca em largura independente da tabela Q. Só serve à avaliação."""
    fila = deque([(inicio, 0)])
    vistos = {inicio}
    while fila:
        s, d = fila.popleft()
        if s == META:
            return d
        for a in ACOES:
            novo = proximo(s, a)
            if novo in LIVRES and novo not in vistos:
                vistos.add(novo)
                fila.append((novo, d + 1))
    raise ValueError("meta inacessível")

class Navegacao:
    def __init__(self, semente=42):
        self.rng = Random(semente)
        self.q = {s: [0.] * 4 for s in LIVRES}
        self.episodios = 0

    def melhor(self, s):
        # Empates seguem leste, norte, oeste e sul, nesta ordem.
        return max(ACOES, key=self.q[s].__getitem__)

    def treinar(self, quantidade, observar=None):
        for _ in range(quantidade):
            s = self.rng.choice(PARTIDAS)
            movimentos = []
            for _ in range(LIMITE):
                a = self.rng.randrange(4) if self.rng.random() < EPSILON else self.melhor(s)
                novo, r = transicao(s, a)
                if observar:
                    movimentos.append(dict(anterior=list(s), pos=list(novo), acao=a, recompensa=r, bloqueado=novo == s))
                futuro = 0 if novo == META else max(self.q[novo])
                self.q[s][a] += ALFA * (r + GAMA * futuro - self.q[s][a])
                s = novo
                if s == META:
                    break
            self.episodios += 1
            if observar:
                observar(self.episodios, movimentos)

    def rota(self, s):
        """Sem exploração ou aprendizagem. Conta uma tentativa bloqueada como passo."""
        caminho = [s]
        for _ in range(LIMITE):
            if s == META:
                break
            s, _ = transicao(s, self.melhor(s))
            caminho.append(s)
        return caminho

    def avaliar(self):
        rotas = [self.rota(s) for s in PARTIDAS]
        sucessos = sum(r[-1] == META for r in rotas)
        otimas = sum(r[-1] == META and len(r)-1 == menor_caminho(r[0]) for r in rotas)
        passos = sum(len(r)-1 for r in rotas)
        bloqueios = sum(s == t for r in rotas for s, t in zip(r, r[1:]))
        return sucessos, otimas, passos, bloqueios
