"""Reproduz o experimento do relatório em 30 sementes e 15 partidas."""
from ambiente import Navegacao, PARTIDAS

def medir():
    modelos = [Navegacao(semente) for semente in range(30)]
    for ep in (0, 10, 20, 50, 100, 300):
        resultados = []
        for m in modelos:
            m.treinar(ep - m.episodios)
            resultados.append(m.avaliar())
        yield (ep, *map(sum, zip(*resultados)))

if __name__ == "__main__":
    print(f"Avaliações por etapa: {len(PARTIDAS)*30}")
    print("Episódios   Sucessos   Mínimas   Ações   Bloqueios")
    for ep, s, o, a, b in medir():
        print(f"{ep:9d}   {s:8d}   {o:7d}   {a:5d}   {b:9d}")
