"""Testes dos programas e das decisões de projeto. Executar a partir da raiz."""
from pathlib import Path
import unittest
from xml.etree.ElementTree import fromstring
from tempfile import TemporaryDirectory
from compilador import compilar, Erros, analisar_lexico
from maquina import Maquina
from ambiente import Navegacao, INICIO, META, PARTIDAS, menor_caminho
from main import descrever
from painel import gravar
from experimento import medir

RAIZ = Path(__file__).resolve().parents[1]

def ler(caso):
    pasta = "validos" if caso[0] == "V" else "invalidos"
    return (RAIZ / "exemplos" / pasta / f"{caso}.robot").read_text(encoding="utf-8")

def simular(fonte, otimizar=True):
    return Maquina().rodar(compilar(fonte, otimizar)[3])

class Programas(unittest.TestCase):
    def test_V01_prioridade_e_simulacao(self):
        vm = simular(ler("V01"))
        self.assertEqual((vm.pos, vm.rumo, vm.angulos["braco_direito"], vm.saida), ((3,0),0,90,["3"]))

    def test_V02_contador(self):
        vm = simular(ler("V02"))
        self.assertEqual((vm.pos, vm.saida), ((2,0),["2"]))

    def test_V03_navegacao(self):
        vm = simular(ler("V03"))
        self.assertEqual(vm.avaliacoes, [(0,0,0,300,273),(300,15,15,84,0)])
        self.assertEqual((vm.pos, len(vm.rota)-1), (META,9))

    def test_V04_alternativa(self):
        vm = simular(ler("V04"))
        self.assertEqual((vm.pos,vm.rumo), (INICIO,1))

    def test_V05_sombreamento(self):
        self.assertEqual(simular(ler("V05")).saida, ["7","2"])

    def test_V06_fala_e_cabeca(self):
        vm = simular(ler("V06"))
        self.assertEqual((vm.angulos["cabeca"],vm.saida), (-45,["Olá"]))

    def confere(self, caso, fase, posicao, texto):
        with self.assertRaises(Erros) as cm:
            simular(ler(caso))
        self.assertEqual(cm.exception.fase, fase)
        self.assertTrue(cm.exception.mensagens[0].startswith(posicao+" "))
        self.assertIn(texto,str(cm.exception))

    def test_I01_caractere(self):
        self.confere("I01", "Léxico", "1:7", "inválido")

    def test_I02_ponto_e_virgula(self):
        self.confere("I02", "Sintático", "1:8", "esperado ';'")

    def test_I03_nome(self):
        self.confere("I03", "Semântico", "1:7", "não declarado")

    def test_I04_redeclaracao(self):
        self.confere("I04", "Semântico", "1:16", "repetido")

    def test_I05_tipo(self):
        self.confere("I05", "Semântico", "1:7", "exige inteiro")

    def test_I06_angulo(self):
        self.confere("I06", "Semântico", "1:18", "fora de")

    def test_I07_barreira(self):
        self.confere("I07", "Execução", "1:1", "bloqueado")

    def test_I08_escopo(self):
        self.confere("I08", "Semântico", "1:34", "não declarado")

    def test_I09_constante(self):
        self.confere("I09", "Semântico", "1:14", "imutável")

class Verificacoes(unittest.TestCase):
    def test_otimizacao(self):
        fonte=ler("V01")
        self.assertEqual([len(compilar(fonte, flag)[-1]) for flag in (False,True)], [20,16])
        for arquivo in sorted((RAIZ / "exemplos" / "validos").glob("*.robot")):
            with self.subTest(caso=arquivo.stem):
                a,b=[simular(ler(arquivo.stem),flag) for flag in (False,True)]
                for attr in ("pos","rumo","rota","angulos","saida","memoria","avaliacoes","pilha"):
                    self.assertEqual(getattr(a,attr),getattr(b,attr))

    def test_escopo_e_erro_coletado(self):
        for fonte in ['@ #', 'andar ; falar ;', 'mostrar a; andar "oi";']:
            with self.subTest(fonte=fonte):
                with self.assertRaises(Erros) as cm:
                    compilar(fonte)
                self.assertEqual(len(cm.exception.mensagens),2)

    def test_comentarios_e_posicao(self):
        nomes=analisar_lexico('// oi\n  var varal = 12;')
        self.assertEqual((nomes[1].tipo,nomes[1].local()), ("ID","2:7"))

    def test_bloqueio_atomico(self):
        vm=Maquina()
        with self.assertRaises(Erros):
            vm.rodar(compilar("andar 4;")[-1])
        self.assertEqual(vm.rota, [INICIO])

    def test_angulo_dinamico(self):
        with self.assertRaisesRegex(Erros,"Execução 1:14"):
            simular("var a = 181; articular braco_esquerdo a;")

    def test_precedencia(self):
        s='mostrar (1 + 1)*2; mostrar nao falso e 7 % 3 == 1 ou falso;'
        self.assertEqual(simular(s).saida, ["4","verdadeiro"])

    def test_lacos(self):
        s='var n = 0; repetir 2 { repetir 3 { n = n+1; } } repetir 0 { falar "x"; } mostrar n;'
        self.assertEqual(simular(s).saida,["6"])

    def test_fim(self):
        self.assertEqual(simular("andar 1; girar -90; recuar 1; parar; andar 1;").pos,(1,1))

    def test_avaliacao_congelada(self):
        m=Navegacao(42)
        m.treinar(50)
        q={k:tuple(v) for k,v in m.q.items()}
        estado=m.rng.getstate()
        m.avaliar()
        self.assertEqual((q,estado),({k:tuple(v) for k,v in m.q.items()},m.rng.getstate()))

    def test_todas_as_partidas(self):
        self.assertEqual((len(PARTIDAS),sum(map(menor_caminho,PARTIDAS))), (15,84))
        self.assertEqual(list(medir())[-1],(300,450,450,2520,0))

    def test_arquivos_vetoriais(self):
        with TemporaryDirectory() as d:
            fonte=ler("V01")
            partes=compilar(fonte)
            vm=Maquina().rodar(partes[-1])
            gravar(Path(d)/"saida.html","V01.robot",fonte,descrever(*partes,vm),vm,Path(d))
            arquivos=list(Path(d).glob("*.svg"))
            self.assertEqual(len(arquivos),7)
            for f in arquivos:
                self.assertTrue(fromstring(f.read_text(encoding="utf-8")).tag.endswith('svg'))

if __name__=="__main__":
    unittest.main()
