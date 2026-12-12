import argparse
import base64
import html
import mimetypes
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path
import tempfile
from html_safety import passive_html

from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name, TextLexer


VENDOR_MERMAID_PATH = Path(__file__).resolve().parent / "vendor" / "mermaid.min.js"
VENDOR_PYGMENTS_CSS_PATH = Path(__file__).resolve().parent / "vendor" / "pygments.css"
PLAYWRIGHT_HELPER_PATH = Path(__file__).resolve().parent / "playwright_pdf.cjs"


THEMES = {
    "paper": {
        "page_bg": "#ffffff",
        "fg": "#1f2328",
        "muted": "#59636e",
        "border": "#d0d7de",
        "code_bg": "#f6f8fa",
        "quote_fg": "#57606a",
        "quote_border": "#d0d7de",
        "link": "#0969da",
        "font_family": '"Segoe UI", Arial, sans-serif',
        "body_font_size": "15px",
        "line_height": "1.6",
        "max_width": "172mm",
        "body_padding": "36px 44px",
        "print_padding": "20px 26px",
        "h1_size": "2em",
        "h2_size": "1.5em",
        "h3_size": "1.25em",
        "heading_transform": "none",
        "heading_weight": "700",
        "h1_border": "1px solid var(--border)",
        "h2_border": "1px solid var(--border)",
        "pre_border_radius": "8px",
        "code_radius": "6px",
        "blockquote_width": "4px",
    },
    "minimal": {
        "page_bg": "#ffffff",
        "fg": "#202124",
        "muted": "#5f6368",
        "border": "#e5e7eb",
        "code_bg": "#f8f9fb",
        "quote_fg": "#4b5563",
        "quote_border": "#d1d5db",
        "link": "#0f6cbd",
        "font_family": '"Georgia", "Times New Roman", serif',
        "body_font_size": "16px",
        "line_height": "1.7",
        "max_width": "168mm",
        "body_padding": "44px 56px",
        "print_padding": "24px 28px",
        "h1_size": "2.2em",
        "h2_size": "1.55em",
        "h3_size": "1.2em",
        "heading_transform": "none",
        "heading_weight": "600",
        "h1_border": "0",
        "h2_border": "0",
        "pre_border_radius": "4px",
        "code_radius": "4px",
        "blockquote_width": "3px",
    },
    "report": {
        "page_bg": "#f7f4ee",
        "fg": "#1f1a17",
        "muted": "#645b52",
        "border": "#d8cfc4",
        "code_bg": "#efe7db",
        "quote_fg": "#5e554d",
        "quote_border": "#bfae9a",
        "link": "#8c3b2a",
        "font_family": '"Aptos", "Segoe UI", Arial, sans-serif',
        "body_font_size": "15px",
        "line_height": "1.65",
        "max_width": "170mm",
        "body_padding": "40px 52px",
        "print_padding": "24px 30px",
        "h1_size": "2.3em",
        "h2_size": "1.55em",
        "h3_size": "1.22em",
        "heading_transform": "uppercase",
        "heading_weight": "700",
        "h1_border": "2px solid var(--border)",
        "h2_border": "1px solid var(--border)",
        "pre_border_radius": "10px",
        "code_radius": "5px",
        "blockquote_width": "5px",
    },
}


HTML_TEMPLATE = """<!doctype html>
<html lang="es">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{title}</title>
    <style>
{pygments_css}

        @page {{
            {page_size_css}
            margin: 10mm;
        }}

        :root {{
            --fg: {fg};
            --muted: {muted};
            --border: {border};
            --code-bg: {code_bg};
            --quote-fg: {quote_fg};
            --quote-border: {quote_border};
            --link: {link};
        }}

        html, body {{
            margin: 0;
            padding: 0;
            background: {page_bg};
            color: var(--fg);
            font-family: {font_family};
            font-size: {body_font_size};
            line-height: {line_height};
        }}

        .markdown-body {{
            box-sizing: border-box;
            max-width: {max_width};
            margin: 0 auto;
            padding: {body_padding};
        }}

        h1, h2, h3, h4, h5, h6 {{
            margin-top: 1.5em;
            margin-bottom: 0.6em;
            line-height: 1.25;
            font-weight: {heading_weight};
            text-transform: {heading_transform};
            letter-spacing: 0.02em;
        }}

        h1 {{
            font-size: {h1_size};
            padding-bottom: 0.3em;
            border-bottom: {h1_border};
        }}

        h2 {{
            font-size: {h2_size};
            padding-bottom: 0.25em;
            border-bottom: {h2_border};
        }}

        h3 {{
            font-size: {h3_size};
        }}

        figure {{
            margin: 0 0 16px 0;
        }}

        figure.centered-image {{
            text-align: center;
        }}

        figure.centered-image img,
        img.centered-image {{
            display: block;
            margin: 0 auto;
        }}

        img {{
            max-width: 100%;
            height: auto;
            vertical-align: middle;
        }}

        .mermaid {{
            margin: 18px 0;
            padding: 14px;
            border: 1px solid var(--border);
            border-radius: 8px;
            background: #ffffff;
            overflow-x: auto;
            text-align: center;
        }}

        .mermaid svg {{
            max-width: 100%;
            height: auto;
        }}

        p, ul, ol, pre, table, blockquote {{
            margin-top: 0;
            margin-bottom: 16px;
        }}

        ul, ol {{
            padding-left: 2em;
        }}

        ul.task-list {{
            list-style: none;
            padding-left: 0;
        }}

        ul.task-list li {{
            display: flex;
            align-items: flex-start;
            gap: 10px;
            margin-bottom: 8px;
        }}

        .task-box {{
            font-family: "Segoe UI Symbol", "Arial Unicode MS", sans-serif;
            font-size: 1.05em;
            line-height: 1.4;
            width: 1.2em;
            flex: 0 0 1.2em;
        }}

        .task-text {{
            flex: 1 1 auto;
        }}

        li > p {{
            margin-bottom: 8px;
        }}

        code {{
            font-family: Consolas, "Courier New", monospace;
            background: var(--code-bg);
            padding: 0.15em 0.35em;
            border-radius: {code_radius};
            font-size: 0.92em;
        }}

        pre {{
            background: linear-gradient(180deg, #f7fbff 0%, var(--code-bg) 100%);
            border: 1px solid var(--border);
            border-left: 4px solid #4f8cff;
            border-radius: {pre_border_radius};
            padding: 14px 16px 14px 14px;
            overflow-wrap: anywhere;
            white-space: pre-wrap;
            position: relative;
            box-shadow: 0 1px 0 rgba(15, 23, 42, 0.02);
        }}

        pre code {{
            background: transparent;
            padding: 0;
            border-radius: 0;
            color: {fg};
        }}

        .code-lang {{
            display: flex;
            width: fit-content;
            align-items: center;
            gap: 6px;
            margin-bottom: 10px;
            padding: 3px 10px;
            border: 1px solid var(--border);
            border-radius: 999px;
            background: #eef5ff;
            font-family: Consolas, "Courier New", monospace;
            font-size: 0.8em;
            color: #285cc9;
            text-transform: uppercase;
            letter-spacing: 0.06em;
        }}

        blockquote {{
            color: var(--quote-fg);
            border-left: {blockquote_width} solid var(--quote-border);
            border-top: 1px solid var(--border);
            border-right: 1px solid var(--border);
            border-bottom: 1px solid var(--border);
            padding-left: 16px;
            padding-right: 16px;
            padding-top: 12px;
            padding-bottom: 12px;
            background: #ffffff;
        }}

        table {{
            border-collapse: collapse;
            width: 100%;
            font-size: 0.95em;
        }}

        th, td {{
            border: 1px solid var(--border);
            padding: 8px 10px;
            text-align: left;
            vertical-align: top;
        }}

        th {{
            background: #fafafa;
            font-weight: 700;
        }}

        .highlight {{
            background: transparent;
        }}

        table img {{
            margin: 0 auto;
        }}

        a {{
            color: var(--link);
            text-decoration: none;
        }}

        a:hover {{
            text-decoration: underline;
        }}

        hr {{
            border: 0;
            border-top: 1px solid var(--border);
            margin: 24px 0;
        }}

        @media print {{
            .markdown-body > :first-child {{ margin-top: 0; }}
            .markdown-body > :last-child {{ margin-bottom: 0; }}
            pre, blockquote, .mermaid {{ break-inside: avoid; }}
            .markdown-body {{
                max-width: {max_width};
                padding: {print_padding};
            }}
        }}
    </style>
</head>
<body id="doc-body">
    <article id="doc-content" class="markdown-body">
{content}
    </article>
    <script>
        (function () {{
            function measure() {{
                var body = document.getElementById("doc-body");
                var content = document.getElementById("doc-content");
                if (!body || !content) {{
                    return;
                }}
                var height = Math.max(
                    body.scrollHeight,
                    body.offsetHeight,
                    content.scrollHeight,
                    content.offsetHeight,
                    document.documentElement.scrollHeight,
                    document.documentElement.offsetHeight
                );
                body.setAttribute("data-render-height", String(height));
            }}
            window.addEventListener("load", function () {{
                measure();
                window.setTimeout(measure, 50);
                window.setTimeout(measure, 150);
            }});
        }})();
    </script>
</body>
</html>
"""


def detect_environment():
    system = platform.system().lower()
    return {
        "system": platform.system(),
        "platform": sys.platform,
        "machine": platform.machine(),
        "termux": bool(os.environ.get("TERMUX_VERSION")) or sys.platform == "android",
        "windows": system == "windows",
        "linux": system == "linux",
        "macos": system == "darwin",
    }


def find_browser():
    env = detect_environment()
    candidates = []

    if env["windows"]:
        candidates.extend(
            [
                shutil.which("msedge"),
                shutil.which("chrome"),
                r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
                r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            ]
        )
    elif env["macos"]:
        candidates.extend(
            [
                shutil.which("google-chrome"),
                shutil.which("chromium"),
                "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
                "/Applications/Chromium.app/Contents/MacOS/Chromium",
            ]
        )
    else:
        candidates.extend(
            [
                "/data/data/com.termux/files/usr/lib/chromium/chrome",
                shutil.which("chromium"),
                shutil.which("chromium-browser"),
                shutil.which("google-chrome"),
                shutil.which("google-chrome-stable"),
                shutil.which("chrome"),
                shutil.which("msedge"),
            ]
        )

    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return candidate

    hint = "Windows: Edge/Chrome. Linux: Chromium/Chrome. macOS: Chrome/Edge/Chromium."
    if env["termux"]:
        hint = (
            "Termux/Android no trae un navegador headless listo para imprimir PDF. "
            "Instala Chromium/Chrome en un entorno Linux/Windows, o usa --output *.html para validar el render."
        )

    raise FileNotFoundError(
        "No se encontro un navegador compatible para exportar PDF.\n"
        f"Entorno detectado: {env['system']} ({env['platform']}, {env['machine']})\n"
        f"Se probaron Edge/Chrome/Chromium en PATH y rutas comunes. {hint}"
    )


def inline_local_image(src, base_dir: Path | None):
    if not base_dir:
        return src
    if src.startswith('data:image/'):
        return src
    if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", src):
        raise ValueError('Imagen remota o URL de archivo no permitida')

    image_path = (base_dir / src).resolve()
    if not image_path.is_relative_to(base_dir.resolve()):
        raise ValueError('Imagen fuera de la carpeta del documento')
    if not image_path.exists() or not image_path.is_file():
        return src

    mime_type, _ = mimetypes.guess_type(image_path.name)
    if not mime_type:
        raise ValueError('Tipo de imagen desconocido')
    if not mime_type.startswith('image/') or image_path.stat().st_size > 10_000_000:
        raise ValueError('Imagen no admitida o demasiado grande')

    return f"data:{mime_type};base64,{base64.b64encode(image_path.read_bytes()).decode('ascii')}"


def convert_inline(text, base_dir: Path | None = None):
    escaped = html.escape(text, quote=False)
    escaped = re.sub(
        r"!\[([^\]]*)\]\(([^)\s]+)(?:\s+\"([^\"]+)\")?\)",
        lambda m: '<img src="{}" alt="{}"{}>'.format(
            html.escape(inline_local_image(m.group(2), base_dir), quote=True),
            html.escape(m.group(1), quote=True),
            f' title="{html.escape(m.group(3), quote=True)}"' if m.group(3) else "",
        ),
        escaped,
    )
    escaped = re.sub(r"`([^`]+)`", lambda m: f"<code>{m.group(1)}</code>", escaped)
    escaped = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", lambda m: f'<a href="{html.escape(m.group(2), quote=True)}">{m.group(1)}</a>', escaped)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", escaped)
    return escaped


def split_table_row(line):
    text = line.strip()
    if text.startswith("|"):
        text = text[1:]
    if text.endswith("|"):
        text = text[:-1]
    return [cell.strip() for cell in text.split("|")]


def is_table_separator(line):
    cells = split_table_row(line)
    if not cells:
        return False

    for cell in cells:
        if not re.fullmatch(r":?-{3,}:?", cell.replace(" ", "")):
            return False

    return True


def render_table(table_lines, base_dir: Path | None = None):
    headers = split_table_row(table_lines[0])
    body_lines = table_lines[2:]
    parts = ["<table>", "<thead>", "<tr>"]

    for header in headers:
        parts.append(f"<th>{convert_inline(header, base_dir)}</th>")

    parts.extend(["</tr>", "</thead>"])

    if body_lines:
        parts.append("<tbody>")
        for line in body_lines:
            parts.append("<tr>")
            for cell in split_table_row(line):
                parts.append(f"<td>{convert_inline(cell, base_dir)}</td>")
            parts.append("</tr>")
        parts.append("</tbody>")

    parts.append("</table>")
    return "\n".join(parts)


def inline_local_images_in_html(html_text, base_dir: Path | None):
    if not base_dir:
        return html_text

    def replace(match):
        prefix = match.group(1)
        src = match.group(2)
        suffix = match.group(3)
        inlined = inline_local_image(src, base_dir)
        return f'<img{prefix}src="{html.escape(inlined, quote=True)}"{suffix}>'

    return re.sub(r'<img([^>]*?)\bsrc="([^"]+)"([^>]*)>', replace, html_text, flags=re.IGNORECASE)


def load_pygments_css():
    if not VENDOR_PYGMENTS_CSS_PATH.exists():
        raise FileNotFoundError(f"Missing vendored Pygments CSS: {VENDOR_PYGMENTS_CSS_PATH}")
    return VENDOR_PYGMENTS_CSS_PATH.read_text(encoding="utf-8")


_HIGHLIGHTER = HtmlFormatter(nowrap=True)


def highlight_code(code_text, language):
    if not language:
        lexer = TextLexer()
        lang_class = "language-plaintext"
    else:
        try:
            lexer = get_lexer_by_name(language, stripall=False)
            lang_class = f"language-{re.sub(r'[^a-z0-9_-]+', '-', language.lower())}"
        except Exception:
            lexer = TextLexer()
            lang_class = f"language-{re.sub(r'[^a-z0-9_-]+', '-', language.lower())}"

    return lang_class, highlight(code_text, lexer, _HIGHLIGHTER)


def markdown_to_html(markdown_text, base_dir: Path | None = None):
    lines = markdown_text.splitlines()
    parts = []
    paragraph = []
    in_code = False
    code_lines = []
    code_language = ""
    in_ul = False
    in_ol = False
    in_task_list = False
    in_blockquote = False
    quote_lines = []
    pending_table = []
    pending_raw_html = []

    def flush_paragraph():
        nonlocal paragraph
        if paragraph:
            parts.append(f"<p>{convert_inline(' '.join(paragraph).strip(), base_dir)}</p>")
            paragraph = []

    def flush_lists():
        nonlocal in_ul, in_ol, in_task_list
        if in_ul:
            parts.append("</ul>")
            in_ul = False
        if in_ol:
            parts.append("</ol>")
            in_ol = False
        if in_task_list:
            parts.append("</ul>")
            in_task_list = False

    def flush_quote():
        nonlocal in_blockquote, quote_lines
        if in_blockquote:
            content = " ".join(quote_lines).strip()
            parts.append(f"<blockquote><p>{convert_inline(content, base_dir)}</p></blockquote>")
            in_blockquote = False
            quote_lines = []

    def flush_table():
        nonlocal pending_table
        if pending_table:
            parts.append(render_table(pending_table, base_dir))
            pending_table = []

    def flush_raw_html():
        nonlocal pending_raw_html
        if pending_raw_html:
            parts.append("\n".join(pending_raw_html))
            pending_raw_html = []

    for raw_line in lines:
        line = raw_line.rstrip("\n")
        stripped = line.strip()

        if in_code:
            if stripped.startswith("```"):
                if code_language == "mermaid":
                    parts.append(f'<div class="mermaid">{html.escape(chr(10).join(code_lines))}</div>')
                else:
                    code_text = chr(10).join(code_lines)
                    lang_class, highlighted = highlight_code(code_text, code_language)
                    lang_html = f'<div class="code-lang">{html.escape(code_language)}</div>' if code_language else ""
                    parts.append(f'<div class="highlight"><pre>{lang_html}<code class="{lang_class}">{highlighted}</code></pre></div>')
                in_code = False
                code_lines = []
                code_language = ""
            else:
                code_lines.append(line)
            continue

        if pending_raw_html and not stripped.startswith("<"):
            flush_raw_html()

        if stripped.startswith("```"):
            flush_paragraph()
            flush_lists()
            flush_quote()
            flush_table()
            flush_raw_html()
            in_code = True
            code_lines = []
            code_language = stripped[3:].strip()
            continue

        if not stripped:
            flush_paragraph()
            flush_lists()
            flush_quote()
            flush_table()
            flush_raw_html()
            continue

        if stripped in {"---", "***", "___"}:
            flush_paragraph()
            flush_lists()
            flush_quote()
            flush_table()
            flush_raw_html()
            parts.append("<hr>")
            continue

        heading_match = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        if heading_match:
            flush_paragraph()
            flush_lists()
            flush_quote()
            flush_table()
            flush_raw_html()
            level = len(heading_match.group(1))
            parts.append(f"<h{level}>{convert_inline(heading_match.group(2).strip(), base_dir)}</h{level}>")
            continue

        if stripped.startswith("<"):
            flush_paragraph()
            flush_lists()
            flush_quote()
            flush_table()
            pending_raw_html.append(line)
            continue

        if "|" in stripped:
            pending_table.append(stripped)
            if len(pending_table) == 2 and not is_table_separator(pending_table[1]):
                first_line = pending_table.pop(0)
                pending_table = []
                paragraph.append(first_line)
            continue
        else:
            flush_table()

        if stripped.startswith(">"):
            flush_paragraph()
            flush_lists()
            in_blockquote = True
            quote_lines.append(stripped[1:].strip())
            continue
        else:
            flush_quote()

        task_match = re.match(r"^(?:[-*]|\d+\.)\s+\[([ xX])\]\s+(.*)$", stripped)
        if task_match:
            flush_paragraph()
            if in_ul:
                parts.append("</ul>")
                in_ul = False
            if in_ol:
                parts.append("</ol>")
                in_ol = False
            if not in_task_list:
                parts.append('<ul class="task-list">')
                in_task_list = True
            checked = task_match.group(1).lower() == "x"
            symbol = "☑" if checked else "☐"
            text = convert_inline(task_match.group(2).strip(), base_dir)
            parts.append(f'<li><span class="task-box">{symbol}</span><span class="task-text">{text}</span></li>')
            continue

        ul_match = re.match(r"^[-*]\s+(.*)$", stripped)
        if ul_match:
            flush_paragraph()
            if in_ol:
                parts.append("</ol>")
                in_ol = False
            if in_task_list:
                parts.append("</ul>")
                in_task_list = False
            if not in_ul:
                parts.append("<ul>")
                in_ul = True
            parts.append(f"<li>{convert_inline(ul_match.group(1).strip(), base_dir)}</li>")
            continue

        ol_match = re.match(r"^\d+\.\s+(.*)$", stripped)
        if ol_match:
            flush_paragraph()
            if in_ul:
                parts.append("</ul>")
                in_ul = False
            if in_task_list:
                parts.append("</ul>")
                in_task_list = False
            if not in_ol:
                parts.append("<ol>")
                in_ol = True
            parts.append(f"<li>{convert_inline(ol_match.group(1).strip(), base_dir)}</li>")
            continue

        paragraph.append(stripped)

    flush_paragraph()
    flush_lists()
    flush_quote()
    flush_table()
    flush_raw_html()

    if in_code:
        if code_language == "mermaid":
            parts.append(f'<div class="mermaid">{html.escape(chr(10).join(code_lines))}</div>')
        else:
            code_text = chr(10).join(code_lines)
            lang_class, highlighted = highlight_code(code_text, code_language)
            lang_html = f'<div class="code-lang">{html.escape(code_language)}</div>' if code_language else ""
            parts.append(f'<div class="highlight"><pre>{lang_html}<code class="{lang_class}">{highlighted}</code></pre></div>')

    return "\n".join(parts)


def build_html(
    markdown_file: Path,
    theme_name: str,
    page_height_mm: int,
    html_file: Path | None = None,
    mode: str = "continuous",
) -> Path:
    if theme_name not in THEMES:
        valid = ", ".join(sorted(THEMES.keys()))
        raise ValueError(f"Tema no soportado: {theme_name}. Temas disponibles: {valid}")

    html_file = html_file or markdown_file.with_suffix(".render.html")
    markdown_text = markdown_file.read_text(encoding="utf-8")
    content = markdown_to_html(markdown_text, markdown_file.parent)
    content = inline_local_images_in_html(content, markdown_file.parent)
    theme = dict(THEMES[theme_name])
    if mode == 'paged':
        # Los margenes A4 ya los aporta la pagina; evitar padding vertical duplicado.
        theme['print_padding'] = '0'
    html_text = HTML_TEMPLATE.format(
        title=html.escape(markdown_file.stem),
        content=content,
        pygments_css=load_pygments_css(),
        page_size_css="size: A4;" if mode == "paged" else "",
        **theme,
    )
    with html_file.open('x', encoding='utf-8') as stream:
        stream.write(passive_html(html_text))
    return html_file


def render_pdf_playwright(
    html_file: Path,
    output_file: Path,
    chromium_path: str,
    timeout: int,
    mode: str = "continuous",
):
    if not PLAYWRIGHT_HELPER_PATH.exists():
        raise FileNotFoundError(f"No existe el helper de Playwright: {PLAYWRIGHT_HELPER_PATH}")
    if not VENDOR_MERMAID_PATH.exists():
        raise FileNotFoundError(f"No existe el bundle vendorizado de Mermaid: {VENDOR_MERMAID_PATH}")

    command = [
        "node",
        str(PLAYWRIGHT_HELPER_PATH),
        str(html_file.resolve()),
        str(output_file.resolve()),
        chromium_path,
        str(VENDOR_MERMAID_PATH.resolve()),
        mode,
        str(timeout),
    ]

    completed = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=max(timeout + 120, 180),
        check=False,
        cwd=str(PLAYWRIGHT_HELPER_PATH.parent),
    )

    if completed.returncode != 0:
        raise RuntimeError(
            "Fallo la generacion de PDF con Playwright.\n"
            f"Comando: {' '.join(command)}\n"
            f"STDOUT:\n{completed.stdout}\n"
            f"STDERR:\n{completed.stderr}"
        )


def convert(markdown_path: Path, output_path: Path, timeout: int, theme: str, mode: str):
    if not markdown_path.exists():
        raise FileNotFoundError(f"No existe el archivo markdown: {markdown_path}")

    if output_path.exists():
        raise FileExistsError('El destino ya existe; elegir otro nombre')
    if output_path.suffix.lower() not in {'.html', '.htm', '.pdf'}:
        raise ValueError('Salida debe ser PDF o HTML')
    output_path.parent.mkdir(parents=True, exist_ok=True)
    html_only = output_path.suffix.lower() in {'.html', '.htm'}
    if html_only:
        return build_html(markdown_path, theme, 297, output_path, mode)
    with tempfile.TemporaryDirectory(prefix='sebra-md2pdf-') as temp:
        html_file = build_html(markdown_path, theme, 297, Path(temp) / 'render.html', mode)
        temporary_pdf = Path(temp) / 'render.pdf'
        render_pdf_playwright(html_file, temporary_pdf, find_browser(), timeout, mode)
        with output_path.open('xb') as stream:
            stream.write(temporary_pdf.read_bytes())
    return output_path


def derive_output_path(markdown_path: Path, output_arg: str | None, mode: str, mode_explicit: bool) -> Path:
    if output_arg:
        return Path(output_arg).resolve()

    if mode_explicit and mode == "paged":
        return markdown_path.with_name(f"{markdown_path.stem}_paged.pdf")

    return markdown_path.with_suffix(".pdf")


def self_test():
    sample = """# MD2PDF smoke test

Markdown paragraph with a [link](https://example.com), **bold**, *italic* and `inline code`.

| Campo | Valor |
| --- | --- |
| Uno | Dos |

<figure class="centered-image">
  <img src="imagenes/robot.png" alt="robot" width="160">
  <figcaption>Figura centrada</figcaption>
</figure>

<table>
  <tr>
    <td><img src="imagenes/robot.png" alt="robot chico" width="72"></td>
    <td><img src="imagenes/robot.png" alt="robot mediano" width="120"></td>
  </tr>
</table>

```mermaid
flowchart LR
    A[Markdown] --> B[HTML]
    B --> C[PDF]
```

<svg width="120" height="60" viewBox="0 0 120 60" xmlns="http://www.w3.org/2000/svg">
  <rect x="1" y="1" width="118" height="58" fill="white" stroke="black"/>
  <text x="12" y="36" font-size="18">SVG</text>
</svg>
"""
    rendered = markdown_to_html(sample)
    assert "<table>" in rendered
    assert rendered.count("<table>") >= 2
    assert "<svg" in rendered
    assert 'class="mermaid"' in rendered
    assert '<figure class="centered-image">' in rendered
    assert rendered.count("<img") >= 3
    env = detect_environment()
    print(f"OK parser + env: {env['system']} / {env['platform']}")


def parse_args():
    parser = argparse.ArgumentParser(
        description="Convierte un archivo Markdown a PDF usando Playwright + Chromium."
    )
    parser.add_argument(
        "markdown",
        nargs="?",
        default="readme.md",
        help="Ruta al archivo markdown. Por defecto: readme.md",
    )
    parser.add_argument(
        "-o",
        "--output",
        help="Ruta del PDF de salida. Por defecto: mismo nombre del markdown con extension .pdf",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=30,
        help="Timeout en segundos para la impresion a PDF. Por defecto: 30",
    )
    parser.add_argument(
        "--theme",
        default="paper",
        choices=sorted(THEMES.keys()),
        help="Tema visual del PDF. Por defecto: paper",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Ejecuta una prueba rapida del parser y la deteccion de entorno.",
    )
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument(
        "--continuous",
        action="store_true",
        help="Exporta como una sola hoja continua.",
    )
    mode_group.add_argument(
        "--paged",
        action="store_true",
        help="Exporta como documento paginado en A4.",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    if args.self_test:
        self_test()
        return 0
    markdown_path = Path(args.markdown).resolve()
    mode_explicit = args.continuous or args.paged
    mode = "paged" if args.paged else "continuous"
    output_path = derive_output_path(markdown_path, args.output, mode, mode_explicit)

    result = convert(markdown_path, output_path, args.timeout, args.theme, mode)
    if output_path.suffix.lower() in {".html", ".htm"}:
        print(f"HTML generado: {result}")
    else:
        print(f"PDF generado: {output_path}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"Error de exportacion: {type(exc).__name__}; revisar configuracion local.", file=sys.stderr)
        sys.exit(1)
