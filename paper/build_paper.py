#!/usr/bin/env python3
"""Build paper.tex and paper.html from paper.md (single source of truth).

No pdflatex/xelatex/pandoc on the build host; paper.pdf is compiled locally
from paper.html with LibreOffice headless (see paper/README.md). The LaTeX
source is complete and compilable where a TeX distribution exists
(graphicx, booktabs, longtable, array, hyperref, microtype, geometry).

Supported Markdown: headings, paragraphs, bold/italic/code, links,
unordered/ordered lists, tables (longtable with proportional p-columns),
figures with captions, fenced code blocks, and a references section.
"""
import html as _html
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
MD = (HERE / "paper.md").read_text(encoding="utf-8")

TITLE = ("Sia Research Lab: Agent-Native Scientific Infrastructure for "
         "Verifiable Research, Reproducibility, and Evidence-Grounded Discovery")

UNICODE_TEX = {
    "—": "---", "–": "--", "·": r"$\cdot$", "−": "-", "×": r"$\times$",
    "≤": r"$\leq$", "≥": r"$\geq$", "≈": r"$\approx$", "°": r"$^\circ$",
    "τ": r"$\tau$", "β": r"$\beta$", "γ": r"$\gamma$", "α": r"$\alpha$",
    "μ": r"$\mu$", "Δ": r"$\Delta$", "Σ": r"$\Sigma$", "√": r"$\sqrt{}$",
    "²": r"$^2$", "³": r"$^3$", "‘": "`", "’": "'", "“": "``", "”": "''",
    "…": r"\ldots{}", "→": r"$\rightarrow$",
}


def blocks(md):
    """Split Markdown into blocks, keeping fenced code intact."""
    out, cur, in_fence = [], [], False
    for line in md.splitlines():
        if line.strip().startswith("```"):
            cur.append(line)
            if in_fence:
                out.append(cur); cur = []
            in_fence = not in_fence
            continue
        if in_fence:
            cur.append(line); continue
        if line.strip() == "":
            if cur:
                out.append(cur); cur = []
        else:
            cur.append(line)
    if cur:
        out.append(cur)
    return out


def inline_tex(t):
    # Protect code spans and links before escaping.
    stash = []
    def keep(s):
        stash.append(s); return f"\x00{len(stash)-1}\x00"
    t = re.sub(r"`([^`]+)`", lambda m: keep(r"\texttt{" + tex_escape(m.group(1)) + "}"), t)
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)",
               lambda m: keep(r"\href{" + m.group(2) + "}{" + tex_escape(m.group(1)) + "}"), t)
    t = tex_escape(t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"\\textbf{\1}", t)
    t = re.sub(r"\*([^*]+)\*", r"\\emph{\1}", t)
    t = re.sub(r"(https?://[^\s)]+)", r"\\url{\1}", t)
    for i, s in enumerate(stash):
        t = t.replace(f"\x00{i}\x00", s)
    return t


def tex_escape(t):
    t = t.replace("\\", r"\textbackslash{}")
    for a, b in [("&", r"\&"), ("%", r"\%"), ("$", r"\$"), ("#", r"\#"),
                 ("_", r"\_"), ("{", r"\{"), ("}", r"\}"), ("~", r"\textasciitilde{}"),
                 ("^", r"\textasciicircum{}")]:
        t = t.replace(a, b)
    for a, b in UNICODE_TEX.items():
        t = t.replace(a, b)
    return t


def inline_html(t):
    stash = []
    def keep(s):
        stash.append(s); return f"\x00{len(stash)-1}\x00"
    t = re.sub(r"`([^`]+)`", lambda m: keep("<code>" + _html.escape(m.group(1)) + "</code>"), t)
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)",
               lambda m: keep(f'<a href="{_html.escape(m.group(2))}">{_html.escape(m.group(1))}</a>'), t)
    t = _html.escape(t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", t)
    t = re.sub(r"(https?://[^\s&lt;)]+)", r'<a href="\1">\1</a>', t)
    for i, s in enumerate(stash):
        t = t.replace(f"\x00{i}\x00", s)
    return t


def is_table(b):
    return len(b) >= 2 and b[0].startswith("|") and set(b[1].replace("|", "").strip()) <= set("-: ")


def table_rows(b):
    rows = []
    for line in b:
        if set(line.replace("|", "").strip()) <= set("-: "):
            continue
        rows.append([c.strip() for c in line.strip().strip("|").split("|")])
    return rows


def col_widths(rows):
    """Proportional widths from mean cell length, floored and normalised."""
    ncol = len(rows[0])
    weights = []
    for j in range(ncol):
        cells = [len(r[j]) if j < len(r) else 0 for r in rows]
        weights.append(max(6.0, min(60.0, sum(cells) / max(1, len(cells)) + 4)))
    total = sum(weights)
    return [w / total for w in weights]


FIG = re.compile(r"^!\[(.*)\]\(([^)]+)\)$")


def list_kind(b):
    if all(re.match(r"^\s*[-*]\s+", ln) or ln.startswith("  ") for ln in b) and \
       any(re.match(r"^\s*[-*]\s+", ln) for ln in b):
        return "ul"
    if all(re.match(r"^\s*\d+\.\s+", ln) or ln.startswith("  ") for ln in b) and \
       any(re.match(r"^\s*\d+\.\s+", ln) for ln in b):
        return "ol"
    return None


def list_items(b, kind):
    pat = r"^\s*[-*]\s+" if kind == "ul" else r"^\s*\d+\.\s+"
    items, cur = [], None
    for ln in b:
        if re.match(pat, ln):
            if cur is not None:
                items.append(cur)
            cur = re.sub(pat, "", ln).strip()
        elif cur is not None:
            cur += " " + ln.strip()
    if cur is not None:
        items.append(cur)
    return items


SKIP_PREFIXES = ("**Yusuf Hany**", "*Yuhan Labs*", "*Building AI", "28 December", "Repository:")


def to_tex(md):
    lines = [
        r"\documentclass[11pt,a4paper]{article}",
        r"\usepackage[margin=2.3cm]{geometry}",
        r"\usepackage{graphicx,booktabs,longtable,array,hyperref,microtype}",
        r"\hypersetup{colorlinks=true,linkcolor=black,urlcolor=blue}",
        r"\setlength{\parskip}{4pt}\setlength{\parindent}{0pt}",
        r"\title{" + inline_tex(TITLE) + "}",
        r"\author{Yusuf Hany \\ \small Yuhan Labs}",
        r"\date{28 December 2026 \\ Sia version 0.3.0"
        r" \textperiodcentered{} Sia Research Protocol (SRP) 1.0}",
        r"\begin{document}", r"\maketitle",
        r"\begin{center}\emph{Building AI that remembers your world and moves your work forward.}\\[2pt]",
        r"Repository: \url{https://github.com/YuhanLabsAI/Sia} \textperiodcentered{} Licence: Apache-2.0\end{center}",
    ]
    skip_title = True
    in_abstract = False
    for b in blocks(md):
        head = b[0]
        if skip_title and head.startswith("# "):
            skip_title = False; continue
        if head.startswith(SKIP_PREFIXES):
            continue
        if head.startswith("```"):
            code = "\n".join(b[1:-1])
            lines += [r"\begin{verbatim}", code, r"\end{verbatim}"]
            continue
        if head.startswith("## Abstract"):
            in_abstract = True; continue
        if in_abstract and not head.startswith("**Keywords:**"):
            lines += [r"\begin{abstract}", inline_tex(" ".join(b)), r"\end{abstract}"]
            in_abstract = False; continue
        if head.startswith("**Keywords:**"):
            lines.append(r"\noindent\textbf{Keywords:} " +
                         inline_tex(" ".join(b).replace("**Keywords:**", "").strip()))
            continue
        m = FIG.match(head)
        if m:
            cap, path = m.group(1), m.group(2)
            lines += [r"\begin{figure}[htbp]\centering",
                      r"\includegraphics[width=\textwidth]{" + path + "}",
                      r"\caption{" + inline_tex(re.sub(r"^Figure \d+\.\s*", "", cap)) + "}",
                      r"\end{figure}"]
            continue
        if head.startswith("## "):
            lines.append(r"\section*{" + inline_tex(head[3:].strip()) + "}")
            if len(b) > 1:
                lines.append(inline_tex(" ".join(b[1:])))
            continue
        if head.startswith("### "):
            lines.append(r"\subsection*{" + inline_tex(head[4:].strip()) + "}")
            if len(b) > 1:
                lines.append(inline_tex(" ".join(b[1:])))
            continue
        kind = list_kind(b)
        if kind:
            env = "itemize" if kind == "ul" else "enumerate"
            lines.append(r"\begin{" + env + "}")
            for it in list_items(b, kind):
                lines.append(r"\item " + inline_tex(it))
            lines.append(r"\end{" + env + "}")
            continue
        if is_table(b):
            rows = table_rows(b)
            widths = col_widths(rows)
            spec = "".join(r">{\raggedright\arraybackslash}p{%.3f\textwidth}" % (w * 0.96)
                           for w in widths)
            lines.append(r"{\footnotesize\setlength{\tabcolsep}{4pt}")
            lines.append(r"\begin{longtable}{" + spec + "}")
            lines.append(r"\toprule " + " & ".join(inline_tex(c) for c in rows[0]) +
                         r" \\ \midrule\endhead")
            lines.append(r"\bottomrule\endfoot")
            for r in rows[1:]:
                r = r + [""] * (len(rows[0]) - len(r))
                lines.append(" & ".join(inline_tex(c) for c in r) + r" \\")
            lines.append(r"\end{longtable}}")
            continue
        lines.append(inline_tex(" ".join(b)))
        lines.append("")
    lines.append(r"\end{document}")
    return "\n".join(lines) + "\n"


CSS = """
@page { size: A4; margin: 1.9cm 2.0cm; }
body { margin: 0; font-family: "DejaVu Serif", Georgia, serif; font-size: 9.6pt;
       line-height: 1.28; text-align: justify; color: #111; }
h1 { font-size: 19pt; text-align: center; line-height: 1.25; }
.author, .meta, .tagline { text-align: center; }
.author { font-size: 12pt; font-weight: bold; }
.tagline { font-style: italic; }
.meta { font-size: 9.5pt; color: #444; }
p { margin: 0 0 6pt 0; }
h2 { margin: 15pt 0 6pt 0; font-size: 13pt; border-bottom: 1px solid #333;
     padding-bottom: 2px; page-break-after: avoid; }
h3 { margin: 11pt 0 5pt 0; font-size: 11pt; page-break-after: avoid; }
ul, ol { margin: 0 0 7pt 0; padding-left: 1.5em; }
li { margin-bottom: 3pt; }
table { border-collapse: collapse; table-layout: fixed; width: 100%;
        margin: 10px 0; font-size: 8.1pt; line-height: 1.22; }
th, td { border: 1px solid #999; padding: 3px 5px; text-align: left;
         vertical-align: top; overflow-wrap: break-word; }
th { background: #eef3f7; }
thead { display: table-header-group; }
tr { page-break-inside: avoid; }
figure { text-align: center; margin: 10px 0; page-break-inside: avoid; }
figure img { width: 88%; }
figcaption { font-size: 8.8pt; color: #333; text-align: left; margin-top: 6px; }
code { font-family: "DejaVu Sans Mono", monospace; font-size: 8.4pt;
       overflow-wrap: anywhere; }
pre { font-family: "DejaVu Sans Mono", monospace; font-size: 8.2pt;
      background: #f4f6f8; border: 1px solid #ccc; padding: 7px 9px;
      white-space: pre-wrap; overflow-wrap: anywhere; }
.abstract { margin: 0 0.8cm; font-size: 9.5pt; }
.refs p { margin: 0 0 6px 0; padding-left: 1.4em; text-indent: -1.4em;
          font-size: 9.3pt; text-align: left; }
a { color: #0b4f8a; text-decoration: none; overflow-wrap: anywhere; }
"""


def to_html(md):
    out = ["<!DOCTYPE html><html><head><meta charset='utf-8'>",
           f"<title>{_html.escape(TITLE)}</title><style>{CSS}</style></head><body>"]
    in_refs = False
    in_abstract = False
    for b in blocks(md):
        head = b[0]
        if head.startswith("# "):
            out.append(f"<h1>{inline_html(head[2:].strip())}</h1>"); continue
        if head.startswith("**Yusuf Hany**"):
            out.append("<p class='author'>Yusuf Hany</p><p class='meta'>Yuhan Labs</p>"); continue
        if head.startswith("*Yuhan Labs*"):
            continue
        if head.startswith("*Building AI"):
            out.append(f"<p class='tagline'>{inline_html(head.strip('*'))}</p>"); continue
        if head.startswith("28 December") or head.startswith("Repository:"):
            out.append(f"<p class='meta'>{inline_html(' '.join(b))}</p>"); continue
        if head.startswith("```"):
            out.append("<pre>" + _html.escape("\n".join(b[1:-1])) + "</pre>"); continue
        if head.startswith("## "):
            title = head[3:].strip()
            if in_refs:
                out.append("</div>"); in_refs = False
            out.append(f"<h2>{inline_html(title)}</h2>")
            in_abstract = (title == "Abstract")
            if title == "References":
                out.append("<div class='refs'>"); in_refs = True
            if len(b) > 1:
                out.append(f"<p>{inline_html(' '.join(b[1:]))}</p>")
            continue
        if head.startswith("### "):
            out.append(f"<h3>{inline_html(head[4:].strip())}</h3>")
            if len(b) > 1:
                out.append(f"<p>{inline_html(' '.join(b[1:]))}</p>")
            continue
        m = FIG.match(head)
        if m:
            src = m.group(2).replace("figures/", "figures/pdf/")
            out.append(f"<figure><img src='{_html.escape(src)}'/>"
                       f"<figcaption>{inline_html(m.group(1))}</figcaption></figure>")
            continue
        kind = list_kind(b)
        if kind:
            out.append(f"<{kind}>" + "".join(
                f"<li>{inline_html(it)}</li>" for it in list_items(b, kind)) + f"</{kind}>")
            continue
        if is_table(b):
            rows = table_rows(b)
            widths = col_widths(rows)
            cg = "<colgroup>" + "".join(
                f"<col style='width:{w*100:.1f}%'/>" for w in widths) + "</colgroup>"
            out.append("<table>" + cg + "<thead><tr>" + "".join(
                f"<th>{inline_html(c)}</th>" for c in rows[0]) + "</tr></thead><tbody>")
            for r in rows[1:]:
                r = r + [""] * (len(rows[0]) - len(r))
                out.append("<tr>" + "".join(f"<td>{inline_html(c)}</td>" for c in r) + "</tr>")
            out.append("</tbody></table>")
            continue
        cls = " class='abstract'" if in_abstract else ""
        if not head.startswith("**Keywords:**"):
            in_abstract = False
        out.append(f"<p{cls}>{inline_html(' '.join(b))}</p>")
    if in_refs:
        out.append("</div>")
    out.append("</body></html>")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    (HERE / "paper.tex").write_text(to_tex(MD), encoding="utf-8")
    (HERE / "paper.html").write_text(to_html(MD), encoding="utf-8")
    print("wrote paper.tex, paper.html")
