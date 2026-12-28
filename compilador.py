"""Verificação de tipos, resolução de escopos e geração de bytecode."""
from dataclasses import dataclass
import operator
from frente import MEMBROS, Token, Erros, analisar_lexico, Parser

INTEIRO, LOGICO, TEXTO = "inteiro", "booleano", "texto"
OPERACOES = {
    "+": ("ADD", operator.add), "-": ("SUB", operator.sub),
    "*": ("MUL", operator.mul), "%": ("MOD", operator.mod),
    "neg": ("NEG", operator.neg), "nao": ("NOT", operator.not_),
    ">": ("GT", operator.gt), "<": ("LT", operator.lt),
    ">=": ("GE", operator.ge), "<=": ("LE", operator.le),
    "==": ("EQ", operator.eq), "!=": ("NE", operator.ne),
    "e": ("AND", operator.and_), "ou": ("OR", operator.or_),
}
CALCULO = dict(OPERACOES.values())
COMANDOS = {"andar": "MOVE", "recuar": "BACK", "girar": "TURN", "parar": "STOP",
            "articular": "JOINT", "mostrar": "PRINT", "falar": "SPEAK",
            "treinar": "TRAIN", "avaliar": "EVAL", "executar": "RUN"}

def restricao(op, dado, valor):
    if op in {"andar", "recuar"} and valor < 0:
        return "distância negativa"
    if op == "girar" and valor % 90:
        return "giro deve ser múltiplo de 90"
    if op == "articular":
        lo, hi = MEMBROS[dado]
        if not lo <= valor <= hi:
            return f"{dado} fora de [{lo}, {hi}]"
    if op == "repetir" and not 0 <= valor <= 10000:
        return "repetição fora de [0, 10000]"
    if op == "treinar" and not 1 <= valor <= 10000:
        return "treino fora de [1, 10000]"

@dataclass(frozen=True)
class Simbolo:
    nome: str
    tipo: str
    categoria: str
    bloco: int
    endereco: int
    token: Token

class Semantica:
    def __init__(self):
        self.escopos = [(0, {})]
        self.simbolos, self.erros = [], []
        self.numero_bloco = 0

    def erro(self, no, msg):
        self.erros.append(f"{no.token.local()}  {msg}")

    def buscar(self, no):
        for _, d in reversed(self.escopos):
            if no.dado in d:
                simbolo = d[no.dado]
                no.endereco = simbolo.endereco
                return simbolo
        self.erro(no, f"nome não declarado: {no.dado}")

    def verificar(self, raiz):
        self.visitar(raiz)
        if self.erros:
            raise Erros("Semântico", self.erros)
        return self.simbolos

    def visitar(self, no):
        op = no.op
        if op in {"programa", "bloco"}:
            if op == "bloco":
                self.numero_bloco += 1
                self.escopos.append((self.numero_bloco, {}))
            for filho in no.filhos:
                self.visitar(filho)
            if op == "bloco":
                self.escopos.pop()
            return ""
        tipos = [self.visitar(f) for f in no.filhos]
        tipo = tipos[0] if tipos else ""
        if op == "literal":
            no.tipo = {bool: LOGICO, int: INTEIRO, str: TEXTO}[type(no.dado)]
            no.constante = no.dado
        elif op == "sensor":
            no.tipo = INTEIRO
        elif op == "id":
            simbolo = self.buscar(no)
            no.tipo = simbolo.tipo if simbolo else ""
        elif op in OPERACOES:
            if "" in tipos:
                return ""
            alvo = LOGICO if op in {"e", "ou", "nao"} else INTEIRO
            if op in {"==", "!="}:
                alvo = tipo
            if any(t != alvo for t in tipos):
                self.erro(no, f"operandos incompatíveis em {op}")
                return ""
            no.tipo = INTEIRO if op in {"+", "-", "*", "neg", "%"} else LOGICO
            valores = [getattr(f, "constante", None) for f in no.filhos]
            if op == "%" and valores[-1] == 0:
                self.erro(no, "resto por zero")
            elif None not in valores:
                no.constante = OPERACOES[op][1](*valores)
        elif op in {"var", "const"}:
            nivel, local = self.escopos[-1]
            if no.dado in local:
                self.erro(no, f"nome repetido: {no.dado}")
            else:
                no.endereco = len(self.simbolos)
                s = Simbolo(no.dado, tipo, op, nivel, no.endereco, no.token)
                local[no.dado] = s
                self.simbolos.append(s)
        elif op == "atribuir":
            simbolo = self.buscar(no)
            if simbolo and simbolo.categoria == "const":
                self.erro(no, f"constante imutável: {no.dado}")
            elif simbolo and tipo and simbolo.tipo != tipo:
                self.erro(no, f"atribuição exige {simbolo.tipo}")
        elif op in {"andar", "recuar", "girar", "articular", "repetir", "treinar", "se", "falar"}:
            esperado = {"se": LOGICO, "falar": TEXTO}.get(op, INTEIRO)
            if tipo and tipo != esperado:
                self.erro(no.filhos[0], f"{op} exige {esperado}, recebeu {tipo}")
            elif tipo and hasattr(no.filhos[0], "constante"):
                problema = restricao(op, no.dado, no.filhos[0].constante)
                if problema:
                    self.erro(no.filhos[0], problema)
        return no.tipo

@dataclass
class Instrucao:
    op: str
    arg: object
    token: Token

class Gerador:
    def __init__(self, otimizar=True):
        self.codigo = []
        self.otimizar = otimizar

    def emitir(self, no, op, arg=None):
        self.codigo.append(Instrucao(op, arg, no.token))
        return len(self.codigo) - 1

    def gerar(self, raiz):
        self.visitar(raiz)
        self.emitir(raiz, "HALT")
        return self.codigo

    def visitar(self, no):
        op, filhos = no.op, no.filhos
        if op in {"programa", "bloco"}:
            for f in filhos:
                self.visitar(f)
        elif op == "literal" or (self.otimizar and hasattr(no, "constante")):
            self.emitir(no, "PUSH", no.constante)
        elif op == "sensor":
            self.emitir(no, "SENSOR", no.dado)
        elif op == "id":
            self.emitir(no, "LOAD", no.endereco)
        elif op in {"var", "const", "atribuir"}:
            self.visitar(filhos[0])
            self.emitir(no, "STORE", no.endereco)
        elif op in OPERACOES:
            for f in filhos:
                self.visitar(f)
            self.emitir(no, OPERACOES[op][0])
        elif op == "se":
            self.visitar(filhos[0])
            teste = self.emitir(no, "JZ")
            self.visitar(filhos[1])
            if len(filhos) == 3:
                fim = self.emitir(no, "JMP")
                self.codigo[teste].arg = len(self.codigo)
                self.visitar(filhos[2])
                self.codigo[fim].arg = len(self.codigo)
            else:
                self.codigo[teste].arg = len(self.codigo)
        elif op == "repetir":
            self.visitar(filhos[0])
            inicio = self.emitir(no, "LOOP")
            self.visitar(filhos[1])
            self.emitir(no, "NEXT", inicio + 1)
            self.codigo[inicio].arg = len(self.codigo)
        else:
            for f in filhos:
                self.visitar(f)
            self.emitir(no, COMANDOS[op], no.dado)

def compilar(fonte, otimizar=True):
    tokens = analisar_lexico(fonte)
    raiz = Parser(tokens).programa()
    simbolos = Semantica().verificar(raiz)
    codigo = Gerador(otimizar).gerar(raiz)
    return tokens, raiz, simbolos, codigo
