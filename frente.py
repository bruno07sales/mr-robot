"""Análise léxica e descendente recursiva, sem geradores de analisadores."""
import re
from dataclasses import dataclass, field

@dataclass(frozen=True)
class Token:
    tipo: str
    texto: str
    linha: int
    coluna: int

    def local(self):
        return f"{self.linha}:{self.coluna}"

@dataclass
class No:
    op: str
    token: Token
    filhos: list = field(default_factory=list)
    dado: object = None
    tipo: str = ""
    endereco: int = -1

class Erros(Exception):
    def __init__(self, fase, mensagens):
        self.fase, self.mensagens = fase, mensagens
        super().__init__("\n".join(f"{fase} {msg}" for msg in mensagens))

MEMBROS = {"braco_direito": (0, 180), "braco_esquerdo": (0, 180), "cabeca": (-90, 90)}
SENSORES = {"distancia", "posicao_x", "posicao_y"}
SIMPLES = {"andar", "recuar", "girar", "mostrar", "falar"}
PALAVRAS = set("""var const se senao repetir sensor articular parar treinar por
avaliar executar navegacao verdadeiro falso e ou nao""".split()) | SIMPLES | SENSORES | MEMBROS.keys()
PADRAO = re.compile(
    r'(?P<ESP>[ \t\r]+)|(?P<COM>//[^\n]*)|(?P<TEXTO>"[^"\n]*")|(?P<NUM>[0-9]+)'
    r'|(?P<ID>[A-Za-z_][A-Za-z0-9_]*)|(?P<OP>==|!=|<=|>=|[=+*%<>-])'
    r'|(?P<SIM>[;(){}])|(?P<ERRO>.)'
)

def analisar_lexico(fonte):
    tokens, erros = [], []
    linhas = fonte.split("\n")
    for numero, linha in enumerate(linhas, 1):
        for m in PADRAO.finditer(linha):
            tipo, texto, col = m.lastgroup, m.group(), m.start() + 1
            if tipo in ("ESP", "COM"):
                continue
            if tipo == "ERRO":
                msg = "texto sem aspas finais" if texto == '"' else f"caractere inválido {texto!r}"
                erros.append(f"{numero}:{col}  {msg}")
                if texto == '"':
                    break
            elif tipo == "NUM" and len(texto) > 100:
                erros.append(f"{numero}:{col}  inteiro com mais de 100 algarismos")
            else:
                if tipo == "ID" and texto in PALAVRAS:
                    tipo = "PR"
                tokens.append(Token(tipo, texto, numero, col))
    if erros:
        raise Erros("Léxico", erros)
    tokens.append(Token("FIM", "", len(linhas), len(linhas[-1])+1))
    return tokens

class FalhaSintaxe(Exception):
    pass

# Do mais fraco ao mais forte. O próximo nível é chamado para o operando.
NIVEIS = ({"ou"}, {"e"}, {"==", "!=", ">", "<", ">=", "<="}, {"+", "-"}, {"*", "%"})

class Parser:
    def __init__(self, tokens):
        self.tokens, self.i, self.erros = tokens, 0, []

    @property
    def atual(self):
        return self.tokens[self.i]

    def ler(self):
        t = self.atual
        if t.tipo != "FIM":
            self.i += 1
        return t

    def falhar(self, esperado):
        t = self.atual
        achou = repr(t.texto) if t.texto else "fim do arquivo"
        self.erros.append(f"{t.local()}  esperado {esperado}, encontrado {achou}")
        raise FalhaSintaxe

    def exigir(self, palavra):
        if self.atual.texto != palavra:
            self.falhar(repr(palavra))
        return self.ler()

    def programa(self):
        t = self.atual
        raiz = No("programa", t, self.sequencia(False))
        if self.erros:
            raise Erros("Sintático", self.erros)
        return raiz

    def sequencia(self, interna):
        itens = []
        while self.atual.tipo != "FIM" and not (interna and self.atual.texto == "}"):
            try:
                itens.append(self.comando())
            except FalhaSintaxe:
                while self.atual.tipo != "FIM" and self.atual.texto not in {";", "}"}:
                    self.ler()
                if self.atual.texto == ";" or not interna:
                    self.ler()
        return itens

    def bloco(self):
        t = self.exigir("{")
        itens = self.sequencia(True)
        self.exigir("}")
        return No("bloco", t, itens)

    def comando(self):
        t = self.atual
        op = t.texto
        if op in {"se", "repetir"}:
            self.ler()
            filhos = [self.expressao(), self.bloco()]
            if op == "se" and self.atual.texto == "senao":
                self.ler()
                filhos.append(self.bloco())
            return No(op, t, filhos)
        if op in {"var", "const"} or t.tipo == "ID":
            if t.tipo != "ID":
                self.ler()
            else:
                op = "atribuir"
            if self.atual.tipo != "ID":
                self.falhar("identificador")
            nome = self.ler()
            self.exigir("=")
            no = No(op, nome, [self.expressao()], nome.texto)
        elif op in SIMPLES:
            self.ler()
            no = No(op, t, [self.expressao()])
        elif op == "articular":
            self.ler()
            if self.atual.texto not in MEMBROS:
                self.falhar("membro do humanoide")
            membro = self.ler()
            no = No(op, t, [self.expressao()], membro.texto)
        elif op in {"treinar", "avaliar", "executar"}:
            self.ler()
            self.exigir("navegacao")
            no = No(op, t)
            if op == "treinar":
                self.exigir("por")
                no.filhos.append(self.expressao())
        elif op == "parar":
            no = No(op, self.ler())
        else:
            self.falhar("instrução")
        self.exigir(";")
        return no

    def expressao(self, nivel=0):
        if nivel == len(NIVEIS):
            return self.unaria()
        esq = self.expressao(nivel + 1)
        while self.atual.texto in NIVEIS[nivel]:
            op = self.ler()
            dir_ = self.expressao(nivel + 1)
            esq = No(op.texto, op, [esq, dir_])
            if nivel == 2:  # uma comparação por vez
                break
        return esq

    def unaria(self):
        t = self.atual
        if t.texto in {"-", "nao"}:
            self.ler()
            return No("neg" if t.texto == "-" else "nao", t, [self.unaria()])
        if t.texto == "(":
            self.ler()
            e = self.expressao()
            self.exigir(")")
            return e
        if t.texto == "sensor":
            self.ler()
            if self.atual.texto not in SENSORES:
                self.falhar("nome de sensor")
            return No("sensor", t, dado=self.ler().texto)
        if t.tipo == "ID":
            return No("id", self.ler(), dado=t.texto)
        if t.tipo == "NUM":
            valor = int(t.texto)
        elif t.tipo == "TEXTO":
            valor = t.texto[1:-1]
        elif t.texto in {"verdadeiro", "falso"}:
            valor = t.texto == "verdadeiro"
        else:
            self.falhar("expressão")
        return No("literal", self.ler(), dado=valor)
