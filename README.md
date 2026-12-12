# Renderizador Markdown PDF

Convierte Markdown a PDF o HTML en local. Admite tablas, bloques de código con
resaltado, imágenes locales y diagramas Mermaid. Incluye PDF continuo y
paginación A4, con temas `paper`, `minimal` y `report`.

## Instalar

Se necesitan Python, Node.js y un navegador Chromium compatible instalado,
como Chrome o Edge. Instala las dependencias en un entorno Python aislado y
usa el lockfile de Node:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r 07_Codigo/requirements.txt
npm ci --prefix 07_Codigo --ignore-scripts
```

En Windows usa `.venv/Scripts/python.exe` en lugar de `.venv/bin/python`.

## Usar

```bash
.venv/bin/python 07_Codigo/md2pdf.py documento.md
.venv/bin/python 07_Codigo/md2pdf.py documento.md --paged
.venv/bin/python 07_Codigo/md2pdf.py documento.md -o documento.html
```

El modo continuo crea `documento.pdf` y el paginado `documento_paged.pdf`.
El programa conserva el Markdown original y rechaza destinos existentes.
El renderizado usa un contexto de navegador sin red y bloquea scripts del
documento. Las imágenes deben estar dentro de la carpeta del Markdown o en
sus subcarpetas.

## Pruebas

```bash
.venv/bin/python -m unittest discover -s Tests -v
```

## Licencia

El código propio se distribuye bajo [MIT](LICENSE). Los componentes de
terceros conservan sus respectivas licencias:

| Componente | Licencia y origen |
| --- | --- |
| Mermaid 12.4.1 | [Licencia MIT del paquete distribuido](07_Codigo/vendor/licenses/mermaid-12.4.1.txt). Se incluye el bundle oficial de npm con sus avisos incorporados. La [licencia de Mermaid 11.17.2](07_Codigo/vendor/licenses/mermaid-11.17.2.txt) se conserva por la versión anterior del historial. |
| Pygments 2.20.0 | [BSD-2-Clause](07_Codigo/vendor/licenses/pygments.txt). El CSS incluido se genera con el tema `friendly`. |
| Playwright Core 1.62.1 | [Apache-2.0](https://github.com/microsoft/playwright/blob/main/LICENSE). Se instala mediante npm. |
