"""Shared helpers for spec drawings (parts/<name>/spec/rev-<N>.html).

Each revision has its own drawing script, parts/<name>/drawing/rev-<N>.py. It calls
load_spec(__file__), which reads parts/<name>/spec/rev-<N>.md (the single source of the
parameter values and checks), computes its views from spec.P with View, and writes the
page with page(..., spec=spec) to spec.out. Run it after every change to spec/rev-<N>.md
(skill cad-spec). The page records a hash of the spec and the script, so
tools/part_rev.py status can tell when the drawing is older than its spec.
"""
import hashlib
import math
import os
import re

SOURCE_META = "spec-source"


def md_table(text, heading):
    """Rows of the first Markdown table under '## <heading>' as lists of cells (header dropped)."""
    m = re.search(rf"^## {re.escape(heading)}\s*$", text, re.M)
    if not m:
        return []
    rows, started = [], False
    for line in text[m.end():].splitlines():
        if line.startswith("|"):
            started = True
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if all(re.fullmatch(r":?-+:?", c) for c in cells if c):
                continue
            rows.append(cells)
        elif started or line.startswith("## "):
            break
    return rows[1:]


def source_hash(spec_md, script):
    """Hash of the spec file and the drawing script that a drawing was generated from."""
    h = hashlib.sha256()
    for p in (spec_md, script):
        with open(p, "rb") as fh:
            h.update(fh.read())
    return h.hexdigest()[:16]


_DEG = {"sin": lambda a: math.sin(math.radians(a)), "cos": lambda a: math.cos(math.radians(a)),
        "tan": lambda a: math.tan(math.radians(a)), "sqrt": math.sqrt, "pi": math.pi,
        "min": min, "max": max, "abs": abs}


def _num(s):
    s = s.replace("−", "-").replace("°", "").replace("`", "").strip()
    try:
        return float(s)
    except ValueError:
        return None


def _eval(expr, env):
    e = expr.replace("−", "-").replace("×", "*").replace("`", "").replace("°", "").strip()
    if not re.fullmatch(r"[\w\s.+\-*/()]+", e):
        return None
    try:
        v = eval(e, {"__builtins__": {}}, {**_DEG, **env})  # names: spec parameters and trig in degrees
    except Exception:
        return None
    return float(v) if isinstance(v, (int, float)) else None


class Spec:
    """The spec of one revision, read from parts/<name>/spec/rev-<N>.md."""

    def __init__(self, script_file):
        self.script = os.path.abspath(script_file)
        m = re.fullmatch(r"rev-(\d+)\.py", os.path.basename(self.script))
        if not m:
            raise SystemExit(f"{self.script}: drawing scripts are named drawing/rev-<N>.py")
        self.n = int(m.group(1))
        self.rev = f"rev. {self.n}"
        self.part_dir = os.path.dirname(os.path.dirname(self.script))
        self.part = os.path.basename(self.part_dir)
        self.path = os.path.join(self.part_dir, "spec", f"rev-{self.n}.md")
        self.out = os.path.join(self.part_dir, "spec", f"rev-{self.n}.html")
        if not os.path.isfile(self.path):
            raise SystemExit(f"{self.path} missing")
        text = open(self.path, encoding="utf-8").read()
        head = "\n".join(text.splitlines()[:8])
        lab = re.search(r"Revision: rev\. (\d+)", head)
        if not lab or int(lab.group(1)) != self.n:
            raise SystemExit(f"{self.path} is not labeled Revision: rev. {self.n}")
        st = re.search(r"Status: (draft|confirmed)", head)
        self.status = st.group(1) if st else "draft"

        self.P, problems, self.param_rows = {}, [], []
        for r in md_table(text, "Parameters"):
            if len(r) < 3 or not r[0]:
                continue
            name, expr, value = r[0].strip("`"), r[1], r[2]
            comment = r[3] if len(r) > 3 else ""
            v_eval, v_col = _eval(expr, self.P), _num(value)
            if v_eval is not None and v_col is not None and abs(v_eval - v_col) > 2e-3:
                problems.append(f"{name}: Expression gives {v_eval:.4f}, Value column says {value}")
            v = v_eval if v_eval is not None else v_col
            if v is not None:
                self.P[name] = v
            shown = value if expr.replace(" ", "") == value.replace(" ", "") else f"{expr} = {value}"
            self.param_rows.append((name, shown, comment))
        if problems:
            raise SystemExit(f"{self.path}: parameter table is inconsistent:\n  " + "\n  ".join(problems))
        self.check_rows = [(r[0], r[1], r[3] if len(r) > 3 else "") for r in md_table(text, "Checks") if r and r[0]]

    def __getitem__(self, name):
        if name not in self.P:
            raise SystemExit(f"{self.path}: parameter '{name}' is not in the Parameters table (or not numeric)")
        return self.P[name]


def load_spec(script_file):
    """Read the spec of the script's revision. A released (read-only) drawing is never rewritten."""
    spec = Spec(script_file)
    if os.path.exists(spec.out) and not os.access(spec.out, os.W_OK):
        raise SystemExit(f"{spec.out} is read-only ({spec.rev} is released): open a new revision with tools/part_rev.py new")
    return spec


def f(v, n=2):
    s = f"{v:.{n}f}".rstrip("0").rstrip(".")
    return s


class View:
    """Model 2D (u right, v up) -> SVG px."""
    k = 0

    def __init__(self, ox, oy, s):
        self.ox, self.oy, self.s = ox, oy, s
        self.out = []
        self.bb = [1e9, 1e9, -1e9, -1e9]

    def grow(self, x, y):
        b = self.bb
        b[0], b[1], b[2], b[3] = min(b[0], x), min(b[1], y), max(b[2], x), max(b[3], y)

    def p(self, u, v):
        x, y = self.ox + u * self.s, self.oy - v * self.s
        self.grow(x, y)
        return x, y

    def add(self, x):
        self.out.append(x)

    def poly(self, pts, cls="vis", close=True):
        d = " ".join(("M" if i == 0 else "L") + f"{x:.2f},{y:.2f}"
                     for i, (x, y) in enumerate(self.p(u, v) for u, v in pts))
        self.add(f'<path class="{cls}" d="{d}{" Z" if close else ""}"/>')

    def path(self, d, cls):
        self.add(f'<path class="{cls}" d="{d}"/>')

    def line(self, a, b, cls="vis"):
        (x1, y1), (x2, y2) = self.p(*a), self.p(*b)
        self.add(f'<line class="{cls}" x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}"/>')

    def rect(self, u1, v1, u2, v2, cls="vis"):
        self.poly([(u1, v1), (u2, v1), (u2, v2), (u1, v2)], cls)

    def circle(self, u, v, r, cls="vis"):
        x, y = self.p(u, v)
        self.add(f'<circle class="{cls}" cx="{x:.2f}" cy="{y:.2f}" r="{r * self.s:.2f}"/>')

    def text(self, u, v, t, cls="lbl", anchor="middle", rot=0, dx=0, dy=0):
        x, y = self.p(u, v)
        x += dx
        y += dy
        tr = f' transform="rotate({rot} {x:.2f} {y:.2f})"' if rot else ""
        self._grow_text(x, y, t, anchor)
        self.add(f'<text class="{cls}" x="{x:.2f}" y="{y:.2f}" text-anchor="{anchor}"{tr}>{t}</text>')

    def dim_h(self, u1, u2, v_line, v1, v2, label, name="", tdx=0, outside=False):
        """Horizontal dimension between u1 and u2, drawn at v_line."""
        for u, v in ((u1, v1), (u2, v2)):
            gap = 1.5 / self.s * (1 if v_line > v else -1)
            ext = 2.5 / self.s * (1 if v_line > v else -1)
            self.line((u, v + gap), (u, v_line + ext), "ext")
        self.line((u1, v_line), (u2, v_line), "dim")
        above = v_line >= v1
        dy = -5 if above else 13
        um = (u1 + u2) / 2
        self.text(um, v_line, self._lbl(label, name), "dimt", dx=tdx, dy=dy)

    def dim_v(self, v1, v2, u_line, u1, u2, label, name="", tdy=0, side="left"):
        for u, v in ((u1, v1), (u2, v2)):
            sgn = 1 if u_line > u else -1
            self.line((u + sgn * 1.5 / self.s, v), (u_line + sgn * 2.5 / self.s, v), "ext")
        self.line((u_line, v1), (u_line, v2), "dim")
        vm = (v1 + v2) / 2
        dx = -5 if side == "left" else 13
        x, y = self.p(u_line, vm)
        x += dx
        y += tdy
        self.grow(x - 12, y - 60)
        self.grow(x + 4, y + 60)
        self.add(f'<text class="dimt" x="{x:.2f}" y="{y:.2f}" text-anchor="middle" '
                 f'transform="rotate(-90 {x:.2f} {y:.2f})">{self._lbl(label, name)}</text>')

    def leader(self, a, b, label, anchor="start"):
        (x1, y1), (x2, y2) = self.p(*a), self.p(*b)
        self.add(f'<path class="ldr" d="M{x1:.2f},{y1:.2f} L{x2:.2f},{y2:.2f}"/>')
        x3 = x2 + (30 if anchor == "start" else -30)
        self.add(f'<path class="ldr0" d="M{x2:.2f},{y2:.2f} L{x3:.2f},{y2:.2f}"/>')
        tx = x2 + (2 if anchor == "start" else -2)
        self._grow_text(tx, y2 - 4, label, anchor)
        self.add(f'<text class="dimt" x="{tx:.2f}" y="{y2 - 4:.2f}" text-anchor="{anchor}">{label}</text>')

    def _grow_text(self, x, y, t, anchor):
        n = len(re.sub(r"<[^>]+>", "", t)) * 6.6
        x0 = x if anchor == "start" else (x - n if anchor == "end" else x - n / 2)
        self.grow(x0, y - 12)
        self.grow(x0 + n, y + 4)

    @staticmethod
    def _lbl(label, name):
        if name:
            return f'{label} <tspan class="pn">{name}</tspan>'
        return label

    def svg(self, w, h, title):
        body = "\n".join(self.out)
        pad = 14
        x0, y0 = self.bb[0] - pad, self.bb[1] - pad
        w, h = self.bb[2] - self.bb[0] + 2 * pad, self.bb[3] - self.bb[1] + 2 * pad
        View.k += 1
        k = View.k
        body = (body.replace('class="dim"', f'class="dim" marker-start="url(#ar{k})" marker-end="url(#ar{k})"')
                .replace('class="ldr"', f'class="ldr" marker-start="url(#ar{k})"')
                .replace('class="vis secA"', f'class="vis secA" style="fill:url(#hatchA{k})"')
                .replace('class="vis secB"', f'class="vis secB" style="fill:url(#hatchB{k})"'))
        defs = DEFS.replace('id="ar"', f'id="ar{k}"').replace('id="hatchA"', f'id="hatchA{k}"').replace('id="hatchB"', f'id="hatchB{k}"')
        return (f'<figure><figcaption>{title}</figcaption>'
                f'<svg viewBox="{x0:.0f} {y0:.0f} {w:.0f} {h:.0f}" width="{w:.0f}" height="{h:.0f}" xmlns="http://www.w3.org/2000/svg">'
                f'{defs}{body}</svg></figure>')


DEFS = """<defs>
<marker id="ar" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
<path d="M0,1.5 L10,5 L0,8.5 Z" class="arrow"/></marker>
<pattern id="hatchA" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
<line x1="0" y1="0" x2="0" y2="6" class="hatchA"/></pattern>
<pattern id="hatchB" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(-45)">
<line x1="0" y1="0" x2="0" y2="6" class="hatchB"/></pattern>
</defs>"""

CSS = """
:root{--ink:#1d2430;--muted:#6a7383;--bg:#f6f4ef;--paper:#fffdf8;--a:#2f6db5;--b:#c2571a;--dim:#0f7a5c;--line:#d9d4c7}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}
header{padding:28px 36px 8px}h1{margin:0;font-size:24px}header p{margin:4px 0 0;color:var(--muted)}
.legend{display:flex;gap:18px;flex-wrap:wrap;padding:6px 36px 0;color:var(--muted);font-size:13px}
.sw{display:inline-block;width:22px;height:0;border-top:2px solid var(--ink);vertical-align:middle;margin-right:6px}
.sw.h{border-top:1.5px dashed var(--ink)}.sw.c{border-top:1px dashed #999}.sw.d{border-top:1px solid var(--dim)}
.sw.pa{width:14px;height:12px;border:1.5px solid var(--ink);background:#dbe7f5}.sw.pb{width:14px;height:12px;border:1.5px solid var(--ink);background:#f7e1d2}
main{padding:12px 36px 40px;display:grid;grid-template-columns:repeat(auto-fill,minmax(480px,1fr));gap:18px}
figure{margin:0;background:var(--paper);border:1px solid var(--line);border-radius:8px;padding:12px 12px 8px;overflow-x:auto}
figcaption{font-weight:600;margin-bottom:4px}svg{display:block;max-width:100%;height:auto}
.vis{fill:none;stroke:#1d2430;stroke-width:1.6;stroke-linejoin:round}
.fillA{fill:#dbe7f5}.fillB{fill:#f7e1d2}.fillC{fill:#c3d6ee}.hole{fill:#fffdf8}
.secA,.secB{stroke:#1d2430;stroke-width:1.6}
.hatchA{stroke:#2f6db5;stroke-width:1.1}.hatchB{stroke:#c2571a;stroke-width:1.1}
.hid,.hidA{fill:none;stroke:#1d2430;stroke-width:1;stroke-dasharray:5 3}
.ctr{stroke:#8a8f99;stroke-width:.8;stroke-dasharray:12 3 2 3}
.tan{stroke:#1d2430;stroke-width:.6}
.phan,.phanB{fill:none;stroke:#a08a5c;stroke-width:1;stroke-dasharray:14 3 3 3}.phl{fill:#8a744a;font-size:11px;font-style:italic}
.brk{stroke:#1d2430;stroke-width:1;stroke-dasharray:2 2}
.ext{stroke:var(--dim);stroke-width:.7}.dim{fill:none;stroke:var(--dim);stroke-width:.9}
.ldr{fill:none;stroke:var(--dim);stroke-width:.8}.ldr0{stroke:var(--dim);stroke-width:.8}
.arrow{fill:var(--dim)}.dimt{fill:var(--dim);font-size:12px;font-weight:600}.pn{fill:#5f8f80;font-weight:400;font-size:10.5px;font-family:ui-monospace,Menlo,monospace}
.note{fill:var(--muted);font-size:11px}.plbl{fill:var(--ink);font-size:12px;font-weight:600}
section.tables{padding:0 36px 48px;display:grid;grid-template-columns:repeat(auto-fit,minmax(460px,1fr));gap:18px}
section.tables div{background:var(--paper);border:1px solid var(--line);border-radius:8px;padding:12px 16px}
h2{font-size:16px;margin:4px 0 8px}table{border-collapse:collapse;width:100%;font-size:13px}
td,th{border-bottom:1px solid var(--line);padding:5px 6px;text-align:left;vertical-align:top}th{color:var(--muted);font-weight:600}
td code{font-family:ui-monospace,Menlo,monospace;font-size:12px}
"""

def table(rows, head):
    h = "".join(f"<th>{x}</th>" for x in head)
    b = "".join("<tr>" + "".join(f"<td>{'<code>' + x + '</code>' if i == 0 and head[0] == 'Parameter' else x}</td>"
                                 for i, x in enumerate(r)) + "</tr>" for r in rows)
    return f"<table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>"

def arc_pts(cu, cv, r, a0, a1, n=8):
    """Points on an arc centered at (cu, cv), from a0 to a1 degrees (model coordinates)."""
    return [(cu + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cv + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def page(title, intro, views, param_rows=None, check_rows=None, out=None,
         legend_parts=(("pa", "part A"), ("pb", "part B")), spec=None):
    """Write the spec drawing page: header, legend, views, parameter and check tables.

    With spec (from load_spec), the tables and the output path come from the spec file and
    the page records the source hash."""
    meta = ""
    if spec is not None:
        param_rows = param_rows if param_rows is not None else spec.param_rows
        check_rows = check_rows if check_rows is not None else spec.check_rows
        out = out or spec.out
        meta = f'<meta name="{SOURCE_META}" content="{source_hash(spec.path, spec.script)}">'
    parts = "".join(f'<span><i class="sw {k}"></i>{n}</span>' for k, n in legend_parts)
    html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">{meta}
<title>{title} · spec drawing</title><style>{CSS}</style></head><body>
<header><h1>{title} — spec drawing</h1><p>{intro}</p></header>
<div class="legend"><span><i class="sw"></i>visible edge</span><span><i class="sw h"></i>hidden edge</span>
<span><i class="sw c"></i>center line</span><span><i class="sw d"></i>dimension · <code>parameter</code></span>{parts}</div>
<main>
{"".join(views)}
</main>
<section class="tables"><div><h2>Parameters</h2>{table(param_rows, ("Parameter", "Value", "Comment"))}</div>
<div><h2>Checks (expected values from the brief and catalogs)</h2>{table(check_rows, ("#", "Check", "Expected"))}</div></section>
</body></html>"""
    with open(out, "w") as fh:
        fh.write(html)
    return out
