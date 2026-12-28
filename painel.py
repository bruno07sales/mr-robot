"""Relatório de execução autônomo. Abra o arquivo HTML no navegador."""
from html import escape
from math import radians, sin, cos
from ambiente import META, LARGURA, ALTURA, PAREDES

def mapa(vm):
    def xy(p):
        return 56 + p[0]*54, 162 - p[1]*54
    def lista(caminho):
        return " ".join("%s,%s" % xy(p) for p in caminho)
    pecas = ['<svg viewBox="0 0 680 236" role="img" aria-label="Percurso no mapa e pose final de frente">',
        '<defs><pattern id="h" width="6" height="6" patternUnits="userSpaceOnUse">'
        '<path d="M0 6L6 0M-3 3L3 -3M3 9L9 3" stroke="#525a60" stroke-width="1.2"/></pattern></defs>',
        '<g font-family="Liberation Sans, Arial, sans-serif" fill="#15191c" font-size="16">',
        '<path d="M378 10V225" stroke="#bdc2c5"/>']
    for i in range(LARGURA):
        for j in range(ALTURA):
            x, y = xy((i, j))
            cor = 'url(#h)' if (i,j) in PAREDES else '#fff'
            pecas.append(f'<rect x="{x-27}" y="{y-27}" width="54" height="54" stroke="#979da2" fill="{cor}"/>')
            if not j:
                pecas.append(f'<text x="{x}" y="209" text-anchor="middle">{i}</text>')
            if not i:
                pecas.append(f'<text x="13" y="{y+5}" text-anchor="middle">{j}</text>')
    pecas.append('<text x="13" y="18" text-anchor="middle" font-style="italic">y</text>'
                 '<text x="352" y="209" font-style="italic">x</text>')
    x,y=xy(META)
    pecas.append(f'<text x="{x}" y="{y+22 if vm.pos == META else y+5}" font-size="15" text-anchor="middle">Meta</text>')
    x,y=xy(vm.pos)
    pecas.append(f'<polyline points="{lista(vm.rota)}" stroke="#172127" stroke-width="4" stroke-linejoin="round" fill="none"/>')
    x0,y0=xy(vm.rota[0])
    pecas.append(f'<circle cx="{x0}" cy="{y0}" r="7" fill="white" stroke="#152029" stroke-width="3"/>')
    pecas.append(f'<circle cx="{x}" cy="{y}" r="8" fill="#152029" stroke="white" stroke-width="2"/>')
    pecas.append('<g transform="translate(532,0)" stroke="#22292d" stroke-linecap="round" stroke-linejoin="round">')
    for lado, membro in ((-1,"braco_direito"), (1,"braco_esquerdo")):
        a=vm.angulos[membro]
        pecas.append(f'<g transform="translate({lado*28},68) rotate({-lado*a})">'
                    '<path d="M0 2V64" stroke-width="14"/><path d="M0 6V27M0 38V58" stroke="#eef0f1" stroke-width="10"/>'
                    '<circle cx="0" cy="33" r="6" fill="#656d72"/>'
                    '<rect x="-7" y="61" width="14" height="17" rx="5" fill="#d1d5d7" stroke-width="2"/></g>')
        pecas.append(f'<g transform="translate({lado*13},0)">'
                     '<path d="M0 115V189" stroke-width="19"/><path d="M0 126V149M0 162V186" stroke="#e8ebec" stroke-width="14"/>'
                     '<circle cx="0" cy="155" r="7" fill="#61696d"/>'
                     '<rect x="-11" y="186" width="22" height="10" rx="3" fill="#313a3e"/></g>')
    pecas.append('<rect x="-8" y="42" width="16" height="19" fill="#434c51"/>'
                 '<path d="M-24 56H24L20 98L17 117H-17L-20 98Z" fill="#f1f3f4" stroke-width="2.5"/>'
                 '<path d="M-19 95H19M-18 100H18M-16 105H16" stroke-width="2"/>'
                 '<circle cx="-28" cy="68" r="8" fill="white" stroke-width="3"/>'
                 '<circle cx="28" cy="68" r="8" fill="white" stroke-width="3"/>'
                 '<rect x="-13" y="68" width="26" height="13" rx="3" fill="#495257"/>'
                 f'<g transform="rotate({-vm.angulos["cabeca"]} 0 34)">'
                 '<rect x="-22" y="11" width="44" height="37" rx="11" fill="#e3e6e7" stroke-width="2"/>'
                 '<rect x="-17" y="20" width="34" height="17" rx="7" fill="#22292d"/>'
                 '<circle cx="-8" cy="28" r="3" fill="white"/><circle cx="8" cy="28" r="3" fill="white"/></g></g>')
    pecas.append(f'<text x="532" y="223" text-anchor="middle">Braço direito a {vm.angulos["braco_direito"]}°</text></g></svg>')
    return "".join(pecas)

def quadro(nome, titulo, colunas, largura=720):
    """A própria saída gráfica do programa, em SVG vetorial autônomo."""
    n = max(map(len, colunas))
    altura = 60 + n*22
    partes = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {largura} {altura}" role="img" aria-label="{escape(titulo)}">',
              f'<rect width="{largura}" height="{altura}" fill="white"/>',
              f'<rect width="{largura}" height="38" fill="#edf0f1"/>',
              f'<path d="M0 38H{largura}" stroke="#b5bcbe"/>',
              f'<rect x="0.7" y="0.7" width="{largura-1.4}" height="{altura-1.4}" fill="none" stroke="#a7adaf" stroke-width="1.4"/>',
              '<g font-family="Liberation Sans, Arial, sans-serif" fill="#171a1c" font-size="18">',
              f'<text x="17" y="25" font-weight="bold">{escape(titulo)}</text>',
              f'<text x="{largura-17}" y="25" text-anchor="end">{escape(nome)}</text></g>']
    for c, linhas in enumerate(colunas):
        x = int(c * largura / len(colunas))
        if c:
            partes.append(f'<path d="M{x} 49V{altura-11}" stroke="#c4c8cc"/>')
        partes.append('<g font-family="DejaVu Sans Mono, Consolas, monospace" font-size="17" fill="#151a1d" xml:space="preserve">')
        for i, linha in enumerate(linhas):
            partes.append(f'<text x="{x+17}" y="{64+i*22}">{escape(linha)}</text>')
        partes.append('</g>')
    return ''.join(partes)+'</svg>'

def gravar(destino, nome, fonte, partes, vm, paineis=None):
    import textwrap
    def envolver(linhas):
        return [t for l in linhas for t in (textwrap.wrap(l, width=65, replace_whitespace=False, drop_whitespace=False) or [''])]
    def inserir(chave, svg):
        if paineis:
            paineis.mkdir(parents=True,exist_ok=True)
            (paineis / (chave + ".svg")).write_text(svg,encoding="utf-8")
        blocos.append(f'<section id="{chave}">{svg}</section>')
    blocos = []
    inserir("fonte",quadro(nome, "Programa", [envolver(fonte.splitlines())]))
    for chave, (titulo, linhas) in zip(('tokens','ast','simbolos','bytecode','vm'), partes):
        if chave == 'bytecode' and all(len(l) <= 29 for l in linhas):
            k=(len(linhas)+1)//2
            inserir(chave,quadro(nome, titulo, [linhas[:k],linhas[k:]]))
        else:
            inserir(chave,quadro(nome, titulo, [envolver(linhas)]))
    inserir('mapa',mapa(vm).replace('<svg ', '<svg xmlns="http://www.w3.org/2000/svg" ',1))
    if destino:
        destino.write_text('<!doctype html><html lang="pt-BR"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>Mr. Robot | {escape(nome)}</title>'
            '<style>body{margin:25px auto;max-width:800px;padding:0 12px;font:16px Arial;color:#171b1e}'
            'section{margin:18px 0;break-inside:avoid}svg{width:100%;display:block}</style>'
            '<h1>Mr. Robot</h1>' + ''.join(blocos) + '</html>',encoding="utf-8")

        # Mantém os sete SVGs e acrescenta a reprodução interativa offline.
        from simulador import pagina, executar
        from compilador import compilar
        # Usa os eventos da execução original, incluindo a opção da CLI.
        dados = executar(fonte, nome, vm.semente, maquina=vm)
        dados['paineis'] = dict(partes)
        destino.write_text(pagina(dados), encoding="utf-8")
