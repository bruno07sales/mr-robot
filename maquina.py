"""Máquina de pilha que roda somente instruções emitidas pelo compilador."""
from copy import deepcopy
from ambiente import INICIO, META, RUMOS, distancia, proximo, Navegacao, PARTIDAS
from compilador import CALCULO, COMANDOS, restricao
from frente import Erros, MEMBROS

NOMES = {v: k for k, v in COMANDOS.items()}

class Maquina:
    def __init__(self, semente=42, registrar=True):
        self.pos, self.rumo = INICIO, 0
        self.rota, self.angulos = [INICIO], dict.fromkeys(MEMBROS, 0)
        self.saida, self.memoria, self.pilha = [], {}, []
        self.semente = semente
        self.modelo = Navegacao(semente)
        self.avaliacoes = []
        self.eventos, self.registrar = [], registrar
        self.passos, self.ip = 0, -1
        self._anterior = None

    def estado(self):
        return dict(pos=list(self.pos), rumo=self.rumo, angulos=dict(self.angulos),
                    memoria=dict(self.memoria), pilha=list(self.pilha), saida=list(self.saida),
                    sensores={n: self.ler_sensor(n) for n in ("distancia", "posicao_x", "posicao_y")},
                    passos=self.passos, episodios=self.modelo.episodios)

    def evento(self, tipo="instrucao", **extras):
        if not self.registrar:
            return
        atual = self.estado()
        instr = getattr(self, "instr", None)
        self.eventos.append(dict(indice=len(self.eventos), tipo=tipo, ip=self.ip,
            instrucao=instr.op if instr else "INICIO", argumento=instr.arg if instr else None,
            linha=instr.token.linha if instr else None, coluna=instr.token.coluna if instr else None,
            anterior=deepcopy(self._anterior or atual), estado=atual, **extras))
        self._anterior = atual


    def ler_sensor(self, nome):
        if nome == "distancia":
            return distancia(self.pos, self.rumo)
        return self.pos[0 if nome == "posicao_x" else 1]

    def erro(self, mensagem):
        self.evento("erro", mensagem=mensagem)
        raise Erros("Execução", [f"{self.instr.token.local()}  {mensagem}"])

    def rodar(self, codigo):
        ip, ciclos, treinamento = 0, 0, 0
        contagens = []
        self.evento("inicio")
        pendente = False
        while ip < len(codigo):
            if pendente:
                self.evento()
            self.ip = ip
            self.instr = codigo[ip]
            pendente = True
            op, arg = self.instr.op, self.instr.arg
            ip += 1
            ciclos += 1
            self.passos = ciclos
            if ciclos > 100000:
                self.erro("limite de 100000 instruções excedido")
            if op in {"HALT", "STOP"}:
                self.evento("fim")
                pendente = False
                break
            if op == "PUSH":
                self.pilha.append(arg)
            elif op == "LOAD":
                self.pilha.append(self.memoria[arg])
            elif op == "STORE":
                self.memoria[arg] = self.pilha.pop()
            elif op == "SENSOR":
                self.pilha.append(self.ler_sensor(arg))
            elif op in CALCULO:
                b = self.pilha.pop()
                if op == "MOD" and b == 0:
                    self.erro("resto por zero")
                v = CALCULO[op](b) if op in {"NOT", "NEG"} else CALCULO[op](self.pilha.pop(), b)
                if type(v) is int and v.bit_length() > 12000:
                    self.erro("inteiro excedeu 12000 bits")
                self.pilha.append(v)
            elif op == "JMP":
                ip = arg
            elif op == "JZ":
                if not self.pilha.pop():
                    ip = arg
            elif op == "NEXT":
                contagens[-1] -= 1
                if contagens[-1]:
                    ip = arg
                else:
                    contagens.pop()
            elif op == "EVAL":
                s, o, p, b = self.modelo.avaliar()
                self.avaliacoes.append((self.modelo.episodios, s, o, p, b))
                if self.registrar:
                    self.evento("avaliacao", avaliacao=list(self.avaliacoes[-1]),
                        rotas=[list(map(list, self.modelo.rota(p))) for p in PARTIDAS])
                self.saida.append(f"Treino {self.modelo.episodios} | meta {s}/{len(PARTIDAS)} | mínimas {o} | passos {p} | bloqueios {b}")
            elif op == "RUN":
                if not self.modelo.episodios:
                    self.erro("execute treinar antes de executar navegacao")
                caminho = self.modelo.rota(self.pos)
                if caminho[-1] != META:
                    self.erro("a política não alcançou a meta em 20 ações")
                for destino in caminho[1:]:
                    self.rumo = next(a for a in range(4) if proximo(self.pos, a) == destino)
                    self.pos = destino
                    self.rota.append(destino)
                    self.evento("movimento")
            else:
                v = self.pilha.pop()
                cmd = "repetir" if op == "LOOP" else NOMES[op]
                problema = restricao(cmd, arg, v)
                if problema:
                    self.erro(problema)
                if op == "LOOP":
                    if v:
                        contagens.append(v)
                    else:
                        ip = arg
                elif op in {"MOVE", "BACK"}:
                    a = (self.rumo + (2 if op == "BACK" else 0)) % 4
                    if v >= distancia(self.pos, a):
                        self.erro("trajeto bloqueado")
                    for _ in range(v):
                        self.pos = proximo(self.pos, a)
                        self.rota.append(self.pos)
                        self.evento("movimento")
                elif op == "TURN":
                    self.rumo = (self.rumo + v // 90) % 4
                elif op == "JOINT":
                    self.angulos[arg] = v
                elif op == "TRAIN":
                    treinamento += v
                    if treinamento > 10000:
                        self.erro("limite total de 10000 episódios excedido")
                    self.modelo.treinar(v, self.evento_treino if self.registrar else None)
                    if self.registrar:
                        self.evento("treinamento", q=[dict(pos=list(p), valores=list(q))
                            for p, q in sorted(self.modelo.q.items())])
                elif op in {"PRINT", "SPEAK"}:
                    self.saida.append(str(v) if type(v) is not bool else ("verdadeiro" if v else "falso"))
        if pendente:
            self.evento("fim")
        return self

    def evento_treino(self, episodio, movimentos):
        self.evento("episodio", episodio=episodio, movimentos=movimentos)

    def resumo(self):
        return (f"Posição {self.pos}   Rumo {RUMOS[self.rumo]}   "
                f"Braço direito {self.angulos['braco_direito']}°")
