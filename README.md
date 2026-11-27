# Catálogo de imóveis com árvores Rubro-Negra, 2-3-4 e k-D

Trabalho de estudo — **Árvores Binárias, Rubro-Negra, Árvore 2-3-4 e árvores k-D**:
modelagem, implementação própria e aplicação prática em um catálogo de imóveis com busca geográfica.

> **Originalidade:** todas as estruturas foram escritas do zero, com nós encadeados
> e sem usar nenhuma biblioteca que implemente árvores. O `matplotlib` aparece
> apenas na plotagem (`visualization/draw.py`), que calcula o layout por conta própria.

---

## 1. O problema

Um catálogo de imóveis precisa responder três perguntas diferentes com eficiência:

| Pergunta | Estrutura | Chave |
|---|---|---|
| Qual é o imóvel de protocolo/id **X**? | Árvore Binária Rubro-Negra | `id` (inteiro) |
| Quais imóveis custam entre **A** e **B**? | Árvore 2-3-4 (não binária) | `preço` |
| Quais imóveis ficam perto de uma coordenada? | Árvore k-D 2D | `(latitude, longitude)` |

O mesmo conjunto de **25 imóveis** (acima do mínimo de 21 nós exigido) é inserido
nos três índices. Cada índice mantém sua própria operação de inserção com
balanceamento, exclusão com balanceamento e busca.

---

## 2. Como executar

Requer **Python 3.10+**.

```bash
# 1. Instalar a única dependência (usada só para desenhar)
pip install -r requirements.txt

# 2. Menu interativo (inserir, excluir, buscar, gerar figuras...)
python3 main.py

# 3. Demonstração completa, com logs reais e figuras em output/
python3 main.py --demo

# 4. Gera as DUAS fotos da k-D (grafo de nós + visão espacial lat/lon)
python3 main.py --fotos

# 5. Testes automatizados de invariantes e das operações
python3 main.py --testes
```

Alternativa para os testes: `python3 -m unittest discover -s tests -t .`

### Estrutura de arquivos

```
models.py                  classe Imovel
data/imoveis.py            dataset fixo de 25 imóveis
trees/rbtree.py            Rubro-Negra (sentinela nil, CLRS)
trees/two_three_four.py    2-3-4 (split, empréstimo, fusão)
trees/kdtree.py            k-D 2D (eixos alternados, haversine)
visualization/draw.py      plotagem própria com matplotlib
main.py                    integração + CLI + demonstração
tests/test_trees.py        15 testes de invariantes/operações
output/                    figuras geradas (geradas por --demo)
```

---

## 3. Decisões explícitas (método de inserção e duplicatas)

* **Inserção:** comparação da chave a partir da raiz até uma folha; o
  balanceamento corretivo acontece imediatamente após a inserção:
  * Rubro-Negra: recolorimento e rotações simples/duplas;
  * 2-3-4: divisão (*split*) de nó cheio **durante a descida** (*top-down*);
  * k-D: comparação por eixo alternado; a árvore também pode ser construída
    balanceada pela mediana (`construir_balanceada`).
* **Duplicatas:** o `id` é chave primária única.
  * Mesmo `id` inserido de novo → **atualização (upsert)** no nó existente, sem
    criar novo nó (contador `atualizacoes` e log registram o fato).
  * Mesmo `preço` → todos os imóveis ficam na lista `duplicatas` daquele nó;
    a chave só sai da 2-3-4 quando a lista esvazia.
  * Mesma `(latitude, longitude)` → todos os imóveis ficam na lista
    `duplicatas` do nó k-D; o nó é removido e reconstruído apenas quando o
    último imóvel daquele ponto sai.
* **Exclusão:** Rubro-Negra usa transplante + correção (casos de déficit de
  preto); 2-3-4 garante que o filho tenha ≥ 2 chaves antes de descer
  (empréstimo ou fusão); k-D reconstrói a subárvore afetada pela mediana
  (estratégia padrão para k-D, que não tem rotações).
* **Bibliotecas:** proibidas as que implementam árvores — nenhuma é usada.
  `dataclasses`, `bisect` e `math` são da biblioteca padrão; `matplotlib`
  somente desenha.

---

## 4. Conceitos e diferenças entre os balanceamentos

### 4.1 Árvore Binária Rubro-Negra (`trees/rbtree.py`)

Uma BST binária em que cada nó é **vermelho** ou **preto** e obedece a cinco
propriedades:

1. todo nó é vermelho ou preto;
2. a raiz é preta;
3. folhas (`nil`) são pretas — aqui representadas por um nó sentinela;
4. um nó vermelho só tem filhos pretos (nunca há dois vermelhos seguidos);
5. todos os caminhos de um nó até suas folhas `nil` têm o mesmo número de
   nós pretos (**altura-negra**).

Propriedades 4 e 5 garantem altura ≤ 2·log₂(n+1), logo busca, inserção e
exclusão em **O(log n)**. A inserção sempre coloca um nó vermelho e corrige:
tio vermelho → recolorimento (o problema sobe); tio preto → rotação + recolorimento.
A exclusão corrige o "déficit de preto" no irmão: primeiro gira o irmão
vermelho para transformá-lo em preto, depois usa casos de irmão preto com
filhos pretos (recolorir e subir o déficit) ou com filho vermelho (rotação final).

**Exemplo real do log** (inserindo os ids 1, 2, 3):

```
inserido id 1 como nó vermelho
raiz forçada para preto
inserido id 2 como nó vermelho
inserido id 3 como nó vermelho
recolorimento: pai 2 → preto; avô 1 → vermelho
rotação à esquerda no id 1
```

Resultado: raiz 2 (preta), filhos 1 e 3 (vermelhos).
Na demonstração, excluir o id 16 dispara: `irmão 19 → vermelho (déficit sobe)`.

### 4.2 Árvore 2-3-4 (`trees/two_three_four.py`)

É uma **B-Tree de ordem 4**: cada nó pode ter 1, 2 ou 3 chaves ordenadas e,
se não for folha, exatamente `chaves + 1` filhos. Todo nó com *k* chaves
guarda os intervalos: menor que a 1ª, entre a 1ª e a 2ª, ..., maior que a última.
**Todas as folhas estão na mesma profundidade**, o que é o balanceamento.

* Inserção *top-down*: ao descer, se o nó está com 3 chaves, ele é dividido;
  a chave mediana sobe para o pai e sobram dois nós de 1 chave. Isso evita
  estouro na folha.
* Exclusão *top-down*: antes de descer em um filho de 1 chave, tenta-se
  empréstimo de um irmão com ≥ 2 chaves (uma chave do pai desce e uma do
  irmão sobe); se os dois irmãos têm 1 chave, ocorre **fusão** com uma chave
  do pai. Se a chave a excluir está em nó interno, troca-se pelo predecessor
  (maior chave da subárvore esquerda) e exclui-se o predecessor na folha.
* Altura ≤ log₂(n+1); busca/inserção/exclusão em **O(log n)**.

**Exemplo real do log:** inserir preços 420k, 350k e 280k gera um nó folha
`[280k | 350k | 420k]`; ele é dividido e `350k` sobe para a raiz. Inserir
350k novamente apenas acrescenta um imóvel à lista de duplicatas da raiz.
Ao excluir 220k em uma árvore que contém 220k, 280k, 350k e 420k (após
remover 420k), ocorre `fusão: filho esquerdo + irmão direito + mediana 280000`;
a chave 220k é então removida e a altura da árvore cai.

### 4.3 Árvore Binária k-D (`trees/kdtree.py`)

Cada nó guarda um ponto 2D e um **eixo**: latitude no nível 0, longitude no
nível 1, latitude no nível 2 etc. O eixo alterna, dividindo o espaço em
faixas horizontais e verticais. Existem **duas fotos** da k-D:
`output/03_kd_grafo.png` mostra o **grafo de nós e arestas** (círculo azul = nó
que decide por latitude, laranja = longitude; linhas = relações pai→filho) e
`output/03_kd_espaco.png` mostra a **visão espacial** com os pontos e os planos
de divisão. Ambas são geradas por `python3 main.py --fotos`.

* **Construção balanceada:** ordena os pontos pelo eixo do nível, escolhe a
  mediana como nó e repete recursivamente para esquerda/direita — altura
  O(log n).
* **Busca exata:** compara apenas o eixo de cada nível, O(log n) em média.
* **Vizinho mais próximo:** mede a distância de Haversine; visita primeiro o
  filho do lado da consulta e só entra no outro se a distância ao plano de
  divisão (≈ 111,2 km por grau) for menor que a melhor distância encontrada.
* **Busca por raio:** usa caixas delimitadoras (`min/max` de lat/lon) para
  podar subárvores inteiras fora do círculo.
* **Exclusão:** coleta os pontos da subárvore e reconstrói pela mediana.
  Diferente de RB/2-3-4, a k-D ingênua não se rebalanceia sozinha após
  inserções; a reconstrução periódica ou por mediana resolve isso.
  A operação existe e é testada, mas **na demonstração a k-D não é excluída**:
  ela permanece completa para o grafo final.
* Pior caso O(n); caso médio O(log n) para dados bem distribuídos.

**Exemplo passo a passo (dataset do projeto):**

1. Raiz = imóvel #1 `(-19.9321, -43.9402)`, eixo latitude.
2. #3 tem latitude `-19.9455 < -19.9321` → filho **esquerdo**, agora eixo longitude.
3. #4 tem latitude `-19.9512` e é comparado no eixo latitude (nível 2) com #3 →
   filho **esquerdo** de #3; as faixas de latitude ficam cada vez menores.
4. #2 tem latitude `-19.9287 ≥ -19.9321` → filho **direito** da raiz; #5, no
   eixo longitude, tem `-43.9467 < -43.9351` → filho **esquerdo** de #2.
5. Consulta `(-19.9300, -43.9300)`: vizinho #16 a **0,02 km**; com raio de
   0,8 km encontramos #16, #25 e #2 (os dois primeiros compartilham coordenada).

### 4.4 Quadro comparativo

| Critério | Rubro-Negra | 2-3-4 | k-D |
|---|---|---|---|
| Ramificação | Binária | 1–3 chaves por nó (até 4 filhos) | Binária por eixo |
| Critério do balanceamento | Cor + altura-negra igual | Mesma profundidade de folhas | Mediana/eixos alternados |
| Ajuste na inserção | Rotação + recolorimento | Split ascendente | Nenhum (ou reconstrução) |
| Ajuste na exclusão | Correção de déficit de preto | Empréstimo/fusão | Reconstrução da subárvore |
| Busca típica | O(log n) | O(log n) | O(log n) médio, O(n) pior |
| Melhor uso | Índice por chave única | Índice ordenado por intervalo | Consulta espacial |

---

## 5. Demonstração e figuras

`python3 main.py --demo` executa, com logs reais do programa:

1. carrega os 25 imóveis e mostra as chaves de cada índice;
2. mostra as primeiras inserções/correções da Rubro-Negra;
3. mostra os *splits* da 2-3-4;
4. mostra o grafo da k-D, com os eixos de decisão alternados;
5. executa buscas: id 7, faixa de preço 300k–450k, vizinho e raio em `(-19.93, -43.93)`;
6. exclui o imóvel #16 **apenas da Rubro-Negra e da 2-3-4** e a chave 350k da
   2-3-4, mostrando rotações/recolorimento e fusão/substituição por predecessor.
   A k-D é preservada de propósito;
7. valida todos os invariantes ao final e gera as figuras:

| Figura | Conteúdo |
|---|---|
| `output/01_rubro_negra_insercao.png` | RB após as inserções, nós vermelhos e pretos |
| `output/02_234_insercao.png` | 2-3-4 com nós de 1 a 3 chaves |
| `output/03_kd_grafo.png` | k-D como grafo: nós coloridos por eixo e arestas pai→filho |
| `output/03_kd_espaco.png` | visão espacial antiga da k-D: pontos e planos de divisão lat/lon (gerada por `--fotos`) |
| `output/04_kd_vizinho.png` | mesmo grafo com o vizinho da consulta em destaque dourado |
| `output/05_rubro_negra_pos_exclusao.png` | RB rebalanceada |
| `output/06_234_pos_exclusao.png` | 2-3-4 após exclusões |
| `output/07_kd_grafo_final.png` | k-D intacta ao final da demonstração |

Saída final esperada (trecho):

```
Imóveis cadastrados: 25
Rubro-Negra: 24 nós, altura 7
2-3-4:       12 nós, altura 3
k-D:         24 nós, altura 7
  invariantes Rubro-Negra: OK
  invariantes 2-3-4: OK
  invariantes k-D: OK
```

---

## 6. Testes

`python3 main.py --testes` roda 15 testes:

* Rubro-Negra: inserção/busca dos 25 ids, ordem em-ordem, invariantes após
  10 exclusões, upsert de id repetido;
* 2-3-4: duplicatas de preço, busca por faixa comparada com força bruta,
  remoção de **todas** as chaves com verificação dos invariantes a cada passo,
  remoção de um imóvel específico;
* k-D: construção pela mediana, inserção com ponto repetido, vizinho e raio
  comparados com força bruta, exclusão com reconstrução;
* catálogo integrado: upsert trocando preço/coordenada, exclusão do mesmo id
  nas três árvores e exclusão preservando a k-D intacta;
* dataset com pelo menos 21 imóveis.

---

## 7. Publicando no GitHub

O diretório pode ser transformado em repositório com:

```bash
git init
git add .
git commit -m "Trabalho de árvores: Rubro-Negra, 2-3-4 e k-D aplicadas a catalogo de imoveis"
git branch -M main
git remote add origin https://github.com/SEU_USUARIO/SEU_REPOSITORIO.git
git push -u origin main
```

O `.gitignore` já exclui `__pycache__` e arquivos `.pyc`.

---

## 8. Roteiro sugerido de apresentação (12 minutos)

| Tempo | Tema | Quem fala |
|---|---|---|
| 0:00–1:00 | Problema, por que três índices, política de duplicatas | Integrador(a) 1 |
| 1:00–3:30 | Rubro-Negra: propriedades, rotações, exemplo e figura | Integrador(a) 2 |
| 3:30–6:00 | 2-3-4: split/merge/borrow, exemplo e figura | Integrador(a) 3 |
| 6:00–8:00 | k-D: eixos, mediana, vizinho/raio e figura | Integrador(a) 4 |
| 8:00–10:00 | Diferenças entre balanceamentos + complexidades | Todos (rodízio de 30 s) |
| 10:00–12:00 | Demonstração ao vivo (`python3 main.py --demo`), exclusões e testes | Todos |

Todos os integrantes devem falar: dividam as falas acima conforme a equipe.
A demonstração ao vivo pode ser substituída por figuras já geradas se o
projeto estiver sem internet ou com Timeout na sala.
