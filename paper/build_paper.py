#!/usr/bin/env python3
"""Build paper.tex and paper.html from paper.md (single source of truth).

No pdflatex/xelatex/pandoc on the build host; paper.pdf is compiled locally
from paper.html with LibreOffice headless (see paper/README.md). The LaTeX
source is complete and compilable where a TeX distribution exists.
"""
import html as _html
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
MD = (HERE / "paper.md").read_text(encoding="utf-8")

TITLE = ("Sia Research Lab: An Agent-Operated Scientific Laboratory with "
         "Verifiable Instruments, Provenance, and Zero-Cost Evaluation")


def blocks(md):
    out, cur = [], []
    for line in md.splitlines():
        if line.strip() == "":
            if cur:
                out.append(cur); cur = []
        else:
            cur.append(line)
    if cur:
        out.append(cur)
    return out


def inline_tex(t):
    t = t.replace("\\", r"\textbackslash{}")
    for a, b in [("&", r"\&"), ("%", r"\%"), ("$", r"\$"), ("#", r"\#"),
                 ("_", r"\_"), ("{", r"\{"), ("}", r"\}"),
                 ("—", "---"), ("·", r"$\cdot$")]:
        t = t.replace(a, b)
    t = re.sub(r"`([^`]+)`", r"\\texttt{\1}", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"\\textbf{\1}", t)
    t = re.sub(r"\*([^*]+)\*", r"\\emph{\1}", t)
    return t


def inline_html(t):
    t = _html.escape(t)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", t)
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


FIG = re.compile(r"^!\[(.*)\]\(([^)]+)\)$")


def to_tex(md):
    lines = [
        r"\documentclass[11pt,a4paper]{article}",
        r"\usepackage[margin=2.4cm]{geometry}",
        r"\usepackage{graphicx,booktabs,longtable,array,hyperref,microtype}",
        r"\hypersetup{colorlinks=true,linkcolor=black,urlcolor=blue}",
        r"\title{" + inline_tex(TITLE) + "}",
        r"\author{Yuhan Labs}",
        r"\date{28 December 2026 \\ Sia version 0.2.0 \textperiodcentered{} Sia Research Protocol (SRP) 1.0}",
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
        if head.startswith("**Yuhan Labs**") or head.startswith("*Building AI") \
                or head.startswith("28 December") or head.startswith("Repository:"):
            continue
        if head.startswith("## Abstract"):
            in_abstract = True
            continue
        if in_abstract:
            lines.append(r"\begin{abstract}")
            lines.append(inline_tex(" ".join(b)))
            lines.append(r"\end{abstract}")
            in_abstract = False
            continue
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
        if is_table(b):
            rows = table_rows(b)
            ncol = len(rows[0])
            wide = ncol == 2 and len(rows[1][0]) > 40  # hash manifest
            if wide:
                lines.append(r"{\footnotesize\begin{longtable}{p{0.58\textwidth}p{0.36\textwidth}}")
                lines.append(r"\toprule " + " & ".join(inline_tex(c) for c in rows[0]) + r" \\ \midrule\endhead")
                for r in rows[1:]:
                    h = r[0].strip("`")
                    h = r"\allowbreak ".join(h[i:i+16] for i in range(0, len(h), 16))
                    lines.append(r"\texttt{" + h + "} & " + inline_tex(r[1]) + r" \\")
                lines.append(r"\bottomrule\end{longtable}}")
            else:
                lines.append(r"\begin{center}\small\begin{tabular}{" + "l" * ncol + "}")
                lines.append(r"\toprule " + " & ".join(inline_tex(c) for c in rows[0]) + r" \\ \midrule")
                for r in rows[1:]:
                    lines.append(" & ".join(inline_tex(c) for c in r) + r" \\")
                lines.append(r"\bottomrule\end{tabular}\end{center}")
            continue
        lines.append(inline_tex(" ".join(b)))
        lines.append("")
    lines.append(r"\end{document}")
    return "\n".join(lines) + "\n"


CSS = """
@page { size: A4; margin: 1.9cm 2.0cm; }
body { margin: 0; font-family: "DejaVu Serif", Georgia, serif; font-size: 9.4pt;
       line-height: 1.22; text-align: justify; color: #111; }
h1 { font-size: 19pt; text-align: center; line-height: 1.25; }
.author, .meta, .tagline { text-align: center; }
.author { font-size: 12pt; font-weight: bold; }
.tagline { font-style: italic; }
.meta { font-size: 9.5pt; color: #444; }
p { margin: 0 0 5pt 0; }
h2 { margin: 14pt 0 6pt 0; font-size: 13pt; border-bottom: 1px solid #333; padding-bottom: 2px;
     page-break-after: avoid; }
h3 { margin: 11pt 0 5pt 0; font-size: 11pt; page-break-after: avoid; }
table { border-collapse: collapse; table-layout: fixed; width: 100%; margin: 10px 0;
        font-size: 8.2pt; }
th, td { border: 1px solid #999; padding: 2.5px 5px; text-align: left;
         vertical-align: top; word-break: break-all; }
th { background: #eef3f7; }
figure { text-align: center; margin: 8px 0; page-break-inside: avoid; }
figure img { width: 80%; }
figcaption { font-size: 9pt; color: #333; text-align: left; margin-top: 6px; }
code { font-family: "DejaVu Sans Mono", monospace; font-size: 8.6pt; }
.abstract { margin: 0 0.8cm; font-size: 9.4pt; }
.refs p { margin: 0 0 6px 0; padding-left: 1.4em; text-indent: -1.4em;
          font-size: 9.8pt; }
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
        if head.startswith("**Yuhan Labs**"):
            out.append("<p class='author'>Yuhan Labs</p>"); continue
        if head.startswith("*Building AI"):
            out.append(f"<p class='tagline'>{inline_html(head.strip('*'))}</p>"); continue
        if head.startswith("28 December") or head.startswith("Repository:"):
            out.append(f"<p class='meta'>{inline_html(' '.join(b))}</p>"); continue
        if head.startswith("## "):
            title = head[3:].strip()
            if in_refs:
                out.append("</div>"); in_refs = False
            out.append(f"<h2>{inline_html(title)}</h2>")
            if title == "Abstract":
                in_abstract = True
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
            out.append(f"<figure><img src='{_html.escape(m.group(2).replace('figures/','figures/pdf/'))}'/>"
                       f"<figcaption>{inline_html(m.group(1))}</figcaption></figure>")
            continue
        if is_table(b):
            rows = table_rows(b)
            cg = "<colgroup><col style='width:60%'/><col style='width:40%'/></colgroup>" if len(rows[0])==2 else ""
            out.append("<table>" + cg + "<tr>" + "".join(f"<th>{inline_html(c)}</th>" for c in rows[0]) + "</tr>")
            for r in rows[1:]:
                out.append("<tr>" + "".join(f"<td>{inline_html(c)}</td>" for c in r) + "</tr>")
            out.append("</table>")
            continue
        cls = " class='abstract'" if in_abstract else ""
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
