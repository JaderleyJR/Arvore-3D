# TP1 — Computação Gráfica (BCC327 / UFOP)

**Projeto:** visualização de árvores arteriais CCO **2D e 3D**, transformações, rasterização, antialiasing e recorte.

**Integrante:** Jaderley Fonseca Marins Junior 21.1.4058

**Tecnologia:** Python 3.10+, GLFW (janela, mouse, teclado), PyOpenGL/OpenGL com **perfil de compatibilidade** (desenho 2D/3D, transformação de matrizes, profundidade, iluminação e MSAA). Leitura de VTK e algoritmos didáticos desenvolvidos em Python puro.

## Estrutura

```text
TP1_CCO_2D_3D/
├── main.py                     # Arquivo a executar
├── requirements.txt
├── README.md
├── instalar_windows.bat        # Instala as dependências (depois de instalar Python)
├── executar_windows.bat        # Inicia o programa no Windows
├── data/
│   ├── tree2D_Nterm*.vtk       # 6 modelos 2D originais do professor
│   └── tree3D_Nterm*.vtk       # 6 modelos 3D originais do professor
├── src/
│   ├── app.py                  # Interface, eventos, visualização 2D e modos didáticos
│   ├── viewer3d.py             # Projeções, profundidade, iluminação e malha 3D
│   ├── viewer3d_math.py        # Quatro posições predefinidas da câmera
│   ├── geometry3d.py           # Vetores e geometria dos cilindros (código próprio)
│   ├── algorithms.py           # Bresenham, Scanline, SSAA, recortes: código próprio
│   ├── vtk_loader.py           # Leitor e validador VTK legado ASCII/POLYDATA
│   ├── drawing.py              # Componentes de desenho 2D e fonte bitmap
│   └── __init__.py
├── tests/
│   ├── test_algorithms.py
│   └── test_geometry3d.py
└── docs/
    └── NOTAS_TECNICAS.md
```

## Windows: executar pela primeira vez

1. Instale **Python 3.10 ou superior** por [python.org/downloads/windows](https://www.python.org/downloads/windows/) (marque a opção de adicionar Python ao PATH, se oferecida).
2. Extraia o ZIP completo, sem separar `main.py` das pastas `src/` e `data/`.
3. Abra a pasta extraída no Explorador, digite `cmd` na barra de endereço e pressione Enter.
4. Confirme Python: `py --version` ou `python --version`.
5. Instale as bibliotecas e execute:

```bat
py -m pip install -r requirements.txt
py main.py
```

Se `py` não for reconhecido, tente os mesmos comandos com `python`. Também é possível clicar duas vezes em `instalar_windows.bat` (uma vez) e `executar_windows.bat` (nas demais execuções). Uma janela gráfica deve abrir; no Windows, o driver de vídeo deve suportar OpenGL compatível (não apenas OpenGL Core).

### Linux (alternativa)

```bash
python3 -m pip install -r requirements.txt
python3 main.py
```

Se sua distribuição exigir ambiente virtual, crie-o antes com `python3 -m venv .venv`. No Windows também é possível usar ambiente virtual, mas **não é obrigatório** para testar este projeto.

## Comandos interativos

| Tecla / mouse | Função |
|---|---|
| **F1** | Visualizador **2D** de árvores CCO |
| **F2** | Rasterização de segmentos por **Bresenham** |
| **F3** | Preenchimento de polígonos por **Scanline Fill** |
| **F4** | Comparação **sem AA** × **supersampling 8×8** |
| **F5** | Recorte de segmentos da árvore 2D: **Cohen–Sutherland** × **Liang–Barsky** |
| **F6** | Recorte de polígonos: **Sutherland–Hodgman** |
| **F7** | Visualizador **3D** de árvores CCO; alternância ortográfica/perspectiva |
| **A / D** | Modelo anterior / próximo (F1, F5, F7) ou exemplo (F2, F3, F6) |
| **W / S** | Aumentar / diminuir a espessura dos vasos (F1, F7) |
| **C** | Cor por raio / cor uniforme (F1, F7) |
| **T** | Tubos / linhas (F1, F7) |
| **M** | Ativar / desativar MSAA, quando o driver suportar |
| **Z / X**, **roda do mouse** | Zoom na visualização 2D/3D |
| **R** | Restaurar posição da câmera (F1, F7) |
| **Esc** | Sair |

### Controles exclusivos do modo F1 — 2D

- **Arrastar botão esquerdo:** deslocar a árvore.
- **Q / E:** rotação 2D em torno do eixo Z.
- **1 / 2 / 3:** vistas 2D predefinidas com rotação de 0°, 45° e 90°.

### Controles exclusivos do modo F7 — 3D

- **P:** alternar **PERSPECTIVA** e **ORTOGRÁFICA**. O nome da projeção aparece na tela.
- **1:** vista frontal (XY); **2:** lateral (YZ); **3:** superior (XZ); **4:** isométrica.
- **Arrastar botão esquerdo:** orbitar câmera em azimute/elevação, com restrição vertical para evitar inversão.
- **Arrastar botão direito:** deslocar a cena na tela (*pan*).
- **Q / E** ou **setas esquerda/direita:** girar azimute.
- **Setas cima/baixo:** modificar elevação.
- **Z/X / roda:** zoom; **W/S:** espessura; **C:** mapa de cores; **T:** linhas/tubos; **R:** redefinir.

Os arquivos `tree3D*.vtk` possuem coordenadas X/Y/Z realmente distintas. A aplicação usa **teste de profundidade** para ocultação dos vasos, **normais de superfície** e iluminação fixa para os tubos, câmera em posições distintas e duas matrizes de projeção. A representação 2D anterior continua disponível sem alterações de finalidade.

## Roteiro de demonstração

1. **F1:** carregue os seis VTK 2D por A/D, confira pontos/segmentos/raios e teste translação, rotação, zoom, cor e espessura.
2. **F7:** carregue os seis VTK 3D por A/D. Gire usando o mouse, alterne **P** entre perspectiva e ortográfica, teste vistas **1/2/3/4**, tubos/linhas **T** e atributos **C/W/S**.
3. **F2:** mostre os pixels de Bresenham em linhas com inclinações diferentes (A/D).
4. **F3:** demonstre Scanline Fill em polígonos côncavos.
5. **F4:** compare serrilhado e suavização por supersampling 8×8 em software.
6. **F5:** use segmentos da árvore 2D para mostrar recorte antes/depois e alternar H/B.
7. **F6:** mostre antes/depois do recorte de um polígono pela janela retangular.
8. Explique, usando `docs/NOTAS_TECNICAS.md`, o que é algoritmo próprio e o que é recurso da API OpenGL.

## Testes automáticos

Sem necessitar de GLFW, GPU ou janela:

```bash
python -m unittest discover -s tests -v
```

São **18 testes**: 14 testes anteriores (Bresenham, Scanline, SSAA, clipping e os seis VTK 2D) e quatro novos (seis VTK 3D, bases ortonormais da malha, vistas predefinidas e rejeição de arquivo 2D no processamento 3D). A equivalência dos dois algoritmos de recorte é verificada com 2.000 linhas aleatórias. **Os testes não substituem a execução visual numa máquina Windows com driver OpenGL.**

## Implementações próprias e funcionalidades da biblioteca

**Implementadas em Python:** leitor de VTK ASCII/POLYDATA, associação de `CELL_DATA/SCALARS raio` às linhas, normalização da geometria 3D, geração do referencial perpendicular por produto vetorial, construção das superfícies cilíndricas por ângulos, cálculo dos raios e cores, enquadramento, Bresenham, Scanline Fill, supersampling 8×8, Cohen–Sutherland, Liang–Barsky e Sutherland–Hodgman.

**Fornecidas por GLFW/OpenGL:** janela, eventos, projeção por matrizes (ortográfica/perspectiva), operações de transformação da câmera, teste de profundidade, iluminação por normais, desenho das primitivas finais e MSAA de hardware quando disponível. As malhas cilíndricas são compiladas em **display lists OpenGL** para acelerar o desenho de muitos vasos. Isso exige um contexto de compatibilidade (versão base 2.1).

**Limitações:** leitura de VTK **legado ASCII POLYDATA**, não binário; recortes e rasterizações didáticas demonstrados em cenas **2D** (incluindo segmentos CCO projetados em XY), enquanto F7 exibe o volume 3D; Sutherland–Hodgman usa janela de recorte retangular convexa; Weiler–Atherton e Cyrus–Beck são discutidos, mas não implementados (como permitido). O exemplo F4 em software funciona mesmo se MSAA não estiver disponível.

## Situação dos entregáveis acadêmicos

O código, os 12 VTK, testes e notas técnicas estão incluídos. O arquivo `report/relatorio.tex` já acompanha o pacote e utiliza `\graphicspath{{capturas/}}`. **Ainda é preciso acrescentar as 11 imagens PNG em `report/capturas/`, compilar e inserir `report/relatorio.pdf`.** Também é necessário preparar `presentation/apresentacao.tex`, `presentation/apresentacao.pdf` e os arquivos auxiliares da apresentação. Consulte `docs/COMO_FINALIZAR_ENTREGA.md`.

Antes da entrega, preencha os nomes do grupo e confirme as versões efetivamente instaladas com `python -m pip freeze`. Não inclua ambientes virtuais, caches nem dependências instaladas no ZIP final.
