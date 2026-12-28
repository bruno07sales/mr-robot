"""Interface de linha de comando, com visualização HTML opcional."""
import argparse
from pathlib import Path
from compilador import compilar, Erros
from maquina import Maquina

def arvore(no):
    if no.op in {"programa", "bloco"}:
        yield no.op
        for f in no.filhos:
            for linha in arvore(f):
                yield "  " + linha
    elif no.op in {"se", "repetir"}:
        yield f"{no.op} {resumir(no.filhos[0])}"
        for i, bloco in enumerate(no.filhos[1:]):
            for j, linha in enumerate(arvore(bloco)):
                yield "  " + (("senao " if i else "") if not j else "") + linha
    else:
        yield resumir(no)

def resumir(no):
    if no.op in {"literal", "id"}:
        return no.token.texto
    nome = no.op if no.dado is None else f"{no.op} {no.dado}"
    if no.op in {"treinar", "executar", "avaliar"}:
        nome += " navegacao"
    args = " ".join(resumir(f) for f in no.filhos)
    return f"({nome}{' ' if args else ''}{args})"

def descrever(tokens, raiz, simbolos, codigo, vm):
    por_linha = {}
    for t in tokens[:-1]:
        texto = f"{t.tipo}({t.texto})" if t.tipo in {"ID", "NUM", "TEXTO"} else t.texto
        por_linha.setdefault(t.linha, []).append(texto)
    lexico = [f"L{n:<2}  " + " ".join(itens) for n, itens in por_linha.items()]
    simbolos_txt = ["Nome          Tipo       Categoria   Bloco   Índice   Origem"]
    for s in simbolos:
        simbolos_txt.append(f"{s.nome:<13} {s.tipo:<10} {s.categoria:<11} {s.bloco:<7} "
                             f"{s.endereco:<8} {s.token.local()}")
    bytecode = []
    for i, inst in enumerate(codigo):
        arg = inst.arg
        extra = "" if arg is None else f" {arg}"
        bytecode.append(f"{i:02}  {inst.op}{extra}")
    entrada = [("Tokens",lexico), ("Árvore sintática abstrata", list(arvore(raiz))),
               ("Tabela de símbolos",simbolos_txt), ("Bytecode",bytecode),
               ("Máquina virtual",["Saída  " + l for l in vm.saida]+[vm.resumo()])]
    return entrada

def main():
    p = argparse.ArgumentParser(description="Mr. Robot | DSL para um humanoide virtual")
    p.add_argument("arquivo", type=Path)
    p.add_argument("--html", type=Path, help="Grava uma visualização local em HTML")
    p.add_argument("--paineis", type=Path, help="Salva um painel SVG para cada fase")
    p.add_argument("--sem-otimizar", action="store_true")
    p.add_argument("--semente", type=int, default=42)
    p.add_argument("--tokens", action="store_true", help="Lista as posições de cada token")
    args = p.parse_args()
    try:
        fonte = args.arquivo.read_text(encoding="utf-8-sig")
        tokens, raiz, simbolos, codigo = compilar(fonte, not args.sem_otimizar)
        vm = Maquina(args.semente).rodar(codigo)
        partes = descrever(tokens, raiz, simbolos, codigo, vm)
        if args.tokens:
            partes[0] = ("Tokens com posição",[f"{t.local():>7}  {t.tipo:<6}  {t.texto}" for t in tokens])
        for nome, linhas in partes:
            print(f"\n{nome.upper()}")
            print("\n".join(linhas))
        if args.html or args.paineis:
            from painel import gravar
            gravar(args.html, args.arquivo.name, fonte, partes, vm, args.paineis)
    except Erros as erro:
        print(erro)
        return 1
    except (OSError, UnicodeError) as exc:
        print(f"Erro de arquivo: {exc}")
        return 2
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
