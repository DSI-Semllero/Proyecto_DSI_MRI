"""
Genera PDFs con estilos desde los archivos Markdown de cada guía.
Uso: python build_pdfs.py
"""

import re
import markdown
from html import unescape, escape
from xhtml2pdf import pisa
from pathlib import Path

BASE = Path(__file__).parent

GUIDES = [
    {
        # Manuel — pastel azul/celeste
        "md":  BASE / "manuel_guide.md",
        "pdf": BASE / "manuel_guide.pdf",
        "accent":            "#3b82f6",   # borde h1/h2
        "heading_color":     "#1d4ed8",   # color texto h1/h2
        "h3_color":          "#1e40af",
        "bg_pre":            "#e8f0fe",   # fondo bloques de código
        "fg_pre":            "#1e293b",   # texto bloques de código
        "bg_code_inline":    "#dbeafe",   # fondo código inline
        "fg_code_inline":    "#1d4ed8",   # texto código inline
        "bg_quote":          "#eff6ff",   # fondo blockquote
        "fg_quote":          "#1e40af",
        "border_quote":      "#93c5fd",   # borde izq blockquote
        "bg_table_header":   "#bfdbfe",   # cabecera tabla
        "fg_table_header":   "#1e3a8a",
        "bg_table_even":     "#f0f7ff",
        "link_color":        "#2563eb",
    },
    {
        # Camila — pastel violeta/lavanda
        "md":  BASE / "camila_guide.md",
        "pdf": BASE / "camila_guide.pdf",
        "accent":            "#a855f7",
        "heading_color":     "#6b21a8",
        "h3_color":          "#7e22ce",
        "bg_pre":            "#f0e9ff",
        "fg_pre":            "#1e1b4b",
        "bg_code_inline":    "#ede9fe",
        "fg_code_inline":    "#6d28d9",
        "bg_quote":          "#faf5ff",
        "fg_quote":          "#5b21b6",
        "border_quote":      "#c4b5fd",
        "bg_table_header":   "#ddd6fe",
        "fg_table_header":   "#3b0764",
        "bg_table_even":     "#f5f3ff",
        "link_color":        "#7c3aed",
    },
]

def _format_code_lines(raw: str) -> str:
    """
    Convierte texto plano de un bloque de código en líneas compatibles con xhtml2pdf:
    - Cada línea se separa con <br/>
    - La indentación se preserva con &nbsp;
    """
    code = unescape(raw)
    lines = code.split("\n")
    # Quitar línea final vacía que deja markdown
    while lines and not lines[-1].strip():
        lines.pop()
    result = []
    for line in lines:
        stripped = line.lstrip(" ")
        indent = "\u00a0" * (len(line) - len(stripped))   # espacios no-rompibles
        result.append(indent + escape(stripped))
    return "<br/>".join(result)


def fix_code_blocks(html_content: str) -> str:
    """
    Transforma bloques <pre><code> en <div class="code-block"> compatibles con xhtml2pdf,
    preservando indentación y saltos de línea.
    """
    # Caso 1: codehilite genera <div class="codehilite"><pre>...<code>...</code></pre></div>
    def replace_codehilite(m: re.Match) -> str:
        inner = m.group(1)
        # Eliminar etiquetas span del resaltado de pygments (xhtml2pdf las ignora)
        plain = re.sub(r"<[^>]+>", "", inner)
        return f'<div class="code-block">{_format_code_lines(plain)}</div>'

    html = re.sub(
        r'<div class="codehilite">.*?<code[^>]*>(.*?)</code>.*?</div>',
        replace_codehilite,
        html_content,
        flags=re.DOTALL,
    )

    # Caso 2: bloque simple <pre><code>...</code></pre>
    def replace_pre(m: re.Match) -> str:
        return f'<div class="code-block">{_format_code_lines(m.group(1))}</div>'

    html = re.sub(
        r"<pre><code[^>]*>(.*?)</code></pre>",
        replace_pre,
        html,
        flags=re.DOTALL,
    )

    return html


MD_EXTENSIONS = [
    "extra",        # tablas, listas de tareas, bloques de código con ~~~
    "toc",          # tabla de contenidos
    "nl2br",        # saltos de línea
    "sane_lists",
    "smarty",
]

def build_css(g: dict) -> str:
    return f"""
@page {{
    size: A4;
    margin: 20mm 20mm 22mm 20mm;
}}

body {{
    font-family: "Segoe UI", "Arial", sans-serif;
    font-size: 13px;
    line-height: 1.75;
    color: #1a1a1a;
    background: #ffffff;
}}

h1 {{
    font-size: 1.9em;
    border-bottom: 3px solid {g["accent"]};
    padding-bottom: 6px;
    color: {g["heading_color"]};
    margin-top: 0.5em;
}}

h2 {{
    font-size: 1.35em;
    border-bottom: 1px solid #e2e8f0;
    padding-bottom: 4px;
    margin-top: 2em;
    color: {g["heading_color"]};
    page-break-after: avoid;
}}

h3 {{
    font-size: 1.1em;
    color: {g["h3_color"]};
    margin-top: 1.5em;
    page-break-after: avoid;
}}

p {{
    margin: 0.6em 0;
}}

a {{
    color: {g["link_color"]};
    text-decoration: none;
}}

/* Código inline */
code {{
    background: {g["bg_code_inline"]};
    padding: 2px 6px;
    border-radius: 4px;
    font-family: "Cascadia Code", "Courier New", monospace;
    font-size: 0.87em;
    color: {g["fg_code_inline"]};
}}

/* Bloques de código — convertidos a div.code-block por fix_code_blocks() */
.code-block {{
    background: {g["bg_pre"]};
    color: {g["fg_pre"]};
    padding: 14px 18px;
    border-radius: 6px;
    border-left: 5px solid {g["accent"]};
    font-family: "Cascadia Code", "Courier New", monospace;
    font-size: 0.8em;
    line-height: 1.6;
    margin: 0.9em 0;
    display: block;
    page-break-inside: avoid;
    white-space: normal;
}}

/* Tablas */
table {{
    border-collapse: collapse;
    width: 100%;
    margin: 1em 0;
    font-size: 0.92em;
    page-break-inside: avoid;
}}

th {{
    background: {g["bg_table_header"]};
    color: {g["fg_table_header"]};
    padding: 8px 12px;
    text-align: left;
    font-weight: 700;
    border: 1px solid {g["accent"]};
}}

td {{
    border: 1px solid #e2e8f0;
    padding: 7px 12px;
    vertical-align: top;
}}

tr:nth-child(even) td {{
    background: {g["bg_table_even"]};
}}

/* Blockquotes */
blockquote {{
    border-left: 4px solid {g["border_quote"]};
    margin: 0.8em 0;
    padding: 8px 16px;
    background: {g["bg_quote"]};
    border-radius: 0 6px 6px 0;
    color: {g["fg_quote"]};
    page-break-inside: avoid;
}}

blockquote p {{
    margin: 0.3em 0;
}}

blockquote strong {{
    color: {g["heading_color"]};
}}

/* Listas */
ul, ol {{
    padding-left: 1.6em;
    margin: 0.5em 0;
}}

li {{
    margin: 3px 0;
}}

.task-list-item {{
    list-style: none;
    margin-left: -1.4em;
}}

hr {{
    border: none;
    border-top: 1px solid #e2e8f0;
    margin: 2em 0;
}}

em    {{ color: #374151; }}
strong {{ color: #111827; }}
"""


def convert(guide: dict):
    print(f"  Leyendo {guide['md'].name} ...")
    md_text = guide["md"].read_text(encoding="utf-8")

    html_body = markdown.markdown(
        md_text,
        extensions=MD_EXTENSIONS,
    )

    # Transformar bloques de código para compatibilidad con xhtml2pdf
    html_body = fix_code_blocks(html_body)

    full_html = f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <style>
    {build_css(guide)}
  </style>
</head>
<body>
{html_body}
</body>
</html>"""

    print(f"  Generando {guide['pdf'].name} ...")
    with open(guide["pdf"], "wb") as pdf_file:
        result = pisa.CreatePDF(
            full_html.encode("utf-8"),
            dest=pdf_file,
            encoding="utf-8",
        )

    if result.err:
        print(f"  ⚠  Advertencias al generar {guide['pdf'].name}: {result.err}")
    else:
        size_kb = guide["pdf"].stat().st_size // 1024
        print(f"  OK  {guide['pdf'].name}  ({size_kb} KB)")


if __name__ == "__main__":
    print("Generando PDFs ...\n")
    for g in GUIDES:
        convert(g)
    print("\nListo. PDFs generados en development_guides/")
