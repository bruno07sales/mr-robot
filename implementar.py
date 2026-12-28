from pathlib import Path
p=Path('maquina.py')
s=p.read_text(encoding='utf-8')
s=s.replace('from ambiente import', 'from copy import deepcopy\nfrom ambiente import',1)
s=s.replace('def __init__(self, semente=42):','def __init__(self, semente=42, registrar=True):')
s=s.replace('        self.avaliacoes = []','''        self.avaliacoes = []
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
''')
s=s.replace('        raise Erros("Execução",', '        self.evento("erro", mensagem=mensagem)\n        raise Erros("Execução",')
s=s.replace('        contagens = []\n        while', '        contagens = []\n        self.evento("inicio")\n        pendente = False\n        while')
s=s.replace('            self.instr = codigo[ip]', '''            if pendente:
                self.evento()
            self.ip = ip
            self.instr = codigo[ip]
            pendente = True''')
s=s.replace('            ciclos += 1','            ciclos += 1\n            self.passos = ciclos')
s=s.replace('                break\n            if op == "PUSH":', '                self.evento("fim")\n                pendente = False\n                break\n            if op == "PUSH":',1)
s=s.replace('                self.saida.append(f"Treino', '''                if self.registrar:
                    self.evento("avaliacao", avaliacao=list(self.avaliacoes[-1]),
                        rotas=[list(map(list, self.modelo.rota(p))) for p in PARTIDAS])
                self.saida.append(f"Treino''')
s=s.replace('                    self.rota.append(destino)', '                    self.rota.append(destino)\n                    self.evento("movimento")')
s=s.replace('                        self.rota.append(self.pos)', '                        self.rota.append(self.pos)\n                        self.evento("movimento")')
s=s.replace('                    self.modelo.treinar(v)', '''                    self.modelo.treinar(v, self.evento_treino if self.registrar else None)
                    if self.registrar:
                        self.evento("treinamento", q=[dict(pos=list(p), valores=list(q))
                            for p, q in sorted(self.modelo.q.items())])''')
s=s.replace('        return self\n', '        if pendente:\n            self.evento("fim")\n        return self\n',1)
s=s.replace('    def resumo(self):', '''    def evento_treino(self, episodio, movimentos):
        self.evento("episodio", episodio=episodio, movimentos=movimentos)

    def resumo(self):''')
p.write_text(s,encoding='utf-8')
p=Path('ambiente.py');s=p.read_text(encoding='utf-8').replace('def treinar(self, quantidade):','def treinar(self, quantidade, observar=None):').replace('            s = self.rng.choice(PARTIDAS)','            s = self.rng.choice(PARTIDAS)\n            movimentos = []').replace('                futuro = 0', '                if observar:\n                    movimentos.append(dict(anterior=list(s), pos=list(novo), acao=a, recompensa=r, bloqueado=novo == s))\n                futuro = 0').replace('            self.episodios += 1','            self.episodios += 1\n            if observar:\n                observar(self.episodios, movimentos)');p.write_text(s,encoding='utf-8')
