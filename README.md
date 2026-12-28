# Mr. Robot

Mini compilador para controle e aprendizado de um humanoide virtual, desenvolvido para a disciplina de **Compiladores** do Bacharelado em Engenharia de Software da **Universidade do Distrito Federal Professor Jorge Amaury Maia Nunes (UnDF)**.

**Autores:** Bruno Araújo Sales e Pablo Miranda dos Santos. 

O projeto usa uma linguagem de domínio específico (DSL) com comandos em português. Programas `.robot` passam pelas análises léxica, sintática e semântica, são convertidos em bytecode e executados por uma máquina virtual em Python. O simulador gráfico reproduz os eventos dessa execução e permite acompanhar posições, articulações, sensores e variáveis.

Este README reúne as informações da apresentação *Mr. Robot — Mini compilador para humanoide virtual (1).pdf*, de 25 páginas, e as instruções da implementação atual. A apresentação descreve o protótipo acadêmico; a interface interativa é uma extensão desse código.

## Executar no Windows

É necessário **Python 3.10 ou superior** e um navegador atualizado com suporte a HTML5 Canvas e JavaScript. O projeto usa a biblioteca padrão do Python; não exige instalação de pacotes, Node.js ou serviços externos.

Abra o PowerShell na pasta que contém este README:

```powershell
cd "C:\Users\Usuário\Desktop\Mr. Robot\mr-robot"
python --version
python servidor.py
```

Acesse **http://127.0.0.1:8000** no navegador. A página começa com `V01.robot` compilado e pronto para reprodução. Clique em **Executar** para iniciar a animação. Encerre o servidor com `Ctrl+C` no terminal.

Se o comando `python` não estiver disponível, use o inicializador do Windows:

```powershell
py -3 servidor.py
```

Para usar outra porta:

```powershell
python servidor.py --porta 8080
```

Nesse caso, abra `http://127.0.0.1:8080`. O servidor escuta apenas no endereço local `127.0.0.1`.

## Interface e formas de uso

A interface reúne o editor de código, o simulador, a telemetria do robô e o console com as etapas do compilador.

| Recurso | Uso |
| --- | --- |
| Editor | Editar `.robot`, abrir um arquivo local, salvar o código e selecionar os seis exemplos válidos. |
| Compilar | Enviar o código ao compilador Python e preparar os eventos da execução. |
| Executar, Pausar e Continuar | Controlar a reprodução da execução registrada. |
| Reiniciar | Retornar ao estado inicial da reprodução. |
| Passo e Voltar | Avançar ou retroceder um evento registrado. Uma instrução pode produzir mais de um evento. |
| Velocidade e progresso | Reproduzir em 0,25x, 0,5x, 1x, 2x ou 4x e selecionar uma etapa pela barra. |
| Mapa e Articulações | Alternar entre a navegação no cenário e a pose aproximada do humanoide. |
| Telemetria | Inspecionar posição, direção, distância, ângulos, variáveis e instrução atual. |
| Console | Consultar saída, tokens, AST, tabela de símbolos, bytecode, VM, histórico e erros. |
| Apresentação | Ampliar a cena e o código, simplificando os elementos exibidos. |
| Tema e tela cheia | Alternar a aparência da página e solicitar tela cheia ao navegador. |
| Exportar HTML | Baixar uma reprodução autônoma do programa compilado. |

**Compilação e execução Python ocorrem antes da reprodução visual.** Pausar ou voltar atua sobre os eventos já produzidos; não suspende nem desfaz uma execução Python em andamento. O JavaScript desenha e interpola os estados recebidos, sem implementar novamente a linguagem ou decidir colisões.

### Mover o robô com as setas

Inicie `python servidor.py`, abra a página e clique em **Modo manual**. O robô começa em `(0, 0)`. Clique no cenário, se necessário, e use:

| Tecla | Movimento no mapa |
| --- | --- |
| `↑` | Norte: aumenta Y. |
| `↓` | Sul: diminui Y. |
| `←` | Oeste: diminui X. |
| `→` | Leste: aumenta X. |

Cada ação orienta o robô e tenta avançar uma casa. As paredes e bordas bloqueiam o deslocamento, com aviso visual. É possível continuar usando outra direção depois de um bloqueio. **Reiniciar** retorna à origem. **Sair do modo manual** restaura o programa e a etapa de reprodução anteriores; o texto do editor é preservado.

Os comandos manuais passam pelo compilador e pela VM em Python. Esse modo exige o servidor local e não está disponível ao abrir somente o HTML offline. Durante a animação, novas tentativas são ignoradas para evitar uma fila de movimentos. As setas continuam disponíveis para navegação normal em campos de formulário.

Para chegar à bandeira a partir da origem, avance duas casas ao norte, cinco a leste e duas ao sul, aguardando cada movimento terminar.

### Opções adicionais do robô

O painel esquerdo concentra o código-fonte; a seleção de exemplos e as ações de arquivo ficam acima dos painéis. A telemetria à direita mantém posição, sensores, articulações, variáveis e aprendizado.

No **Modo manual**, os controles abaixo do cenário permitem avançar ou recuar na direção atual, girar 90° para cada lado, cumprimentar, voltar à pose inicial, ler sensores e falar uma mensagem de até 160 caracteres. Três seletores ajustam separadamente os braços (0° a 180°) e a cabeça (-90° a 90°). A pose inicial zera os ângulos sem alterar a posição; Reiniciar também retorna à origem.

A fala aparece no balão e no console. A leitura dos sensores imprime, na ordem, distância, posição X e posição Y. Todas essas ações são compiladas e executadas pela VM, incluindo as verificações dos limites angulares. Os controles aguardam o término da animação antes de aceitar outra ação.

### Arquivos HTML offline

É possível gerar uma demonstração pelo terminal:

```powershell
python main.py exemplos/validos/V01.robot --html demonstracoes/V01.html
python main.py exemplos/validos/V03.robot --semente 42 --html demonstracoes/V03.html
```

Abra o HTML gerado diretamente no navegador. Código, estilos, JavaScript e eventos ficam incorporados no arquivo, permitindo reproduzir o programa sem internet e sem servidor.

No modo offline, os controles reproduzem o programa incorporado. **Compilar código alterado ou outro exemplo exige o servidor Python.** Salvar o texto editado não recompila os eventos existentes.

### Terminal e exportação vetorial

A interface de linha de comando continua disponível:

```powershell
python main.py exemplos/validos/V01.robot
python main.py exemplos/validos/V01.robot --tokens
python main.py exemplos/validos/V01.robot --sem-otimizar
python main.py exemplos/validos/V01.robot --paineis paineis
python main.py exemplos/validos/V03.robot --semente 42 --html rota.html
```

`--tokens` inclui posições no texto; `--sem-otimizar` desativa o cálculo antecipado de expressões constantes; `--paineis` exporta sete arquivos SVG com fonte, tokens, AST, símbolos, bytecode, VM e mapa. `--html` e `--paineis` podem ser combinados. Para um destino HTML em outra pasta, crie a pasta antes de executar.

## Arquitetura do compilador

```text
Código-fonte .robot
  -> análise léxica: tokens com linha e coluna
  -> análise sintática: árvore sintática abstrata (AST)
  -> análise semântica e tabela de símbolos
  -> geração de bytecode, com otimização opcional
  -> máquina virtual de pilha
  -> registro cronológico de eventos
  -> reprodução gráfica em HTML5 Canvas
```

O analisador sintático usa descida recursiva. A gramática completa está em [gramatica.ebnf](gramatica.ebnf). O bytecode é uma sequência de registros em memória, executada pela VM do projeto.

| Arquivo ou pasta | Responsabilidade |
| --- | --- |
| [frente.py](frente.py) | Tokens, análise léxica, parser e nós da AST. |
| [compilador.py](compilador.py) | Tipos, escopos, símbolos, restrições e geração de instruções. |
| [maquina.py](maquina.py) | Pilha, memória, comandos, sensores e eventos da execução. |
| [ambiente.py](ambiente.py) | Grade, colisões, Q-learning e busca em largura para avaliação. |
| [main.py](main.py) | CLI e descrição textual das fases. |
| [painel.py](painel.py) | Exportação de painéis SVG e HTML. |
| [simulador.py](simulador.py) | Preparação dos dados JSON e incorporação dos recursos no HTML. |
| [controle.py](controle.py) | Tradução das setas para comandos compilados e validação do estado manual. |
| [servidor.py](servidor.py) | Servidor local e endpoints de compilação e exportação. |
| [web/](web/) | Estrutura HTML, estilos, editor, controles e desenho animado em Canvas. |
| [experimento.py](experimento.py) | Experimento de navegação com 30 sementes e 15 origens. |
| [exemplos/](exemplos/) | Seis programas válidos e nove casos inválidos. |
| [tests/test_robot.py](tests/test_robot.py) | Os 26 testes automatizados do protótipo. |
| [demonstracoes/](demonstracoes/) | Demonstrações HTML de V01 e V03. |

### Estruturas e eventos

A apresentação acompanha a variável `passos` por quatro estruturas:

| Estrutura | Informação em V01 |
| --- | --- |
| `Token` | Identificador `passos`, linha 1, coluna 5. |
| `No` | Declaração associada à expressão `(+ 1 (* 1 2))`. |
| `Simbolo` | Nome `passos`, tipo inteiro, categoria `var`, bloco 0, endereço 0. |
| `Instrucao` | `STORE 0` grava o valor; `LOAD 0` o recupera. |

O endereço identifica a posição na memória da VM. O valor de uma variável é consultado na memória durante a execução; a tabela de símbolos registra suas informações de declaração.

Os eventos incluem índice, tipo, endereço da instrução, operação, argumento, linha e coluna, estados anterior e atual. Os estados contêm posição, direção, ângulos, memória, pilha, saída, sensores e contadores. A camada de integração associa a linha de código-fonte ao evento.

Há eventos para início, instruções, movimento por célula, avaliação, episódios de treinamento, tabela Q ao fim do treino, erros e término. Os episódios registram ações, recompensas e tentativas bloqueadas. A VM permanece responsável pelas regras da execução.

## Linguagem `.robot`

A linguagem diferencia maiúsculas de minúsculas. Identificadores usam letras ASCII, algarismos e sublinhado, sem começar por algarismo. Os tipos são `inteiro`, `booleano` e `texto`. Textos usam aspas duplas e não têm sequências de escape. `//` inicia comentário de linha.

| Recurso | Sintaxe de exemplo |
| --- | --- |
| Variável e atribuição | `var passos = 3;` e `passos = passos + 1;` |
| Constante | `const angulo = 90;` |
| Condição | `se sensor distancia > 3 { andar 3; } senao { girar 90; }` |
| Repetição | `repetir 2 { andar 1; }` |
| Movimento | `andar 1; recuar 1; girar 90;` |
| Articulação | `articular braco_direito 90;` |
| Sensores | `sensor distancia`, `sensor posicao_x`, `sensor posicao_y` |
| Saída e fala | `mostrar sensor posicao_x;` e `falar "Olá";` |
| Encerramento | `parar;` |
| Navegação | `avaliar navegacao; treinar navegacao por 300; executar navegacao;` |

Os membros articuláveis são `braco_direito`, `braco_esquerdo` e `cabeca`. Os operadores aritméticos são `+`, `-`, `*` e `%`; não há operador de divisão. A precedência, da menor para a maior, é: `ou`, `e`, comparações, soma/subtração, multiplicação/resto e operadores unários (`-` e `nao`). Parênteses alteram o agrupamento.

A igualdade exige operandos do mesmo tipo. Operadores lógicos avaliam os dois operandos. Cada bloco cria um escopo e permite ocultar nomes externos. Constantes não podem receber novas atribuições.

## Ambiente e regras de movimento

| Propriedade | Valor |
| --- | --- |
| Grade | 6 colunas e 3 linhas. |
| Origem | Canto inferior esquerdo. |
| Estado inicial | Posição `(0, 0)`, direção leste, ângulos em `0°`. |
| Paredes | `(4, 0)` e `(4, 1)`. |
| Objetivo | `(5, 0)`. |
| Giro | Múltiplos de `90°`; valores positivos giram no sentido anti-horário. |
| Braços | De `0°` a `180°`. |
| Cabeça | De `-90°` a `90°`. |

O sensor de distância conta até a **primeira célula bloqueada ou externa, inclusive**. Na partida, a parede está em `(4, 0)`, portanto o sensor lê `4`, mas o robô pode avançar apenas três casas. Um deslocamento deve ser estritamente menor que a distância medida.

O bloqueio de um comando é atômico: `andar 4;` na posição inicial gera erro antes de qualquer passo e mantém o robô em `(0, 0)`. Os limites são verificados pelo compilador quando conhecidos estaticamente e pela VM quando dependem de valores calculados ou do ambiente.

## Demonstração V01: do cálculo ao gesto

Arquivo: [exemplos/validos/V01.robot](exemplos/validos/V01.robot).

```text
var passos = 1 + 1 * 2;
se sensor distancia > passos {
    andar passos;
    articular braco_direito 90;
} senao {
    girar 90;
}
mostrar sensor posicao_x;
```

A multiplicação tem precedência sobre a soma: `passos = 1 + (1 * 2) = 3`. O sensor retorna `4`, a comparação `4 > 3` é verdadeira e o robô percorre `(0, 0) -> (1, 0) -> (2, 0) -> (3, 0)`. Em seguida, ergue o braço direito a `90°` e imprime `3`.

| Estado final | Valor |
| --- | --- |
| Posição | `(3, 0)` |
| Direção | Leste |
| Braço direito | `90°` |
| Braço esquerdo e cabeça | `0°` |
| Saída | `3` |

O programa possui 33 tokens, sem contar o marcador de fim. O bytecode tem 20 instruções sem otimização e 16 com otimização, redução de 20%. O compilador substitui `PUSH 1; PUSH 1; PUSH 2; MUL; ADD` por `PUSH 3`, mantendo a consulta ao sensor para o momento da execução.

Na comparação, a pilha evolui assim, com o topo à direita:

| Instrução | Pilha após a instrução |
| --- | --- |
| `02 SENSOR distancia` | `[4]` |
| `03 LOAD 0` | `[4, 3]` |
| `04 GT` | `[verdadeiro]` |
| `05 JZ 11` | `[]` |

`JZ 11` salta para o giro se a condição for falsa. No caminho verdadeiro, `JMP 13` pula o bloco `senao` e segue para a leitura da posição X.

### Variação com parênteses

Troque a primeira linha por:

```text
var passos = (1 + 1) * 2;
```

Agora `passos = 4` e `4 > 4` é falso. O robô executa `girar 90;`, permanece em `(0, 0)`, aponta para o norte e imprime `0`. A mesma leitura de sensor produz uma decisão diferente porque a expressão mudou.

## Exemplos disponíveis

| Programa | Conteúdo e resultado esperado |
| --- | --- |
| [V01](exemplos/validos/V01.robot) | Precedência, sensor, condição e gesto; posição `(3, 0)`, saída `3`. |
| [V02](exemplos/validos/V02.robot) | Laço e variável local; posição `(2, 0)`, saída `2`. |
| [V03](exemplos/validos/V03.robot) | Avaliação, treino e navegação até a meta em nove ações, com semente 42. |
| [V04](exemplos/validos/V04.robot) | Bloco alternativo; permanece na origem e gira para norte. |
| [V05](exemplos/validos/V05.robot) | Sombreamento de variável; saídas `7` e `2`. |
| [V06](exemplos/validos/V06.robot) | Constante, cabeça a `-45°` e fala `Olá`. |

Em V02, `passo` pertence ao bloco do laço e deixa de ser acessível depois dele. A variável externa `n` continua acessível e termina com valor `2`.

## Aprendizado por reforço

O programa [V03.robot](exemplos/validos/V03.robot) compara a política antes e depois do treinamento:

```text
avaliar navegacao;
treinar navegacao por 300;
avaliar navegacao;
executar navegacao;
```

O Q-learning tabular mantém quatro valores para cada célula livre, um por ação absoluta: leste, norte, oeste e sul. Empates seguem essa ordem. A navegação aprendida move uma casa por ação, sem custo adicional de rotação.

| Parâmetro | Valor |
| --- | --- |
| Taxa de aprendizado, alfa | `0,4` |
| Desconto, gama | `0,9` |
| Probabilidade de escolher uma ação aleatória, epsilon | `0,2` |
| Recompensa por chegar à meta | `+20` |
| Recompensa por movimento comum | `-1` |
| Penalidade por tentativa bloqueada | `-5` |
| Duração máxima do episódio | 20 ações |
| Origens de treinamento e avaliação | 15 células livres diferentes da meta |
| Semente padrão | `42` |

A atualização segue:

```text
Q(s, a) <- Q(s, a) + alfa * [recompensa + gama * futuro - Q(s, a)]
```

Na chegada à meta, o termo futuro é zero. Se o valor anterior também for zero, a atualização resulta em `0 + 0,4 * (20 - 0) = 8`.

A avaliação usa a política sem exploração ou aprendizagem e não modifica a tabela Q nem o estado do gerador aleatório. Uma busca em largura independente fornece as distâncias mínimas de referência; ela não decide as ações do agente.

### V03 com semente 42

| Episódios | Chegadas à meta | Rotas mínimas | Total de ações | Tentativas bloqueadas |
| --- | --- | --- | --- | --- |
| 0 | 0/15 | 0 | 300 | 273 |
| 300 | 15/15 | 15 | 84 | 0 |

Depois do treino, a navegação a partir de `(0, 0)` chega a `(5, 0)` em nove ações. A interface disponibiliza os dados registrados dos episódios, as avaliações e a tabela Q final na área de aprendizado.

### Experimento com 30 sementes

Execute:

```powershell
python experimento.py
```

São usados modelos com sementes de `0` a `29`, avaliados nas 15 origens, totalizando 450 percursos por etapa. O treinamento é acumulado até cada quantidade de episódios.

| Episódios | Chegadas à meta | Rotas mínimas | Total de ações | Tentativas bloqueadas |
| --- | --- | --- | --- | --- |
| 0 | 0 | 0 | 9000 | 8190 |
| 10 | 86 | 82 | 7488 | 0 |
| 20 | 224 | 217 | 5455 | 1255 |
| 50 | 444 | 438 | 2601 | 0 |
| 100 | 450 | 447 | 2526 | 0 |
| 300 | 450 | 450 | 2520 | 0 |

Chegar à meta não garante uma rota mínima: após 100 episódios, todos os percursos chegam, mas apenas 447 são mínimos. Após 300, os 450 são mínimos. Esses resultados dizem respeito ao mapa usado no treinamento e não demonstram generalização para outros obstáculos.

## Diagnósticos e testes

Os diagnósticos indicam fase, linha e coluna, com contagem a partir de 1.

| Caso | Fase | Problema |
| --- | --- | --- |
| I01 | Léxica | Caractere inválido em `andar @;`, posição `1:7`. |
| I02 | Sintática | Falta de `;` em `andar 2`, posição `1:8`. |
| I03 | Semântica | Nome não declarado. |
| I04 | Semântica | Nome repetido no mesmo escopo. |
| I05 | Semântica | Tipo incompatível com o comando. |
| I06 | Semântica | Ângulo constante fora do limite. |
| I07 | Execução | Trajeto bloqueado. |
| I08 | Semântica | Nome usado fora do escopo. |
| I09 | Semântica | Tentativa de alterar uma constante. |

I02 termina imediatamente após o algarismo `2`; acrescentar uma quebra de linha altera a posição do fim do arquivo. I06 é rejeitado antes da execução porque o ângulo da cabeça é conhecido e inválido; I07 depende da posição e da parede no mapa, sendo rejeitado pela VM.

Para reproduzir alguns diagnósticos:

```powershell
python main.py exemplos/invalidos/I01.robot
python main.py exemplos/invalidos/I02.robot
python main.py exemplos/invalidos/I03.robot
python main.py exemplos/invalidos/I07.robot
```

A CLI retorna `0` no sucesso, `1` em erros da linguagem ou da execução e `2` em erros de arquivo.

Execute a suíte a partir da pasta deste README:

```powershell
python -m unittest discover -s tests -v
```

A suíte original reúne 26 testes: seis programas válidos, nove inválidos e onze verificações complementares, incluindo precedência, escopos, laços, bloqueio atômico, avaliação congelada, exportação SVG e equivalência com e sem otimização.

**Resultados documentados e estado da extensão:** a apresentação registra os 26 testes aprovados no protótipo com Python 3.12.16. Na verificação desta extensão com Python 3.13.7, 25 passaram e o teste de exportação encontrou `PermissionError` no diretório temporário. A inspeção visual pelo navegador foi interrompida; a interface e seus controles ainda precisam de validação completa. Ainda não há testes automatizados específicos para os novos eventos ou para os controles do navegador. Os valores de V01, de sua variação com parênteses, de V03 e da tabela do experimento foram conferidos novamente no código ao atualizar este README.

## Limites e continuidade

A simulação representa posições discretas e três articulações. A animação é uma representação visual desses estados e não modela equilíbrio, motores ou física corporal. A tabela Q existe somente durante a execução; não há persistência do aprendizado entre processos.

A VM limita cada execução a 100.000 instruções e 10.000 episódios de treinamento no total. Cada laço aceita até 10.000 repetições. Literais inteiros têm até 100 algarismos e resultados calculados são limitados a 12.000 bits. O endpoint local aceita solicitações de até 128 KiB. O histórico pode crescer significativamente em programas longos; o uso previsto é didático e local.

Como continuidade acadêmica, a apresentação propõe salvar a tabela Q, deslocar as paredes e avaliar novamente as origens que permanecerem livres, sem repetir o treinamento. Esse experimento e a persistência do modelo ainda não estão implementados.

## Referências e uso de inteligência artificial

- SALES, Bruno Araújo; SANTOS, Pablo Miranda dos. *Mr. Robot: mini compilador para controle e aprendizado de um humanoide virtual*. Brasília, DF: UnDF, 2026. Relatório e código-fonte. Apresentação fornecida: *Mr. Robot — Mini compilador para humanoide virtual (1).pdf*, 25 páginas.
- AHO, A. V. et al. *Compiladores: princípios, técnicas e ferramentas*. 2. ed. Pearson, 2008.
- FOWLER, M. *Domain-Specific Languages*. Addison-Wesley, 2010.
- MYERS, A. *Introduction to Optimization*. Cornell University, 2022. Aula 19.
- SEDGEWICK, R.; WAYNE, K. *Algorithms*. 4. ed. Addison-Wesley, 2011. Seção 4.1.
- WATKINS, C. J. C. H.; DAYAN, P. Q-learning. *Machine Learning*, v. 8, p. 279-292, 1992. DOI: 10.1007/BF00992698.

Conforme a declaração presente na apresentação, o ChatGPT auxiliou na redação, na implementação do protótipo e nos testes. A extensão gráfica e a atualização deste README também foram realizadas com sua assistência. Cabe aos autores revisar o material e validar os resultados antes da entrega acadêmica.

Os oito testes em `tests/test_controle.py` verificam o controle manual: início, direções, colisões, retomada após bloqueio, chegada à meta, articulações, entradas inválidas e endpoint HTTP.

Na valida??o do modo manual, a su?te completa de 34 testes passou com acesso ? pasta tempor?ria fora do sandbox. O `PermissionError` de exporta??o descrito acima foi uma restri??o do ambiente de teste. A sintaxe do JavaScript tamb?m foi verificada com `node --check web/app.js`; a valida??o visual no navegador continua pendente.

A ampliação dos controles acrescenta quatro testes de movimentos relativos, giros, poses e limites, cumprimento e fala, e leitura dos sensores (38 testes no total).
