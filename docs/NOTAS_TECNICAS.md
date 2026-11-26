# Notas técnicas para o relatório — TP1 CCO 2D e 3D

## 1. Geometria, atributos e cores

Os 12 arquivos de entrada (6 em 2D e 6 em 3D) estão no formato VTK legado **ASCII**, do tipo `POLYDATA`. O código interpreta `POINTS` (coordenadas), `LINES` (índices e conectividade) e `CELL_DATA/SCALARS raio` (raio associado a cada linha/célula). Preserva as coordenadas X/Y/Z e utiliza os modelos 2D no modo F1 e os modelos 3D no modo F7.

Um vaso entre A=(ax,ay) e B=(bx,by) é representado por um quadrilátero. Calcula-se a tangente normalizada `d=(B-A)/||B-A||` e a normal `n=(-dy,dx)`. Os quatro vértices do tubo são `A ± n*r` e `B ± n*r`, com `r = raio_original * escala_visual`.

**Mapa de cores:** RGB contínuo com interpolação da faixa azul/ciano à laranja. O raio é normalizado pela amplitude `[min_radius,max_radius]`. Esse mapa facilita distinguir vasos finos e grossos. O modo de cor uniforme serve de comparação.

## 2. Espaço de mundo, observador, transformações e projeção

No modo 2D, o espaço do mundo corresponde às coordenadas originais dos VTK, com extensão de aproximadamente 0,1 unidade em X/Y. A matriz `model-view` desloca a árvore ao centro da tela, aplica a rotação/escala do usuário e posiciona a câmera virtual ortográfica. O enquadramento automático calcula um fator de pixels por unidade a partir do retângulo de visualização e das dimensões da árvore.

Três vistas predefinidas utilizam rotações 0°, 45° e 90° (teclas 1/2/3); não são três câmeras 3D diferentes, e sim **três vistas 2D** do mesmo modelo. A projeção ortográfica mantém paralelismo e tamanho independente da distância. No modo F7 com árvores 3D, a tecla P alterna projeções ortográfica e perspectiva; a segunda introduz redução aparente dos objetos com a profundidade.

## 3. Rasterização: Bresenham (implementação própria)

Em `src/algorithms.py`, Bresenham utiliza diferenças inteiras e uma variável de erro para selecionar o próximo pixel. Cobre todos os oito octantes; inclui os pontos inicial e final.

**Exemplo numérico:** segmento (0,0) → (5,2) produz exatamente os pixels:

`(0,0), (1,0), (2,1), (3,1), (4,2), (5,2)`.

**Exemplo da interface F2:** segmento (2,3) → (41,21) produz 40 pixels. A diagonal dourada representa a reta contínua ideal, enquanto os blocos azuis/verdes representam os pixels escolhidos.

## 4. Preenchimento de polígonos: Scanline Fill (implementação própria)

Para cada linha horizontal que atravessa o centro dos pixels (`y + 0.5`), calcula-se a lista ordenada das interseções com arestas não horizontais. Preenchem-se os pixels entre interseções aos pares pela regra **par/ímpar**. A convenção de extremo inferior incluído e superior excluído impede contar vértices duas vezes. Funciona com polígonos côncavos simples. O primeiro polígono de F3 tem **506 pixels preenchidos**.

## 5. Aliasing e antialiasing

Sem AA, cada pixel é selecionado ou ignorado; linhas inclinadas mostram degraus. No **supersampling 8×8** de `src/algorithms.py`, cada pixel é dividido em 64 amostras, mede-se a distância de cada subamostra à reta de espessura finita, e a cobertura do pixel é a fração de amostras atingidas. Essa cobertura controla a intensidade final da cor do pixel.

O exemplo F4 mantém a mesma geometria nas duas partes: à esquerda pixels inteiros, à direita cobertura fracionária. O teste padrão contém **80 pixels de cobertura parcial**, evidenciando a suavização.

O MSAA, quando oferecido pelo driver, também pode ser alternado via tecla M no modo de visualização da árvore. **Diferença conceitual:** MSAA determina amostras múltiplas de cobertura no processo de rasterização de primitivas; o F4 demonstra supersampling em software de maneira independente e verificável.

## 6. Cohen–Sutherland (implementação obrigatória)

Os pontos recebem códigos de quatro bits para esquerda, direita, abaixo e acima da janela. Se o OR entre códigos vale zero, o segmento está inteiro dentro; se o AND é não nulo, está completamente fora. Nos demais casos, calculam-se as interseções com as bordas até aceitar ou rejeitar o segmento.

## 7. Liang–Barsky (segunda implementação obrigatória entre as opções)

Parametriza a reta `P(t) = P0 + t (P1 - P0)`, `0 <= t <= 1`. Cada borda impõe uma desigualdade que restringe os parâmetros de entrada/saída. A interseção do intervalo paramétrico com a janela produz o mesmo segmento geométrico do Cohen–Sutherland, com uma abordagem matemática diferente.

**Exemplo numérico de ambos os algoritmos:** janela `(xmin=0, ymin=0, xmax=10, ymax=10)` e segmento `(-5,5) → (15,5)`; o recorte é `(0,5) → (10,5)`.

**Teste integrado à árvore:** com janela normalizada `[0,25,0,75] × [0,25,0,75]`, o modelo `tree2D_Nterm064.vtk` possui 127 segmentos de entrada e 49 segmentos visíveis após recorte. A interface F5 apresenta **antes × depois**, alternando por H e B.

## 8. Cyrus–Beck (terceiro algoritmo: discussão, não implementado)

Assim como Liang–Barsky, Cyrus–Beck trabalha com a parametrização do segmento, porém formula as interseções usando **normais às arestas de uma região de recorte convexa genérica**. Por isso, não se limita à janela retangular alinhada aos eixos usada no exemplo. Cohen–Sutherland emprega códigos de região e subdivisão; Liang–Barsky restringe o intervalo paramétrico para um retângulo; Cyrus–Beck generaliza o recorte paramétrico a polígonos convexos.

## 9. Sutherland–Hodgman (implementação própria)

Percorre sequencialmente as quatro bordas da janela convexa retangular. Para cada aresta de entrada do polígono, considera os casos: dentro→dentro, dentro→fora, fora→dentro e fora→fora. Emite vértices e interseções de acordo com as transições. O resultado é desenhado à direita na interface F6; o original fica à esquerda. O polígono preenchido usa Scanline, **não** a função de preenchimento de polígonos do OpenGL.

## 10. Weiler–Atherton (discussão, não obrigatório)

O Weiler–Atherton é mais adequado a interseções em que se deseja preservar contornos e representar **múltiplas regiões**, buracos ou situações mais complexas envolvendo polígonos côncavos. Diferentemente do Sutherland–Hodgman, pode seguir as fronteiras de sujeito e recorte a partir dos pontos de interseção, formando ciclos que representam regiões distintas. A implementação completa não é exigida no TP1 e não está incluída neste pacote.

## 11. Resultados e limitações

- Foram lidos **seis modelos 2D** (16 a 512 pontos; 15 a 511 segmentos) e **seis modelos 3D** (32 a 1.024 pontos; 31 a 1.023 segmentos).
- Os **18 testes automatizados** passaram no ambiente de desenvolvimento, incluindo a leitura dos 12 modelos, as propriedades geométricas 3D e 2.000 segmentos aleatórios recortados pelos dois algoritmos de retas com resultados equivalentes.
- O ambiente de validação do pacote não dispõe de `glfw` nem `PyOpenGL`: a **janela gráfica real não pôde ser aberta aqui**. Os sete modos tiveram a lógica de desenho exercitada por chamadas simuladas a OpenGL, incluindo compilação geométrica dos cilindros; o grupo deve confirmar visualmente a execução em seu computador.
- O visualizador oferece 2D e 3D e exige OpenGL em perfil de compatibilidade, não um perfil OpenGL Core restrito. Há comparação de projeções no modo F7, mas não suporte a VTK binário.

> Estas notas são subsídios para o relatório, não substituem a entrega do artigo completo em LaTeX, os resultados com figuras reais e a apresentação em Beamer.

## 12. Ampliação do projeto: CCO em três dimensões

O projeto foi ampliado para abranger os **seis modelos 3D** (`tree3D_Nterm016.vtk` a `tree3D_Nterm512.vtk`), além dos seis modelos 2D. Os arquivos 3D têm de **32 a 1.024 pontos** e de **31 a 1.023 segmentos**, com coordenadas X, Y e Z e raios provenientes de `CELL_DATA`. A leitura é realizada pelo mesmo módulo `vtk_loader.py`.

Para cada modelo 3D, calcula-se o centro da caixa envolvente `C` e a maior de suas dimensões `L`. A transformação dos pontos originais `P` para o referencial de cena é `P'=(P-C)/L`. Isso mantém as proporções da árvore e padroniza a escala de visualização; os atributos originais de raio permanecem disponíveis e são convertidos à mesma escala na renderização.

Cada segmento de vaso é um cilindro poligonal com **12 faces laterais e duas tampas**. Seja `d=(B-A)/||B-A||` sua direção. Escolhe-se um vetor auxiliar que não seja paralelo a `d`, forma-se a base `u=normalize(d×auxiliar)` e `v=normalize(d×u)`. Os pontos do anel transversal no centro `A` (e analogamente em `B`) seguem a equação `A + r(u cos θ + v sin θ)`, com ângulos igualmente espaçados. As normais laterais são `n(θ)=u cos θ + v sin θ`, usadas para a iluminação. O raio visual é o raio original multiplicado pelo fator ajustável de espessura e dividido por `L`. Segmentos de comprimento nulo são ignorados.

**Profundidade:** a API OpenGL resolve a visibilidade pelo depth buffer (`GL_DEPTH_TEST`), ocultando as superfícies atrás de outras superfícies. Os tubos são iluminados por um modelo local fixo na câmera (`GL_LIGHT0`, material colorido e normais), sem implementar sombreamento customizado. Em modo linhas, o desenho usa linhas 3D com depth buffer.

**Projeções:** na projeção ortográfica, o volume de visualização é um paralelepípedo com extents independentes da distância da câmera (sem redução aparente com a profundidade). Na perspectiva, utiliza-se um tronco de pirâmide com ângulo de visão vertical de **45°**, de forma que objetos mais distantes apareçam menores. A tecla **P** alterna as duas matrizes em tempo real. A matriz do modelo/observador é composta por translação, rotações de azimute/elevação e escala; a imagem final depende da matriz de projeção. O espaço do mundo é a coordenada original do modelo VTK; a câmera é a transformação que leva o mundo, após normalização e posicionamento, às coordenadas do observador.

**Vistas 3D:** frontal (0° azimute / 0° elevação), lateral (90° / 0°), superior (0° / 89° para evitar inversão da câmera) e isométrica (-35° / 25°). O usuário também orbita a câmera livremente e faz pan/zoom por mouse e teclado. O modo 3D é acessado por **F7** e não substitui os seis modos didáticos 2D (F1-F6). As projeções 3D são recursos da API OpenGL/GLU; **a geometria dos cilindros é produzida por código próprio**.

**Validação:** os 12 arquivos VTK foram lidos e os segmentos 3D validados por testes automáticos, incluindo ortogonalidade do referencial transversal e contagem dos segmentos. A visualização com GLFW/OpenGL requer teste final em máquina local compatível com o perfil legado; a validação sem GPU não substitui a conferência das telas e dos resultados visuais.


