# Como finalizar a entrega do TP1 CCO

Este arquivo ZIP é uma **base organizada**, NÃO é a entrega final.

1. Coloque estas 11 capturas em `report/capturas/`:
   - 01_arvore_2D.png
   - 02_transformacoes_2D.png
   - 03_arvore_3D_perspectiva.png
   - 04_arvore_3D_ortografica.png
   - 05_vistas_3D.png
   - 06_bresenham.png
   - 07_scanline.png
   - 08_antialiasing.png
   - 09_cohen_sutherland.png
   - 10_liang_barsky.png
   - 11_sutherland_hodgman.png
2. Compile `report/relatorio.tex` (pdfLaTeX duas vezes) e salve `report/relatorio.pdf` no mesmo diretório.
3. Inclua `presentation/apresentacao.tex` e `presentation/apresentacao.pdf`, com imagens e auxiliares necessários à compilação em `presentation/figures/`. O professor pede apresentação LATEX/Beamer.
4. Substitua `[ATUALIZE COM OS NOMES DO GRUPO]` em `README.md`; confirme autores no relatório e apresentação.
5. Verifique que o programa, relatórios e apresentações abrem e compilam. Mantenha `main.py`, `src/`, `data/` e `requirements.txt` juntos.
6. Exclua __pycache__, .pyc, .venv, caches e arquivos de compilação .aux/.log/.out. Não inclua pacotes instalados.
7. Renomeie a pasta principal para `Grupo_XX` se souber o número do grupo, conforme sugestão do enunciado, e compacte essa pasta inteira em ZIP.

A execução no Windows pode ser feita com `py -m pip install -r requirements.txt` e `py main.py`.
O vídeo/GIF é opcional, se a demonstração dinâmica for relevante.
