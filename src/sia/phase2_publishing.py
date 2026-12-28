"""Phase II Track D (part 1): publishing toolkit + review toolkit.

Stdlib only. Manuscript input is a structured dict:
  {title, authors: [str|{name, affiliation, email}], abstract, keywords: [],
   sections: [{heading, level, text, claims, citations}] | {name: text},
   references: [{key, type, title, authors, year, journal, doi, url, ...}],
   tables: [{caption, label, columns, rows}], figures: [{caption, label, svg}],
   claims: [{id, text, evidence_ids}], results: {metric: value}}
Citations in section text use [@key] / [@a; @b] or \\cite{a,b} syntax.

Review tools are deterministic, rule-based completeness/consistency checks.
They are explicitly NOT expert peer review and never issue an editorial
decision (no accept/reject recommendation is produced).
"""
from __future__ import annotations

import base64
import difflib
import hashlib
import html as _html
import json
import re
import textwrap
import time

from .errors import ValidationError

REVIEW_DISCLAIMER = (
    "Deterministic rule-based checks only. This is NOT expert peer review: "
    "it cannot judge novelty, correctness of reasoning, or field standards, "
    "and it issues no editorial decision.")
DEFAULT_SECTIONS = ["abstract", "introduction", "methods", "results",
                    "discussion", "limitations", "conclusions", "references"]


# ----------------------------------------------------------------- helpers
def _ms(params):
    ms = params.get("manuscript")
    if ms is None:
        ms = {k: params[k] for k in
              ("title", "authors", "abstract", "keywords", "sections",
               "references", "tables", "figures", "claims", "results")
              if k in params}
    if not isinstance(ms, dict):
        raise ValidationError("manuscript must be an object")
    return ms


def _sections(ms):
    raw = ms.get("sections") or []
    if isinstance(raw, dict):
        return [{"heading": k, "level": 1, "text": v if isinstance(v, str)
                 else (v or {}).get("text", "")} for k, v in raw.items()]
    out = []
    for s in raw:
        if isinstance(s, str):
            out.append({"heading": s, "level": 1, "text": ""})
        elif isinstance(s, dict):
            out.append({"heading": s.get("heading") or s.get("title") or "",
                        "level": int(s.get("level", 1)),
                        "text": s.get("text", "") or "",
                        "claims": s.get("claims", []),
                        "citations": s.get("citations", [])})
        else:
            raise ValidationError("each section must be an object or string")
    return out


def _authors(ms):
    out = []
    for a in ms.get("authors") or []:
        out.append({"name": a} if isinstance(a, str) else dict(a))
    return out


def _refs(ms):
    refs = ms.get("references") or []
    if not isinstance(refs, list):
        raise ValidationError("references must be an array")
    return refs


def _all_text(ms):
    parts = [ms.get("title", ""), ms.get("abstract", "")]
    parts += [s["heading"] + "\n" + s["text"] for s in _sections(ms)]
    return "\n".join(str(p) for p in parts)


def _section_text(ms, *names):
    for s in _sections(ms):
        if s["heading"].strip().lower() in names:
            return s["text"]
    return ""


_CITE_RE = re.compile(r"\[@([^\]]+)\]|\\cite\{([^}]+)\}")


def cited_keys(ms):
    keys = []
    for s in _sections(ms):
        for m in _CITE_RE.finditer(s["text"]):
            raw = m.group(1) or m.group(2)
            for k in re.split(r"[;,]", raw):
                k = k.strip().lstrip("@").strip()
                if k:
                    keys.append(k)
        keys += [str(k) for k in s.get("citations", [])]
    if ms.get("abstract"):
        for m in _CITE_RE.finditer(ms["abstract"]):
            raw = m.group(1) or m.group(2)
            keys += [k.strip().lstrip("@") for k in re.split(r"[;,]", raw)
                     if k.strip()]
    return keys


def latex_escape(text):
    repl = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$",
            "#": r"\#", "_": r"\_", "{": r"\{", "}": r"\}",
            "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}
    return "".join(repl.get(ch, ch) for ch in str(text))


def _md_escape(text):
    return str(text).replace("|", r"\|").replace("\n", " ")


def _fmt_cell(v, precision=None):
    if isinstance(v, float) and precision is not None:
        return f"{v:.{int(precision)}f}"
    if isinstance(v, bool):
        return "true" if v else "false"
    return "" if v is None else str(v)


def _sha(text):
    return hashlib.sha256(str(text).encode()).hexdigest()


# ------------------------------------------------------------- scaffold
def manuscript_scaffold(params, ctx):
    title = params.get("title", "Untitled manuscript")
    names = params.get("sections") or DEFAULT_SECTIONS
    guidance = {
        "abstract": "Problem, method, key result (with numbers), implication.",
        "introduction": "Context, gap, question/hypothesis, contribution.",
        "methods": "Design, materials/data, procedure, analysis; enough to reproduce.",
        "results": "Findings with effect sizes and uncertainty; no interpretation.",
        "discussion": "Interpretation, comparison with prior work, implications.",
        "limitations": "Threats to validity and their likely direction/size.",
        "conclusions": "Answer to the question; no new claims.",
        "references": "Only works cited in the text; verified identifiers.",
    }
    sections = [{"heading": str(n).strip().title() if str(n).islower() else str(n),
                 "level": 1, "text": "",
                 "guidance": guidance.get(str(n).strip().lower(),
                                          "Agent-authored content."),
                 "word_target": params.get("word_targets", {}).get(n)}
                for n in names]
    ms = {"title": title,
          "authors": params.get("authors", []),
          "abstract": "", "keywords": params.get("keywords", []),
          "sections": sections, "references": [], "tables": [],
          "figures": [], "claims": [], "results": {}}
    return {"manuscript": ms, "section_count": len(sections),
            "note": "Scaffold only; Sia does not author scientific content."}


# ------------------------------------------------------------- exports
def export_markdown(params, ctx):
    ms = _ms(params)
    lines = [f"# {ms.get('title', 'Untitled')}", ""]
    authors = _authors(ms)
    if authors:
        lines += [", ".join(a.get("name", "") for a in authors), ""]
    if ms.get("abstract"):
        lines += ["## Abstract", "", ms["abstract"], ""]
    if ms.get("keywords"):
        lines += ["**Keywords:** " + ", ".join(map(str, ms["keywords"])), ""]
    for s in _sections(ms):
        if s["heading"].strip().lower() == "abstract" and ms.get("abstract"):
            continue
        lines += ["#" * min(6, s["level"] + 1) + " " + s["heading"], "",
                  s["text"], ""]
    for t in ms.get("tables") or []:
        lines += [render_table({"table": t, "format": "markdown"}, ctx)["markdown"], ""]
    for f in ms.get("figures") or []:
        lines += [figure_embed({"figure": f}, ctx)["markdown"], ""]
    refs = _refs(ms)
    if refs:
        lines += ["## References", ""]
        for r in refs:
            lines.append(f"- [@{r.get('key', '?')}] {_ref_line(r)}")
        lines.append("")
    md = "\n".join(lines).rstrip() + "\n"
    return {"format": "markdown", "markdown": md, "bytes": len(md.encode()),
            "sha256": _sha(md)}


def _ref_line(r):
    bits = []
    if r.get("authors"):
        a = r["authors"]
        bits.append(", ".join(a) if isinstance(a, list) else str(a))
    if r.get("year"):
        bits.append(f"({r['year']})")
    if r.get("title"):
        bits.append(str(r["title"]) + ".")
    if r.get("journal") or r.get("venue"):
        bits.append(str(r.get("journal") or r.get("venue")) + ".")
    if r.get("doi"):
        bits.append(f"doi:{r['doi']}")
    elif r.get("url"):
        bits.append(str(r["url"]))
    return " ".join(bits)


def export_latex(params, ctx):
    ms = _ms(params)
    esc = latex_escape
    lines = [r"\documentclass[11pt]{article}",
             r"\usepackage[utf8]{inputenc}", r"\usepackage{booktabs}",
             r"\usepackage{hyperref}", r"\usepackage{graphicx}", "",
             r"\title{" + esc(ms.get("title", "Untitled")) + "}"]
    authors = _authors(ms)
    if authors:
        lines.append(r"\author{" + r" \and ".join(
            esc(a.get("name", "")) for a in authors) + "}")
    lines += [r"\date{\today}", r"\begin{document}", r"\maketitle", ""]
    if ms.get("abstract"):
        lines += [r"\begin{abstract}", esc(ms["abstract"]),
                  r"\end{abstract}", ""]
    if ms.get("keywords"):
        lines += [r"\noindent\textbf{Keywords:} " +
                  esc(", ".join(map(str, ms["keywords"]))), ""]
    for s in _sections(ms):
        if s["heading"].strip().lower() in ("abstract", "references"):
            continue
        cmd = {1: "section", 2: "subsection", 3: "subsubsection"}.get(
            s["level"], "paragraph")
        # citations [@key] -> \cite{key}; escape the rest segment-wise
        body, pos = [], 0
        for m in _CITE_RE.finditer(s["text"]):
            body.append(esc(s["text"][pos:m.start()]))
            raw = m.group(1) or m.group(2)
            keys = ",".join(k.strip().lstrip("@")
                            for k in re.split(r"[;,]", raw) if k.strip())
            body.append(r"\cite{" + keys + "}")
            pos = m.end()
        body.append(esc(s["text"][pos:]))
        lines += [f"\\{cmd}{{{esc(s['heading'])}}}", "".join(body), ""]
    for t in ms.get("tables") or []:
        lines += [render_table({"table": t, "format": "latex"}, ctx)["latex"], ""]
    refs = _refs(ms)
    if refs:
        lines += [r"\begin{thebibliography}{99}"]
        for r in refs:
            lines.append(r"\bibitem{" + str(r.get("key", "?")) + "} " +
                         esc(_ref_line(r)))
        lines += [r"\end{thebibliography}", ""]
    lines.append(r"\end{document}")
    tex = "\n".join(lines) + "\n"
    return {"format": "latex", "latex": tex, "bytes": len(tex.encode()),
            "sha256": _sha(tex),
            "note": "Compiles with a standard LaTeX install (not bundled); "
                    "figures need PDF/PNG conversion, see figure_embed."}


def export_html(params, ctx):
    ms = _ms(params)
    e = _html.escape
    parts = ["<!DOCTYPE html>", '<html lang="en"><head><meta charset="utf-8">',
             f"<title>{e(str(ms.get('title', 'Untitled')))}</title>",
             "<style>body{font-family:Georgia,serif;max-width:46em;"
             "margin:2em auto;line-height:1.55;padding:0 1em}"
             "table{border-collapse:collapse}td,th{border:1px solid #999;"
             "padding:.3em .6em}</style></head><body>",
             f"<h1>{e(str(ms.get('title', 'Untitled')))}</h1>"]
    authors = _authors(ms)
    if authors:
        parts.append("<p>" + e(", ".join(a.get("name", "")
                                         for a in authors)) + "</p>")
    if ms.get("abstract"):
        parts += ["<h2>Abstract</h2>", f"<p>{e(ms['abstract'])}</p>"]
    if ms.get("keywords"):
        parts.append("<p><strong>Keywords:</strong> " +
                     e(", ".join(map(str, ms["keywords"]))) + "</p>")
    for s in _sections(ms):
        if s["heading"].strip().lower() == "abstract" and ms.get("abstract"):
            continue
        lvl = min(6, s["level"] + 1)
        parts.append(f"<h{lvl}>{e(s['heading'])}</h{lvl}>")
        for para in re.split(r"\n\s*\n", s["text"]):
            if para.strip():
                parts.append(f"<p>{e(para.strip())}</p>")
    for t in ms.get("tables") or []:
        parts.append(render_table({"table": t, "format": "html"}, ctx)["html"])
    for f in ms.get("figures") or []:
        parts.append(figure_embed({"figure": f}, ctx)["html"])
    refs = _refs(ms)
    if refs:
        parts.append("<h2>References</h2><ol>")
        for r in refs:
            parts.append(f'<li id="ref-{e(str(r.get("key", "?")))}">'
                         f"{e(_ref_line(r))}</li>")
        parts.append("</ol>")
    parts.append("</body></html>")
    doc = "\n".join(parts) + "\n"
    return {"format": "html", "html": doc, "bytes": len(doc.encode()),
            "sha256": _sha(doc)}


def _pdf_bytes(lines):
    """Minimal valid multi-page PDF (Helvetica, latin-1 text only)."""
    per_page, pages = 46, []
    for i in range(0, max(1, len(lines)), per_page):
        pages.append(lines[i:i + per_page] or [""])
    objs = []  # (body bytes)
    font_id = 3 + 2 * len(pages)
    kids = " ".join(f"{3 + 2 * i} 0 R" for i in range(len(pages)))
    objs.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    objs.append(f"<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>"
                .encode())
    for i, page in enumerate(pages):
        content_id = 4 + 2 * i
        objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
                    f"/Contents {content_id} 0 R /Resources "
                    f"<< /Font << /F1 {font_id} 0 R >> >> >>".encode())
        stream = ["BT /F1 11 Tf 56 740 Td 14 TL"]
        for ln in page:
            safe = ln.encode("latin-1", "replace").decode("latin-1")
            safe = safe.replace("\\", r"\\").replace("(", r"\(") \
                       .replace(")", r"\)")
            stream.append(f"({safe}) Tj T*")
        stream.append("ET")
        data = "\n".join(stream).encode("latin-1", "replace")
        objs.append(b"<< /Length " + str(len(data)).encode() +
                    b" >>\nstream\n" + data + b"\nendstream")
    objs.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for n, body in enumerate(objs, start=1):
        offsets.append(len(out))
        out += f"{n} 0 obj\n".encode() + body + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n".encode()
    out += b"0000000000 65535 f \n"
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode()
    out += (f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref}\n%%EOF\n").encode()
    return bytes(out), len(pages)


def export_pdf(params, ctx):
    ms = _ms(params)
    lines = []
    for chunk in [ms.get("title", "Untitled"),
                  ", ".join(a.get("name", "") for a in _authors(ms)), ""]:
        lines += textwrap.wrap(str(chunk), 88) or [""]
    if ms.get("abstract"):
        lines += ["Abstract", ""]
        lines += textwrap.wrap(ms["abstract"], 88) + [""]
    for s in _sections(ms):
        if s["heading"].strip().lower() == "abstract" and ms.get("abstract"):
            continue
        lines += [s["heading"], ""]
        for para in re.split(r"\n\s*\n", s["text"]):
            lines += textwrap.wrap(para.strip(), 88) + [""]
    refs = _refs(ms)
    if refs:
        lines += ["References", ""]
        for r in refs:
            lines += textwrap.wrap(f"[{r.get('key', '?')}] {_ref_line(r)}",
                                   88, subsequent_indent="  ")
    pdf, pages = _pdf_bytes(lines)
    return {"format": "pdf", "filename": params.get("filename", "manuscript.pdf"),
            "pdf_base64": base64.b64encode(pdf).decode(),
            "bytes": len(pdf), "pages": pages,
            "sha256": hashlib.sha256(pdf).hexdigest(),
            "limitations": ["Stdlib minimal PDF writer: single Helvetica "
                            "font, latin-1 text (non-latin-1 characters are "
                            "replaced), no embedded figures/tables layout, "
                            "no hyperlinks. Use LaTeX export for submission "
                            "quality."]}


# ------------------------------------------------------------- BibTeX
_BIB_FIELDS = ("author", "title", "journal", "booktitle", "year", "volume",
               "number", "pages", "publisher", "doi", "url", "note")


def _bib_entry(ref):
    key = ref.get("key")
    if not key:
        raise ValidationError("each reference needs a 'key'")
    etype = str(ref.get("type", "article")).lower()
    fields = {}
    for f in _BIB_FIELDS:
        v = ref.get(f)
        if f == "author" and ref.get("authors"):
            a = ref["authors"]
            v = " and ".join(a) if isinstance(a, list) else a
        if f == "journal" and not v:
            v = ref.get("venue")
        if v not in (None, ""):
            fields[f] = str(v)
    for k, v in (ref.get("fields") or {}).items():
        fields[str(k).lower()] = str(v)
    body = ",\n".join(f"  {k} = {{{v}}}" for k, v in fields.items())
    return f"@{etype}{{{key},\n{body}\n}}", fields


def bibtex_generate(params, ctx):
    refs = params.get("references") or _refs(_ms(params))
    if not isinstance(refs, list) or not refs:
        raise ValidationError("references must be a non-empty array")
    entries, seen, dup = [], set(), []
    for r in refs:
        text, _ = _bib_entry(r)
        entries.append(text)
        if r["key"] in seen:
            dup.append(r["key"])
        seen.add(r["key"])
    bib = "\n\n".join(entries) + "\n"
    return {"bibtex": bib, "entries": len(entries), "duplicate_keys": dup,
            "sha256": _sha(bib)}


def bibtex_parse(params, ctx):
    text = params["bibtex"]
    entries, i, n = [], 0, len(text)
    while True:
        m = re.search(r"@(\w+)\s*\{", text[i:])
        if not m:
            break
        etype, start = m.group(1).lower(), i + m.end()
        depth, j = 1, start
        while j < n and depth:
            if text[j] == "{":
                depth += 1
            elif text[j] == "}":
                depth -= 1
            j += 1
        if depth:
            raise ValidationError("unbalanced braces in BibTeX entry")
        inner, i = text[start:j - 1], j
        key, _, rest = inner.partition(",")
        fields, pos = {}, 0
        while pos < len(rest):
            fm = re.compile(r"\s*(\w+)\s*=\s*").match(rest, pos)
            if not fm:
                break
            pos = fm.end()
            if pos < len(rest) and rest[pos] == "{":
                depth, k = 1, pos + 1
                while k < len(rest) and depth:
                    if rest[k] == "{":
                        depth += 1
                    elif rest[k] == "}":
                        depth -= 1
                    k += 1
                value, pos = rest[pos + 1:k - 1], k
            elif pos < len(rest) and rest[pos] == '"':
                k = rest.find('"', pos + 1)
                if k < 0:
                    raise ValidationError("unterminated quoted BibTeX value")
                value, pos = rest[pos + 1:k], k + 1
            else:
                vm = re.compile(r"[^,}]+").match(rest, pos)
                value, pos = vm.group(0).strip(), vm.end()
            fields[fm.group(1).lower()] = re.sub(r"\s+", " ", value).strip()
            cm = re.compile(r"\s*,").match(rest, pos)
            if cm:
                pos = cm.end()
        entry = {"key": key.strip(), "type": etype, "fields": fields}
        for f in ("title", "journal", "year", "doi", "url"):
            if f in fields:
                entry[f] = fields[f]
        if "author" in fields:
            entry["authors"] = [a.strip() for a in
                                fields["author"].split(" and ")]
        entries.append(entry)
    return {"entries": entries, "count": len(entries),
            "keys": [e["key"] for e in entries]}


def bibliography_manage(params, ctx):
    refs = params.get("references")
    if refs is None and params.get("bibtex"):
        refs = bibtex_parse({"bibtex": params["bibtex"]}, ctx)["entries"]
    if not isinstance(refs, list):
        raise ValidationError("provide references array or bibtex text")
    issues, by_key, by_doi = [], {}, {}
    required = {"article": ("author", "title", "journal", "year"),
                "inproceedings": ("author", "title", "booktitle", "year"),
                "book": ("title", "publisher", "year"),
                "misc": ("title",)}
    for r in refs:
        key = r.get("key", "?")
        if key in by_key:
            issues.append({"key": key, "issue": "duplicate key"})
        by_key.setdefault(key, r)
        doi = str(r.get("doi") or (r.get("fields") or {}).get("doi") or "")
        if doi:
            if doi.lower() in by_doi:
                issues.append({"key": key, "issue": "duplicate DOI",
                               "doi": doi, "also": by_doi[doi.lower()]})
            by_doi[doi.lower()] = key
        fields = dict(r.get("fields") or {})
        for f in _BIB_FIELDS:
            if r.get(f):
                fields.setdefault(f, r[f])
        if r.get("authors"):
            fields.setdefault("author", r["authors"])
        for f in required.get(str(r.get("type", "article")).lower(), ("title",)):
            if not fields.get(f):
                issues.append({"key": key, "issue": f"missing required field '{f}'"})
        if not doi and not (r.get("url") or fields.get("url")):
            issues.append({"key": key,
                           "issue": "no DOI or URL: not independently verifiable"})
    ordered = sorted(by_key.values(), key=lambda r: str(r.get("key", "")))
    return {"count": len(refs), "unique_keys": len(by_key),
            "issues": issues, "issue_count": len(issues),
            "sorted_keys": [r.get("key") for r in ordered],
            "deduplicated_references": ordered if params.get("deduplicate")
            else None,
            "note": "Field completeness only; existence/accuracy of a "
                    "reference must be verified against its source."}


# ------------------------------------------------------------- tables/figures
def render_table(params, ctx):
    t = params.get("table") or params
    cols = t.get("columns")
    rows = t.get("rows")
    if not isinstance(cols, list) or not cols or not isinstance(rows, list):
        raise ValidationError("table needs non-empty columns and rows array")
    precision = t.get("precision", params.get("precision"))
    caption, label = t.get("caption", ""), t.get("label", "")
    for r in rows:
        if not isinstance(r, (list, tuple)) or len(r) != len(cols):
            raise ValidationError("every row must have len(columns) cells")
    cells = [[_fmt_cell(v, precision) for v in r] for r in rows]
    head = [_fmt_cell(c) for c in cols]
    md_lines = ([f"**Table: {caption}**", ""] if caption else []) + [
        "| " + " | ".join(_md_escape(c) for c in head) + " |",
        "| " + " | ".join("---" for _ in head) + " |"]
    md_lines += ["| " + " | ".join(_md_escape(c) for c in r) + " |"
                 for r in cells]
    align = t.get("alignment") or ("l" + "r" * (len(cols) - 1))
    tex = [r"\begin{table}[htbp]", r"\centering"]
    if caption:
        tex.append(r"\caption{" + latex_escape(caption) + "}")
    if label:
        tex.append(r"\label{" + str(label) + "}")
    tex += [r"\begin{tabular}{" + align + "}", r"\toprule",
            " & ".join(latex_escape(c) for c in head) + r" \\", r"\midrule"]
    tex += [" & ".join(latex_escape(c) for c in r) + r" \\" for r in cells]
    tex += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    e = _html.escape
    htm = ["<table>"]
    if caption:
        htm.append(f"<caption>{e(caption)}</caption>")
    htm.append("<thead><tr>" + "".join(f"<th>{e(c)}</th>" for c in head) +
               "</tr></thead><tbody>")
    htm += ["<tr>" + "".join(f"<td>{e(c)}</td>" for c in r) + "</tr>"
            for r in cells]
    htm.append("</tbody></table>")
    fmt = params.get("format", "all")
    out = {"columns": head, "rows": len(cells)}
    if fmt in ("all", "markdown"):
        out["markdown"] = "\n".join(md_lines)
    if fmt in ("all", "latex"):
        out["latex"] = "\n".join(tex)
    if fmt in ("all", "html"):
        out["html"] = "\n".join(htm)
    return out


def figure_embed(params, ctx):
    f = params.get("figure") or params
    svg = f.get("svg")
    if not svg and f.get("xs") is not None and f.get("ys") is not None:
        from .experiments import svg_chart  # reuse existing SVG chart tool
        svg = svg_chart({"xs": f["xs"], "ys": f["ys"],
                         "title": f.get("title", "Figure")}, ctx)["svg"]
    if not svg or "<svg" not in str(svg):
        raise ValidationError("figure needs svg text or xs/ys chart data")
    caption, label = f.get("caption", ""), f.get("label", "fig:figure")
    fname = f.get("filename", "figure.pdf")
    return {
        "svg": svg, "svg_sha256": _sha(svg),
        "markdown": f'<figure>\n{svg}\n<figcaption>{caption}</figcaption>\n</figure>',
        "html": f"<figure>{svg}<figcaption>{_html.escape(caption)}"
                "</figcaption></figure>",
        "latex": ("\\begin{figure}[htbp]\n\\centering\n"
                  f"\\includegraphics[width=\\linewidth]{{{fname}}}\n"
                  f"\\caption{{{latex_escape(caption)}}}\n"
                  f"\\label{{{label}}}\n\\end{{figure}}"),
        "latex_note": "LaTeX cannot embed SVG directly: convert the SVG to "
                      f"PDF/PNG and save it as {fname} before compiling."}


# ------------------------------------------------------------- audits
def reproducibility_appendix(params, ctx):
    from .experiments import environment_capture
    env = environment_capture({}, ctx)
    artifacts = []
    for a in params.get("artifacts", []):
        if isinstance(a, str):
            a = {"name": a}
        entry = {"name": a.get("name", "?")}
        if a.get("content") is not None:
            entry["sha256"] = _sha(a["content"] if isinstance(a["content"], str)
                                   else json.dumps(a["content"], sort_keys=True))
            entry["hash_source"] = "computed from supplied content"
        elif a.get("sha256"):
            entry["sha256"] = a["sha256"]
            entry["hash_source"] = "supplied by caller (not recomputed)"
        else:
            entry["sha256"] = None
            entry["hash_source"] = "missing"
        artifacts.append(entry)
    record = {"environment": env, "seeds": params.get("seeds", {}),
              "parameters": params.get("parameters", {}),
              "commands": params.get("commands", []),
              "artifacts": artifacts,
              "data_sources": params.get("data_sources", []),
              "generated_at_unix": time.time()}
    record["record_sha256"] = _sha(json.dumps(record, sort_keys=True,
                                              default=str))
    md = ["## Reproducibility Appendix", "",
          f"- Python: {env['python'].splitlines()[0]}",
          f"- Platform: {env['platform']} ({env['machine']})",
          f"- CPU count: {env['cpu_count']}",
          f"- Optional backends: {json.dumps(env['backends'])}",
          f"- Seeds: {json.dumps(record['seeds'])}",
          f"- Parameters: {json.dumps(record['parameters'], default=str)}"]
    if record["commands"]:
        md += ["", "Commands:", ""] + [f"    {c}" for c in record["commands"]]
    if artifacts:
        md += ["", "| Artifact | SHA-256 |", "| --- | --- |"] + [
            f"| {_md_escape(a['name'])} | {a['sha256'] or 'MISSING'} |"
            for a in artifacts]
    md += ["", f"Appendix record SHA-256: `{record['record_sha256']}`"]
    return {"appendix_markdown": "\n".join(md) + "\n", "record": record,
            "missing_hashes": [a["name"] for a in artifacts
                               if not a["sha256"]]}


def citation_audit(params, ctx):
    ms = _ms(params)
    refs = _refs(ms)
    ref_keys = [str(r.get("key")) for r in refs if r.get("key")]
    cited = cited_keys(ms)
    cited_set, ref_set = set(cited), set(ref_keys)
    dup = sorted({k for k in ref_keys if ref_keys.count(k) > 1})
    unresolved = sorted(cited_set - ref_set)
    orphans = sorted(ref_set - cited_set)
    return {"cited_keys": sorted(cited_set), "reference_keys": sorted(ref_set),
            "unresolved_citations": unresolved,
            "orphan_references": orphans, "duplicate_keys": dup,
            "clean": not (unresolved or orphans or dup),
            "note": "Key resolution only; whether a cited work supports the "
                    "sentence is an agent judgment."}


def claim_evidence_audit(params, ctx):
    ms = _ms(params)
    claims = list(ms.get("claims") or params.get("claims") or [])
    for s in _sections(ms):
        claims += s.get("claims", [])
    known = set(params.get("evidence_ids") or [])
    for ev in params.get("evidence") or []:
        known.add(str(ev.get("id")) if isinstance(ev, dict) else str(ev))
    issues = []
    for c in claims:
        if not isinstance(c, dict):
            issues.append({"claim": str(c), "issue": "claim is not structured"})
            continue
        ev_ids = [str(x) for x in c.get("evidence_ids", [])]
        if not ev_ids:
            issues.append({"claim_id": c.get("id"), "claim": c.get("text"),
                           "issue": "no linked evidence"})
        elif known:
            unknown = [x for x in ev_ids if x not in known]
            if unknown:
                issues.append({"claim_id": c.get("id"),
                               "claim": c.get("text"),
                               "issue": "links unknown evidence ids",
                               "unknown_evidence_ids": unknown})
    return {"claims_checked": len(claims), "issues": issues,
            "issue_count": len(issues), "clean": not issues,
            "evidence_registry_supplied": bool(known),
            "note": "Linkage audit only; evidence quality/stance is judged "
                    "by the agent (see sia.evidence.*)."}


def consistency_check(params, ctx):
    ms = _ms(params)
    results = params.get("results") or ms.get("results") or {}
    if isinstance(results, list):  # rows: [{metric, value}]
        results = {str(r["metric"]): r["value"] for r in results
                   if isinstance(r, dict) and "metric" in r}
    if not isinstance(results, dict) or not results:
        raise ValidationError("results must be a non-empty object or "
                              "[{metric, value}] array")
    tol = float(params.get("tolerance", 1e-9))
    rel = float(params.get("relative_tolerance", 0.0))
    text = _all_text(ms)
    mismatches, checked, unchecked = [], [], []
    for metric, expected in results.items():
        try:
            expected_f = float(expected)
        except (TypeError, ValueError):
            unchecked.append({"metric": metric, "reason": "non-numeric result"})
            continue
        pat = re.compile(re.escape(str(metric)) +
                         r"\s*(?:=|:|was|of|reached)?\s*"
                         r"(-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)")
        found = [float(x) for x in pat.findall(text)]
        if not found:
            unchecked.append({"metric": metric,
                              "reason": "metric not mentioned with a number "
                                        "in the text"})
            continue
        checked.append(metric)
        for v in found:
            if abs(v - expected_f) > tol + rel * abs(expected_f):
                mismatches.append({"metric": metric, "text_value": v,
                                   "results_value": expected_f,
                                   "difference": v - expected_f})
    # structured assertions override/augment text scan
    for a in params.get("assertions", []):
        metric, v = a.get("metric"), a.get("value_in_text")
        if metric in results and v is not None:
            if metric not in checked:
                checked.append(metric)
            if abs(float(v) - float(results[metric])) > \
                    tol + rel * abs(float(results[metric])):
                mismatches.append({"metric": metric, "text_value": float(v),
                                   "results_value": float(results[metric]),
                                   "difference": float(v) - float(results[metric]),
                                   "source": "structured assertion"})
    return {"checked_metrics": checked, "unchecked": unchecked,
            "mismatches": mismatches, "consistent": not mismatches,
            "tolerance": tol, "relative_tolerance": rel,
            "note": "Only numbers adjacent to a metric name (or structured "
                    "assertions) are compared; paraphrased numbers are not."}


# ------------------------------------------------------------- review toolkit
def _finding(checks, cid, passed, message, severity="major", evidence=None):
    checks.append({"id": cid, "passed": bool(passed), "severity": severity,
                   "message": message, "evidence": evidence})


def _review_result(category, checks):
    passed = sum(c["passed"] for c in checks)
    return {"category": category, "checks": checks, "passed": passed,
            "total": len(checks),
            "score": passed / len(checks) if checks else None,
            "failed": [c for c in checks if not c["passed"]],
            "disclaimer": REVIEW_DISCLAIMER, "is_expert_peer_review": False}


def _meta(params):
    return params.get("study") or params.get("metadata") or {}


def review_methodological(params, ctx):
    ms, meta, text = _ms(params), _meta(params), _all_text(_ms(params))
    low = text.lower()
    methods = _section_text(ms, "methods", "methodology", "materials and methods")
    checks = []
    _finding(checks, "research_question",
             bool(meta.get("research_question") or meta.get("hypothesis")
                  or "hypothes" in low or "research question" in low),
             "Explicit research question or hypothesis stated")
    _finding(checks, "methods_section", len(methods.split()) >= 50,
             "Methods section present with >=50 words",
             evidence=f"{len(methods.split())} words")
    _finding(checks, "sample_size",
             bool(meta.get("sample_size") or re.search(r"\bn\s*=\s*\d+", low)),
             "Sample size reported (metadata or n = ...)")
    _finding(checks, "comparison_or_control",
             bool(meta.get("control_group") or meta.get("comparison")
                  or any(w in low for w in ("control group", "baseline",
                                            "comparison group", "ablation"))),
             "Control/comparison/baseline described")
    _finding(checks, "inclusion_criteria",
             bool(meta.get("inclusion_criteria")
                  or "inclusion criteria" in low or "exclusion criteria" in low),
             "Inclusion/exclusion criteria stated", severity="minor")
    _finding(checks, "preregistration",
             bool(meta.get("preregistration") or "preregister" in low
                  or "pre-register" in low),
             "Preregistration / analysis plan referenced (or its absence "
             "acknowledged)", severity="minor")
    if meta.get("human_subjects"):
        _finding(checks, "ethics_approval",
                 bool(meta.get("ethics_approval") or "ethics" in low
                      or "irb" in low or "consent" in low),
                 "Ethics approval / consent for human subjects")
        _finding(checks, "randomization_blinding",
                 bool(meta.get("randomization") or meta.get("blinding")
                      or "random" in low or "blind" in low),
                 "Randomization/blinding addressed (or why not applicable)",
                 severity="minor")
    return _review_result("methodological", checks)


def review_statistical(params, ctx):
    ms, meta = _ms(params), _meta(params)
    text, low = _all_text(ms), _all_text(ms).lower()
    checks = []
    has_p = bool(re.search(r"\bp\s*[=<]\s*0?\.\d+", low))
    _finding(checks, "effect_sizes",
             bool(meta.get("effect_sizes") or "effect size" in low
                  or "cohen" in low or "odds ratio" in low),
             "Effect sizes reported, not only p-values")
    _finding(checks, "uncertainty_intervals",
             bool(meta.get("confidence_intervals")
                  or "confidence interval" in low or "95% ci" in low
                  or "credible interval" in low),
             "Confidence/credible intervals reported")
    _finding(checks, "exact_p_values", (not has_p) or
             bool(re.search(r"\bp\s*=\s*0?\.\d{2,}", low)),
             "Exact p-values (not only p < .05 thresholds)", severity="minor")
    _finding(checks, "multiple_comparisons",
             bool(meta.get("multiple_comparison_correction")
                  or any(w in low for w in ("bonferroni", "holm",
                                            "false discovery", "fdr",
                                            "multiple comparison"))),
             "Multiple-comparison handling addressed", severity="minor")
    _finding(checks, "power_or_precision",
             bool(meta.get("power_analysis") or "power analysis" in low
                  or "statistical power" in low),
             "Power/precision justification for sample size", severity="minor")
    _finding(checks, "assumptions",
             bool(meta.get("assumption_checks") or "assumption" in low
                  or "normality" in low or "robustness" in low),
             "Model assumptions / robustness checks addressed",
             severity="minor")
    _finding(checks, "missing_data",
             bool(meta.get("missing_data_handling") or "missing data" in low),
             "Missing-data handling stated", severity="minor")
    sig_only = "significant" in low and not (
        "effect size" in low or "confidence interval" in low)
    _finding(checks, "no_significance_only_claims", not sig_only,
             "No 'significant' claims without magnitude/uncertainty")
    return _review_result("statistical", checks)


def review_experimental_validity(params, ctx):
    ms, meta = _ms(params), _meta(params)
    low = _all_text(ms).lower()
    limitations = _section_text(ms, "limitations").lower()
    checks = []
    _finding(checks, "internal_validity",
             bool(meta.get("confounders_addressed") or "confound" in low),
             "Confounding / internal-validity threats addressed")
    _finding(checks, "external_validity",
             bool(meta.get("generalizability_discussed")
                  or "generaliz" in low or "external validity" in low),
             "Generalizability / external validity discussed")
    _finding(checks, "construct_validity",
             bool(meta.get("measurement_validity") or "construct" in low
                  or "measurement" in limitations),
             "Construct/measurement validity addressed", severity="minor")
    _finding(checks, "limitations_section", len(limitations.split()) >= 20,
             "Limitations section present (>=20 words)")
    _finding(checks, "alternative_explanations",
             bool(meta.get("alternative_explanations")
                  or "alternative explanation" in low),
             "Alternative explanations considered", severity="minor")
    _finding(checks, "causal_language_matched",
             not (meta.get("design") in ("observational", "correlational")
                  and re.search(r"\b(causes|caused|proves)\b", low)),
             "Causal language matches design (observational designs must "
             "not claim causation)")
    return _review_result("experimental_validity", checks)


def review_reproducibility(params, ctx):
    ms, meta = _ms(params), _meta(params)
    low = _all_text(ms).lower()
    checks = []
    _finding(checks, "data_availability",
             bool(meta.get("data_availability") or "data availability" in low
                  or "dataset is available" in low),
             "Data availability statement")
    _finding(checks, "code_availability",
             bool(meta.get("code_availability") or "code is available" in low
                  or "github.com" in low),
             "Code availability statement")
    _finding(checks, "seeds", bool(meta.get("seeds") or "seed" in low),
             "Random seeds reported", severity="minor")
    _finding(checks, "versions_environment",
             bool(meta.get("environment") or meta.get("software_versions")
                  or "version" in low),
             "Software versions / environment reported", severity="minor")
    _finding(checks, "protocol_detail",
             len(_section_text(ms, "methods", "methodology").split()) >= 100,
             "Methods detailed enough to re-run (>=100 words heuristic)",
             severity="minor")
    _finding(checks, "artifact_hashes",
             bool(meta.get("artifact_hashes") or "sha-256" in low
                  or "sha256" in low),
             "Artifact hashes / persistent identifiers", severity="minor")
    return _review_result("reproducibility", checks)


def review_reporting_guideline(params, ctx):
    ms, meta = _ms(params), _meta(params)
    low = _all_text(ms).lower()
    checks = []
    items = [
        ("title", bool(ms.get("title")), "Title present"),
        ("authors", bool(_authors(ms)), "Authors listed"),
        ("abstract", len((ms.get("abstract") or "").split()) >= 30,
         "Abstract >=30 words"),
        ("keywords", bool(ms.get("keywords")), "Keywords listed"),
        ("funding", bool(meta.get("funding") or "funding" in low),
         "Funding statement"),
        ("conflicts", bool(meta.get("conflicts_of_interest")
                           or "conflict" in low or "competing interest" in low),
         "Conflicts-of-interest statement"),
        ("ethics", bool(meta.get("ethics") or "ethics" in low
                        or not meta.get("human_subjects")),
         "Ethics statement (required if human subjects)"),
        ("data_availability", bool(meta.get("data_availability")
                                   or "data availability" in low),
         "Data availability statement"),
        ("author_contributions",
         bool(meta.get("author_contributions") or "contributions" in low),
         "Author contributions"),
        ("references", bool(_refs(ms)), "Reference list present"),
    ]
    for cid, ok, msg in items:
        _finding(checks, cid, ok, msg, severity="minor")
    out = _review_result("reporting_guideline_generic", checks)
    out["guideline"] = params.get("guideline", "generic completeness")
    out["guideline_note"] = ("Generic completeness items only; this does not "
                             "certify compliance with CONSORT/PRISMA/STROBE "
                             "or any specific guideline checklist.")
    return out


_LIMIT_CATEGORIES = {
    "sample_size_power": ("sample size", "underpowered", "small sample"),
    "generalizability": ("generaliz", "single site", "one population",
                         "external validity"),
    "measurement": ("measurement", "self-report", "instrument", "proxy"),
    "confounding": ("confound", "unmeasured", "observational"),
    "missing_data_attrition": ("missing data", "attrition", "dropout"),
    "duration_followup": ("follow-up", "short-term", "longitudinal"),
    "selection_bias": ("selection bias", "sampling bias", "volunteer"),
    "multiple_testing": ("multiple comparison", "multiple testing"),
}


def review_limitation_assessment(params, ctx):
    ms = _ms(params)
    text = _section_text(ms, "limitations") or params.get("limitations_text", "")
    low = text.lower()
    covered = {cat: any(k in low for k in keys)
               for cat, keys in _LIMIT_CATEGORIES.items()}
    return {"limitations_words": len(text.split()),
            "categories_covered": [c for c, v in covered.items() if v],
            "categories_not_mentioned": [c for c, v in covered.items()
                                         if not v],
            "assessment": ("No limitations section found: high risk of "
                           "overclaiming." if not text.strip() else
                           "Keyword-category coverage only; whether each "
                           "limitation is honestly sized is an agent "
                           "judgment."),
            "disclaimer": REVIEW_DISCLAIMER, "is_expert_peer_review": False}


def review_report(params, ctx):
    parts = {
        "methodological": review_methodological(params, ctx),
        "statistical": review_statistical(params, ctx),
        "experimental_validity": review_experimental_validity(params, ctx),
        "reproducibility": review_reproducibility(params, ctx),
        "reporting_guideline": review_reporting_guideline(params, ctx),
    }
    lim = review_limitation_assessment(params, ctx)
    cit = citation_audit(params, ctx)
    total = sum(p["total"] for p in parts.values())
    passed = sum(p["passed"] for p in parts.values())
    md = ["# Structured Review Report (rule-based)", "",
          f"> {REVIEW_DISCLAIMER}", "",
          f"Checks passed: {passed}/{total}", ""]
    for name, p in parts.items():
        md += [f"## {name.replace('_', ' ').title()} "
               f"({p['passed']}/{p['total']})", ""]
        for c in p["checks"]:
            md.append(f"- [{'x' if c['passed'] else ' '}] ({c['severity']}) "
                      f"{c['message']}")
        md.append("")
    md += ["## Limitations coverage", "",
           f"Covered: {', '.join(lim['categories_covered']) or 'none'}",
           f"Not mentioned: {', '.join(lim['categories_not_mentioned'])}",
           "", "## Citation audit", "",
           f"Clean: {cit['clean']}; unresolved: "
           f"{cit['unresolved_citations']}; orphans: "
           f"{cit['orphan_references']}", "",
           "No editorial decision is issued by this tool."]
    return {"report_markdown": "\n".join(md) + "\n", "sections": parts,
            "limitations": lim, "citation_audit": cit,
            "passed": passed, "total": total,
            "score": passed / total if total else None,
            "editorial_decision": None,
            "disclaimer": REVIEW_DISCLAIMER, "is_expert_peer_review": False}


def revision_diff(params, ctx):
    def flatten(value):
        if isinstance(value, str):
            return value, {}
        ms = value if isinstance(value, dict) else {}
        secs = {s["heading"]: s["text"] for s in _sections(ms)}
        text = "\n".join(f"## {h}\n{t}" for h, t in secs.items())
        return text, secs
    old_text, old_secs = flatten(params.get("old") or params.get("old_text", ""))
    new_text, new_secs = flatten(params.get("new") or params.get("new_text", ""))
    if not old_text and not new_text:
        raise ValidationError("provide old/new manuscripts or old_text/new_text")
    diff = "\n".join(difflib.unified_diff(
        old_text.splitlines(), new_text.splitlines(),
        fromfile="old", tofile="new", lineterm=""))
    added = [l for l in diff.splitlines()
             if l.startswith("+") and not l.startswith("+++")]
    removed = [l for l in diff.splitlines()
               if l.startswith("-") and not l.startswith("---")]
    return {"unified_diff": diff,
            "lines_added": len(added), "lines_removed": len(removed),
            "words_old": len(old_text.split()),
            "words_new": len(new_text.split()),
            "sections_added": sorted(set(new_secs) - set(old_secs)),
            "sections_removed": sorted(set(old_secs) - set(new_secs)),
            "sections_changed": sorted(
                h for h in set(old_secs) & set(new_secs)
                if old_secs[h] != new_secs[h]),
            "similarity_ratio": difflib.SequenceMatcher(
                None, old_text, new_text).ratio()}


def response_scaffold(params, ctx):
    comments = params.get("comments") or []
    if not isinstance(comments, list) or not comments:
        raise ValidationError("comments must be a non-empty array")
    rows, md = [], ["# Response to Reviewers", ""]
    for i, c in enumerate(comments, 1):
        if isinstance(c, str):
            c = {"text": c}
        cid = c.get("id", f"R{i}")
        row = {"id": cid, "reviewer": c.get("reviewer"),
               "comment": c.get("text", ""), "status": "pending",
               "response": "", "action_taken": "", "location_in_manuscript": ""}
        rows.append(row)
        md += [f"## {cid}" + (f" ({c['reviewer']})" if c.get("reviewer")
                              else ""), "",
               f"> {c.get('text', '')}", "",
               "**Response:** _TODO (agent-authored)_", "",
               "**Action taken:** _TODO_", "",
               "**Location in manuscript:** _TODO_", ""]
    return {"scaffold_markdown": "\n".join(md), "tracking": rows,
            "pending": len(rows),
            "note": "Scaffold/tracking only; responses are agent-authored."}


# ------------------------------------------------------------- registration
def register(reg, T, types):
    S, I, N, B, A, O = (types[k] for k in "SINBAO")
    ms_props = {"manuscript": O, "title": S, "authors": A, "abstract": S,
                "keywords": A, "sections": A, "references": A, "tables": A,
                "figures": A, "claims": A, "results": O}
    T("sia.publishing.manuscript_scaffold", "scientific_writing",
      "Structured manuscript scaffold with section guidance",
      manuscript_scaffold,
      {"title": S, "authors": A, "keywords": A, "sections": A,
       "word_targets": O},
      limitations=["Scaffold only; no scientific content is authored"])
    T("sia.publishing.export_markdown", "scientific_writing",
      "Export structured manuscript to Markdown", export_markdown, ms_props)
    T("sia.publishing.export_latex", "scientific_writing",
      "Export structured manuscript to LaTeX (escaped, \\cite, booktabs)",
      export_latex, ms_props,
      limitations=["Requires a LaTeX install to compile (not bundled)"])
    T("sia.publishing.export_html", "scientific_writing",
      "Export structured manuscript to standalone HTML", export_html, ms_props)
    T("sia.publishing.export_pdf", "scientific_writing",
      "Generate a real PDF (stdlib minimal writer) as base64",
      export_pdf, {**ms_props, "filename": S},
      limitations=["Helvetica/latin-1 only; no embedded figures; "
                   "not submission-quality typesetting"])
    T("sia.publishing.bibtex_generate", "citation_intelligence",
      "Generate BibTeX from structured references", bibtex_generate,
      {"references": A, "manuscript": O})
    T("sia.publishing.bibtex_parse", "citation_intelligence",
      "Parse BibTeX into structured references", bibtex_parse,
      {"bibtex": S}, ["bibtex"])
    T("sia.publishing.bibliography_manage", "citation_intelligence",
      "Bibliography validation: duplicate keys/DOIs, required fields, "
      "deduplication", bibliography_manage,
      {"references": A, "bibtex": S, "deduplicate": B},
      limitations=["Completeness only; reference existence must be "
                   "verified against sources"])
    T("sia.publishing.table_render", "scientific_visualization",
      "Render a data table to Markdown/LaTeX(booktabs)/HTML",
      render_table, {"table": O, "columns": A, "rows": A, "caption": S,
                     "label": S, "precision": I, "format": S})
    T("sia.publishing.figure_embed", "scientific_visualization",
      "Embed an SVG figure (or xs/ys via the existing SVG chart tool) "
      "into Markdown/HTML/LaTeX snippets", figure_embed,
      {"figure": O, "svg": S, "xs": A, "ys": A, "caption": S, "label": S,
       "filename": S, "title": S},
      limitations=["LaTeX snippet needs SVG converted to PDF/PNG first"])
    T("sia.publishing.reproducibility_appendix", "reproducibility",
      "Reproducibility appendix: environment, seeds, parameters, commands, "
      "artifact hash manifest", reproducibility_appendix,
      {"seeds": O, "parameters": O, "commands": A, "artifacts": A,
       "data_sources": A})
    T("sia.publishing.citation_audit", "research_integrity",
      "Audit citations: unresolved keys, orphan references, duplicates",
      citation_audit, ms_props)
    T("sia.publishing.claim_evidence_audit", "research_integrity",
      "Audit manuscript claims for linked, known evidence ids",
      claim_evidence_audit,
      {**ms_props, "evidence_ids": A, "evidence": A})
    T("sia.publishing.consistency_check", "research_integrity",
      "Detect numbers in text that disagree with the results table",
      consistency_check,
      {**ms_props, "assertions": A, "tolerance": N,
       "relative_tolerance": N},
      limitations=["Only metric-adjacent numbers / structured assertions "
                   "are compared"])
    review_props = {**ms_props, "study": O, "metadata": O}
    for tid, purpose, handler in (
            ("sia.review.methodological", "Methodological review checks "
             "(rule-based, not expert peer review)", review_methodological),
            ("sia.review.statistical", "Statistical reporting review checks "
             "(rule-based)", review_statistical),
            ("sia.review.experimental_validity", "Experimental-validity "
             "threat checks (rule-based)", review_experimental_validity),
            ("sia.review.reproducibility", "Reproducibility review checks "
             "(rule-based)", review_reproducibility)):
        T(tid, "peer_review", purpose, handler, review_props,
          limitations=[REVIEW_DISCLAIMER])
    T("sia.review.reporting_guideline", "peer_review",
      "Generic reporting-completeness checks", review_reporting_guideline,
      {**review_props, "guideline": S},
      limitations=[REVIEW_DISCLAIMER,
                   "Does not certify CONSORT/PRISMA/STROBE compliance"])
    T("sia.review.limitation_assessment", "peer_review",
      "Assess limitations-section category coverage",
      review_limitation_assessment,
      {**review_props, "limitations_text": S},
      limitations=[REVIEW_DISCLAIMER])
    T("sia.review.report", "peer_review",
      "Structured rule-based review report (no editorial decision)",
      review_report, review_props, limitations=[REVIEW_DISCLAIMER])
    T("sia.review.revision_diff", "peer_review",
      "Diff two manuscript versions (unified diff + section changes)",
      revision_diff, {"old": O, "new": O, "old_text": S, "new_text": S})
    T("sia.review.response_scaffold", "peer_review",
      "Response-to-reviewer scaffold with revision tracking",
      response_scaffold, {"comments": A}, ["comments"])
