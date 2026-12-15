#!/usr/bin/env python3
"""Revisions of a part: parts/<name>/spec/, model/, renders/ and CHANGELOG.md.

Every revision has its own spec, parts/<name>/spec/rev-<N>.md, its own drawing script,
drawing/rev-<N>.py (reads the spec, writes spec/rev-<N>.html), its own SolidCraft model, model/rev-<N>.sc, and its own render folder,
renders/rev-<N>/ (<stage>-<view>.png, stage = concept | change-<what> | final). The current
revision is the highest N. CHANGELOG.md (newest first) says why each revision exists and what
changed. A released revision's spec, drawing, model and renders are read-only.

  python3 tools/part_rev.py status <name>
      Current revision, spec, drawing, model and render files, labels in brief/report,
      locks, and drawings older than their spec or script.
      Exit 1 if something is inconsistent.
  python3 tools/part_rev.py new <name> [--origin TEXT] [--summary TEXT]
      Open rev. N+1 after a released rev. N: copy spec/rev-N.md to spec/rev-<N+1>.md as a
      draft, drawing/rev-N.py to drawing/rev-<N+1>.py and model/rev-N.sc to model/rev-<N+1>.sc
      (editable), create renders/rev-<N+1>/, add a draft entry at the top of CHANGELOG.md, and
      set the brief label to the new revision.
  python3 tools/part_rev.py release <name> [--accept-failing]
      Mark the current revision released in CHANGELOG.md (date = today) and make its
      spec, drawing, model and render files read-only. Needs a confirmed spec, an up-to-date drawing,
      model/rev-<N>.sc, renders/rev-<N>/final-iso.png, and report.md for this
      revision saying ALL CHECKS PASS (--accept-failing only if the user accepted failures).
  python3 tools/part_rev.py diff <name> <A> [<B>]
      Parameter and check table changes between spec/rev-A.md and spec/rev-B.md
      (B defaults to the current revision), as Markdown rows for the changelog.

Technical drawings (skill cad-technical-drawings) live in parts/<name>/technical/rev-<N>[.<k>]/: drawings of
the released model/rev-<N>.sc; .<k> is a drawing-only correction (the model is unchanged).
Files: <name>-rev-<N>[.<k>].pdf (stamped), .scdwg (editable source), -<sheet>.png|.dxf|.svg,
and check.md (Model sha256 line + ALL CHECKS PASS). Issued folders are read-only.

  python3 tools/part_rev.py tech-new <name> [--rev N]
      Create the next technical-drawing folder for released rev. N (default: the newest released one):
      technical/rev-N/ the first time, technical/rev-N.1/, .2/... for corrections. Prints the folder
      and the model's sha256 for check.md.
  python3 tools/part_rev.py tech-issue <name> [<folder>]
      Check and issue a technical-drawing folder (default: the newest): the PDF exists, check.md says ALL
      CHECKS PASS and names the sha256 of the model it was drawn from, which must still be
      model/rev-N.sc; then make it read-only and note it in the revision's CHANGELOG.md entry.
"""
import argparse
import datetime
import hashlib
import os
import re
import shutil
import stat
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from spec_drawing import SOURCE_META, md_table, source_hash  # noqa: E402
TEMPLATE = ROOT / "templates" / "changelog.md"
STATUSES = ("draft", "confirmed", "released", "superseded")
ENTRY_RE = re.compile(r"^## rev\. (\d+) [—–-] (\d{4}-\d{2}-\d{2}) [—–-] (\w+)[^\n]*$", re.M)
LABEL_RE = re.compile(r"Revision: rev\. (\d+)")
STATUS_RE = re.compile(r"Status: (draft|confirmed)")
SPEC_FILE_RE = re.compile(r"rev-(\d+)\.(md|html)")
MODEL_FILE_RE = re.compile(r"rev-(\d+)\.sc")
RENDER_DIR_RE = re.compile(r"rev-(\d+)")
RENDER_FILE_RE = re.compile(r"(concept|final|change-[a-z0-9]+(?:-[a-z0-9]+)*)-[a-z0-9.\-]+\.png")


def part_dir(name):
    p = Path(name)
    if not p.is_dir():
        p = ROOT / "parts" / name
    if not p.is_dir():
        sys.exit(f"no part folder: {name}")
    return p.resolve()


def read(p):
    return p.read_text(encoding="utf-8") if p.exists() else None


def head(text, n=8):
    return "\n".join(text.splitlines()[:n]) if text else ""


def today():
    return datetime.date.today().isoformat()


def writable(p):
    return bool(p.stat().st_mode & (stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))


def lock(p):
    os.chmod(p, 0o444)


def changelog(pd):
    text = read(pd / "CHANGELOG.md")
    if text is None:
        return [], ["CHANGELOG.md missing (start it from templates/changelog.md)"]
    entries, problems = [], []
    matches = list(ENTRY_RE.finditer(text))
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        summary = re.search(r"^Summary:\s*(.+)$", text[m.end():end], re.M)
        entries.append({"rev": int(m.group(1)), "date": m.group(2), "status": m.group(3),
                        "summary": summary.group(1).strip() if summary else "",
                        "start": m.start(), "end": m.end()})
    if not entries:
        problems.append("CHANGELOG.md has no '## rev. N — YYYY-MM-DD — status' entry")
    revs = [e["rev"] for e in entries]
    if revs != sorted(revs, reverse=True) or len(set(revs)) != len(revs):
        problems.append(f"CHANGELOG.md revisions must be unique, newest first: {revs}")
    for e in entries:
        if e["status"] not in STATUSES:
            problems.append(f"rev. {e['rev']}: unknown status '{e['status']}'")
    for e in entries[1:]:
        if e["status"] in ("draft", "confirmed"):
            problems.append(f"rev. {e['rev']} is still '{e['status']}' below a newer revision: "
                            "mark it released or superseded")
    return entries, problems


def spec_files(pd):
    """{rev: {"md": Path, "html": Path}} from parts/<name>/spec/, plus stray file names."""
    d = pd / "spec"
    revs, stray = {}, []
    if d.is_dir():
        for p in sorted(d.iterdir()):
            m = SPEC_FILE_RE.fullmatch(p.name)
            if m and p.is_file():
                revs.setdefault(int(m.group(1)), {})[m.group(2)] = p
            else:
                stray.append(p.name)
    return dict(sorted(revs.items())), stray


def model_files(pd):
    """{rev: Path} from parts/<name>/model/, plus stray file names."""
    d = pd / "model"
    revs, stray = {}, []
    if d.is_dir():
        for p in sorted(d.iterdir()):
            m = MODEL_FILE_RE.fullmatch(p.name)
            if m and p.is_file():
                revs[int(m.group(1))] = p
            else:
                stray.append(p.name)
    return dict(sorted(revs.items())), stray


def render_dirs(pd):
    """{rev: Path} of renders/rev-<N>/, plus stray names directly in renders/."""
    d = pd / "renders"
    revs, stray = {}, []
    if d.is_dir():
        for p in sorted(d.iterdir()):
            m = RENDER_DIR_RE.fullmatch(p.name)
            if m and p.is_dir():
                revs[int(m.group(1))] = p
            else:
                stray.append(p.name)
    return dict(sorted(revs.items())), stray


def lock_dir(d):
    for p in d.iterdir():
        if p.is_file():
            lock(p)
    os.chmod(d, 0o555)


TECH_DIR_RE = re.compile(r"rev-(\d+)(?:\.(\d+))?")


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def tech_dirs(pd):
    """[(rev, k, Path)] of technical/rev-N[.k]/ sorted, plus stray names in technical/."""
    d = pd / "technical"
    out, stray = [], []
    if d.is_dir():
        for p in d.iterdir():
            m = TECH_DIR_RE.fullmatch(p.name)
            if m and p.is_dir():
                out.append((int(m.group(1)), int(m.group(2) or 0), p))
            else:
                stray.append(p.name)
    return sorted(out), sorted(stray)


def tech_problems(pd, rev, k, d, entries):
    """Problems with one technical-drawing folder (issued or not)."""
    tag = f"rev-{rev}" + (f".{k}" if k else "")
    stem = f"{pd.name}-{tag}"
    probs = []
    entry = next((e for e in entries if e["rev"] == rev), None)
    if not entry or entry["status"] != "released":
        probs.append(f"technical/{tag}/: rev. {rev} is not released (technical drawings are of released models)")
    name_re = re.compile(rf"{re.escape(stem)}(-[a-z0-9_]+(?:-[a-z0-9_]+)*)?\.(pdf|scdwg|png|dxf|svg)")
    files = sorted(p.name for p in d.iterdir()) if d.is_dir() else []
    for f in files:
        if f != "check.md" and not name_re.fullmatch(f):
            probs.append(f"technical/{tag}/{f}: expected check.md or {stem}[-<sheet>].pdf|scdwg|png|dxf|svg")
    if f"{stem}.pdf" not in files:
        probs.append(f"technical/{tag}/{stem}.pdf missing")
    check = read(d / "check.md")
    if check is None:
        probs.append(f"technical/{tag}/check.md missing")
    else:
        if "ALL CHECKS PASS" not in check:
            probs.append(f"technical/{tag}/check.md does not say ALL CHECKS PASS")
        m = re.search(r"sha256:\s*`?([0-9a-f]{64})", check)
        model = pd / "model" / f"rev-{rev}.sc"
        if not m:
            probs.append(f"technical/{tag}/check.md has no 'sha256: <model hash>' line")
        elif not model.is_file():
            probs.append(f"technical/{tag}/: model/rev-{rev}.sc missing")
        elif m.group(1) != sha256(model):
            probs.append(f"technical/{tag}/ was drawn from another model than model/rev-{rev}.sc")
    return probs


def script_path(pd, n):
    return pd / "drawing" / f"rev-{n}.py"


def drawing_problem(pd, n):
    """None if spec/rev-N.html was generated from the current spec/rev-N.md and drawing/rev-N.py."""
    md, sp, html = pd / "spec" / f"rev-{n}.md", script_path(pd, n), pd / "spec" / f"rev-{n}.html"
    if not sp.is_file():
        return f"drawing/rev-{n}.py missing"
    if not md.is_file():
        return f"spec/rev-{n}.md missing"
    if not html.is_file():
        return f"spec/rev-{n}.html not generated yet: run python3 drawing/rev-{n}.py"
    m = re.search(rf'<meta name="{SOURCE_META}" content="([0-9a-f]+)">', read(html))
    if not m:
        return f"spec/rev-{n}.html has no source hash (regenerate it with drawing/rev-{n}.py)"
    if m.group(1) != source_hash(md, sp):
        return f"spec/rev-{n}.html is older than spec/rev-{n}.md or drawing/rev-{n}.py: run python3 drawing/rev-{n}.py"
    return None


def label_of(p):
    t = read(p)
    if t is None:
        return None
    m = LABEL_RE.search(head(t))
    return int(m.group(1)) if m else "?"


def cmd_status(a):
    pd = part_dir(a.part)
    entries, problems = changelog(pd)
    warnings = []
    revs, stray = spec_files(pd)
    cur = entries[0] if entries else None
    print(f"Part: {pd.name}")
    if cur:
        print(f"Current: rev. {cur['rev']} ({cur['status']}, {cur['date']}) {cur['summary']}")
        older = ", ".join(f"rev. {e['rev']} {e['status']}" for e in entries[1:])
        if older:
            print(f"Older:   {older}")

    print("Spec files (spec/):")
    if not revs:
        problems.append("no spec/rev-<N>.md")
        print("  none")
    for r, files in revs.items():
        md, html = files.get("md"), files.get("html")
        locked = all(not writable(p) for p in files.values())
        notes = []
        if not md:
            problems.append(f"spec/rev-{r}.html has no spec/rev-{r}.md")
        if md and not html and not (cur and r == cur["rev"]):  # current: reported under Drawings
            warnings.append(f"spec/rev-{r}.md has no drawing spec/rev-{r}.html")
        if md and label_of(md) != r:
            problems.append(f"spec/rev-{r}.md says rev. {label_of(md)}")
        entry = next((e for e in entries if e["rev"] == r), None)
        if not entry:
            problems.append(f"spec/rev-{r}.md has no CHANGELOG.md entry")
        final = entry and entry["status"] in ("released", "superseded")
        if final and not locked:
            problems.append(f"spec/rev-{r} is {entry['status']} but writable (it must be read-only)")
        if entry and entry["status"] in ("draft", "confirmed") and locked:
            problems.append(f"spec/rev-{r} is {entry['status']} but read-only")
        if md:
            st = STATUS_RE.search(head(read(md)))
            notes.append(st.group(1) if st else "no Status")
            if entry and st and entry["status"] in ("draft", "confirmed") and st.group(1) != entry["status"]:
                problems.append(f"spec/rev-{r}.md says {st.group(1)}, CHANGELOG.md says {entry['status']}")
        notes.append("read-only" if locked else "editable")
        print(f"  rev. {r}: {', '.join(sorted(files))}  ({', '.join(notes)})")
    for s in stray:
        problems.append(f"spec/{s}: not a rev-<N>.md / rev-<N>.html file")
    if cur and revs and max(revs) != cur["rev"]:
        problems.append(f"newest spec is rev. {max(revs)}, CHANGELOG.md says rev. {cur['rev']}")
    for e in entries:
        if e["rev"] not in revs and e["status"] != "superseded":
            problems.append(f"rev. {e['rev']} ({e['status']}) has no spec/rev-{e['rev']}.md")
    for old in ("spec.md", "spec.html"):
        if (pd / old).exists():
            problems.append(f"{old} at the part root: specs live in spec/rev-<N>.md")

    models, mstray = model_files(pd)
    print("Models (model/):")
    if not models:
        print("  none")
    for r, mp in models.items():
        entry = next((e for e in entries if e["rev"] == r), None)
        locked = not writable(mp)
        if not entry:
            problems.append(f"model/rev-{r}.sc has no CHANGELOG.md entry")
        elif entry["status"] in ("released", "superseded") and not locked:
            problems.append(f"model/rev-{r}.sc is {entry['status']} but writable (it must be read-only)")
        elif entry["status"] in ("draft", "confirmed") and locked:
            problems.append(f"model/rev-{r}.sc is {entry['status']} but read-only")
        print(f"  rev. {r}: rev-{r}.sc  ({'read-only' if locked else 'editable'})")
    for s in mstray:
        problems.append(f"model/{s}: not a rev-<N>.sc file")
    for e in entries:
        if e["status"] == "released" and e["rev"] not in models:
            problems.append(f"rev. {e['rev']} is released but has no model/rev-{e['rev']}.sc")
    if cur and models and max(models) > cur["rev"]:
        problems.append(f"newest model is rev. {max(models)}, CHANGELOG.md says rev. {cur['rev']}")
    for p in sorted(pd.glob("*.sc")):
        problems.append(f"{p.name} at the part root: models live in model/rev-<N>.sc")

    rdirs, rstray = render_dirs(pd)
    print("Renders (renders/):")
    if not rdirs:
        print("  none")
    for r, d in rdirs.items():
        entry = next((e for e in entries if e["rev"] == r), None)
        files = sorted(p.name for p in d.iterdir())
        bad = [f for f in files if not RENDER_FILE_RE.fullmatch(f)]
        locked = not (d.stat().st_mode & stat.S_IWUSR) and all(not writable(d / f) for f in files)
        if bad:
            problems.append(f"renders/rev-{r}/: names not <stage>-<view>.png: {bad}")
        if not entry:
            problems.append(f"renders/rev-{r}/ has no CHANGELOG.md entry")
        elif entry["status"] in ("released", "superseded") and not locked:
            problems.append(f"renders/rev-{r}/ is {entry['status']} but writable (it must be read-only)")
        elif entry["status"] in ("draft", "confirmed") and locked:
            problems.append(f"renders/rev-{r}/ is {entry['status']} but read-only")
        print(f"  rev. {r}: {len(files)} ({', '.join(files)})  ({'read-only' if locked else 'editable'})")
    for s in rstray:
        problems.append(f"renders/{s}: renders live in renders/rev-<N>/")
    for e in entries:
        if e["status"] == "released" and not (pd / "renders" / f"rev-{e['rev']}" / "final-iso.png").is_file():
            problems.append(f"rev. {e['rev']} is released but has no renders/rev-{e['rev']}/final-iso.png")
    for link in sorted(set(re.findall(r"renders/[^)`\s]+\.png", read(pd / "report.md") or ""))):
        if not (pd / link).is_file():
            problems.append(f"report.md links {link}, which does not exist")

    print("Drawings (drawing/):")
    ddir = pd / "drawing"
    dfiles = sorted(p.name for p in ddir.iterdir()) if ddir.is_dir() else []
    for name in dfiles:
        m = re.fullmatch(r"rev-(\d+)\.py", name)
        if not m:
            if name != "__pycache__":
                problems.append(f"drawing/{name}: drawing scripts are named rev-<N>.py")
            continue
        r = int(m.group(1))
        entry = next((e for e in entries if e["rev"] == r), None)
        locked = not writable(ddir / name)
        if not entry:
            problems.append(f"drawing/{name} has no CHANGELOG.md entry")
        elif entry["status"] in ("released", "superseded") and not locked:
            problems.append(f"drawing/{name} is {entry['status']} but writable (it must be read-only)")
        elif entry["status"] in ("draft", "confirmed") and locked:
            problems.append(f"drawing/{name} is {entry['status']} but read-only")
        dp = drawing_problem(pd, r)
        print(f"  rev. {r}: {name}  ({'read-only' if locked else 'editable'}; {dp or 'drawing up to date'})")
        if dp:
            problems.append(dp)
    for r in revs:
        if not script_path(pd, r).is_file():
            (problems if cur and r == cur["rev"] else warnings).append(f"drawing/rev-{r}.py missing")

    print("Technical drawings (technical/):")
    tdirs, tstray = tech_dirs(pd)
    if not tdirs:
        print("  none")
    for rev, k, d in tdirs:
        issued = not (d.stat().st_mode & stat.S_IWUSR)
        sp = tech_problems(pd, rev, k, d, entries)
        state = "issued, read-only" if issued else "draft"
        print(f"  {d.name}: {len(list(d.iterdir()))} files ({state}{'; ' + str(len(sp)) + ' problem(s)' if sp else ''})")
        (problems if issued else warnings).extend(sp)
    for s in tstray:
        problems.append(f"technical/{s}: technical drawings live in technical/rev-<N>[.<k>]/")

    print("Labels:")
    for name, p in (("brief.md", pd / "brief.md"), ("report.md", pd / "report.md")):
        r = label_of(p)
        note = ""
        if r is None:
            note = "missing"
        elif r == "?":
            note = "no revision label"
            problems.append(f"{name}: {note}")
        elif cur and r != cur["rev"]:
            if name == "report.md" and cur["status"] in ("draft", "confirmed"):
                note = f"from rev. {r}: stale until delivery"
                warnings.append(f"report.md is from rev. {r}")
            else:
                note = f"says rev. {r}, current is rev. {cur['rev']}"
                problems.append(f"{name}: {note}")
        print(f"  {name:28} {('rev. ' + str(r)) if isinstance(r, int) else '-':8} {note}")

    for w in warnings:
        print(f"WARNING: {w}")
    for p in problems:
        print(f"PROBLEM: {p}")
    print("OK" if not problems else f"{len(problems)} problem(s)")
    return 1 if problems else 0


def set_label(text, new_rev, n=8):
    """Replace the first 'Revision: rev. N' within the first n lines."""
    lines = text.splitlines(keepends=True)
    for i, line in enumerate(lines[:n]):
        if LABEL_RE.search(line):
            lines[i] = LABEL_RE.sub(f"Revision: rev. {new_rev}", line, count=1)
            return "".join(lines), True
    return text, False


def template_entry():
    t = read(TEMPLATE)
    m = ENTRY_RE.search(t.replace("<N>", "0").replace("<YYYY-MM-DD>", "2000-01-01"))
    if not m:
        sys.exit("templates/changelog.md has no entry block")
    return t[t.index("## rev. <N>"):].rstrip() + "\n"


def cmd_new(a):
    pd = part_dir(a.part)
    entries, problems = changelog(pd)
    if problems:
        sys.exit("fix CHANGELOG.md first:\n  " + "\n  ".join(problems))
    cur = entries[0]
    n, nn = cur["rev"], cur["rev"] + 1
    if cur["status"] != "released":
        sys.exit(f"rev. {n} is '{cur['status']}', not released: keep working in spec/rev-{n}.md")
    revs, _ = spec_files(pd)
    src = revs.get(n, {}).get("md")
    if not src:
        sys.exit(f"spec/rev-{n}.md missing")
    dst = pd / "spec" / f"rev-{nn}.md"
    if dst.exists():
        sys.exit(f"{dst.relative_to(ROOT)} already exists")

    text, ok = set_label(read(src), nn)
    if not ok:
        sys.exit(f"spec/rev-{n}.md has no 'Revision: rev. N' label")
    text = STATUS_RE.sub("Status: draft", text, count=1)
    text = text.replace(f"spec/rev-{n}.html", f"spec/rev-{nn}.html").replace(f"rev-{n}.html", f"rev-{nn}.html")
    dst.write_text(text, encoding="utf-8")

    models, _ = model_files(pd)
    model_note = "no model to copy"
    if n in models:
        mdst = pd / "model" / f"rev-{nn}.sc"
        shutil.copyfile(models[n], mdst)
        os.chmod(mdst, 0o644)
        model_note = f"model/rev-{nn}.sc (copied from rev. {n}; open and save this one)"

    (pd / "renders" / f"rev-{nn}").mkdir(parents=True, exist_ok=True)

    entry = template_entry()
    entry = entry.replace("## rev. <N> — <YYYY-MM-DD> — draft", f"## rev. {nn} — {today()} — draft")
    entry = entry.replace("<N>", str(nn))
    if a.origin:
        entry = re.sub(r"^Origin: .*$", f"Origin: {a.origin}", entry, count=1, flags=re.M)
    if a.summary:
        entry = re.sub(r"^Summary: .*$", f"Summary: {a.summary}", entry, count=1, flags=re.M)
    log = read(pd / "CHANGELOG.md")
    (pd / "CHANGELOG.md").write_text(log[:cur["start"]] + entry + "\n" + log[cur["start"]:], encoding="utf-8")

    brief = pd / "brief.md"
    if brief.exists():
        t, ok = set_label(read(brief), nn)
        if ok:
            brief.write_text(t, encoding="utf-8")
    sp, script_note = script_path(pd, n), "no drawing script to copy"
    if sp.is_file():
        t = read(sp).replace(f"rev. {n}", f"rev. {nn}").replace(f"rev-{n}", f"rev-{nn}")
        script_path(pd, nn).write_text(t, encoding="utf-8")
        os.chmod(script_path(pd, nn), 0o644)
        script_note = f"drawing/rev-{nn}.py"
    print(f"opened rev. {nn}: spec/rev-{nn}.md (draft, copied from rev. {n}), {script_note}, {model_note}, "
          f"renders/rev-{nn}/, CHANGELOG.md entry, brief label. Fill the entry's Origin, Summary and Why next.")
    return 0


def cmd_release(a):
    pd = part_dir(a.part)
    entries, problems = changelog(pd)
    if problems:
        sys.exit("fix CHANGELOG.md first:\n  " + "\n  ".join(problems))
    cur = entries[0]
    n = cur["rev"]
    if cur["status"] == "released":
        sys.exit(f"rev. {n} is already released")
    if cur["status"] != "confirmed":
        sys.exit(f"rev. {n} is '{cur['status']}' in CHANGELOG.md: the spec gate sets it to confirmed first")
    revs, _ = spec_files(pd)
    files = revs.get(n, {})
    if "md" not in files or "html" not in files:
        sys.exit(f"spec/rev-{n}.md and spec/rev-{n}.html must both exist")
    st = STATUS_RE.search(head(read(files["md"])))
    if not st or st.group(1) != "confirmed":
        sys.exit(f"spec/rev-{n}.md is not confirmed (the user has not passed the spec gate)")
    if label_of(pd / "report.md") != n:
        sys.exit(f"report.md is not labeled rev. {n}")
    if "ALL CHECKS PASS" not in read(pd / "report.md") and not a.accept_failing:
        sys.exit("report.md does not say ALL CHECKS PASS (use --accept-failing only if the user accepted it)")
    for name in ("brief.md",):
        if label_of(pd / name) != n:
            sys.exit(f"{name} is not labeled rev. {n}")
    dp = drawing_problem(pd, n)
    if dp:
        sys.exit(dp)
    models, _ = model_files(pd)
    if n not in models:
        sys.exit(f"model/rev-{n}.sc missing (save the SolidCraft design there)")
    rdir = pd / "renders" / f"rev-{n}"
    if not (rdir / "final-iso.png").is_file():
        sys.exit(f"renders/rev-{n}/final-iso.png missing (final renders come before delivery)")

    log = read(pd / "CHANGELOG.md")
    line = log[cur["start"]:cur["end"]]
    new_line = f"## rev. {n} — {today()} — released"
    (pd / "CHANGELOG.md").write_text(log[:cur["start"]] + new_line + log[cur["end"]:], encoding="utf-8")
    for p in list(files.values()) + [models[n], script_path(pd, n)]:
        lock(p)
    lock_dir(rdir)
    print(f"released rev. {n} ({line.strip()} → {new_line}); spec/rev-{n}.md, .html, drawing/rev-{n}.py, "
          f"model/rev-{n}.sc and renders/rev-{n}/ are read-only")
    return 0


def cmd_tech_new(a):
    pd = part_dir(a.part)
    entries, problems = changelog(pd)
    if problems:
        sys.exit("fix CHANGELOG.md first:\n  " + "\n  ".join(problems))
    released = [e["rev"] for e in entries if e["status"] == "released"]
    if not released:
        sys.exit("no released revision: technical drawings are made from a released model")
    rev = int(a.rev) if a.rev else max(released)
    if rev not in released:
        sys.exit(f"rev. {rev} is not released")
    model = pd / "model" / f"rev-{rev}.sc"
    if not model.is_file():
        sys.exit(f"model/rev-{rev}.sc missing")
    tdirs, _ = tech_dirs(pd)
    same = [(k, d) for r, k, d in tdirs if r == rev]
    for k, d in same:
        if d.stat().st_mode & stat.S_IWUSR:
            sys.exit(f"technical/{d.name}/ is not issued yet: keep working there")
    k = max(k for k, _ in same) + 1 if same else 0
    tag = f"rev-{rev}" + (f".{k}" if k else "")
    d = pd / "technical" / tag
    d.mkdir(parents=True)
    print(f"created technical/{tag}/ for model/rev-{rev}.sc")
    print(f"files: {pd.name}-{tag}.pdf, {pd.name}-{tag}.scdwg, {pd.name}-{tag}-<sheet>.png|.dxf, check.md")
    print(f"model sha256: {sha256(model)}")
    return 0


def cmd_tech_issue(a):
    pd = part_dir(a.part)
    entries, problems = changelog(pd)
    if problems:
        sys.exit("fix CHANGELOG.md first:\n  " + "\n  ".join(problems))
    tdirs, _ = tech_dirs(pd)
    if not tdirs:
        sys.exit("no technical-drawing folder (run tech-new)")
    if a.folder:
        pick = [x for x in tdirs if x[2].name == Path(a.folder).name]
        if not pick:
            sys.exit(f"no technical/{Path(a.folder).name}/")
        rev, k, d = pick[0]
    else:
        rev, k, d = tdirs[-1]
    if not (d.stat().st_mode & stat.S_IWUSR):
        sys.exit(f"technical/{d.name}/ is already issued")
    probs = tech_problems(pd, rev, k, d, entries)
    if probs:
        sys.exit("cannot issue:\n  " + "\n  ".join(probs))
    lock_dir(d)
    log = read(pd / "CHANGELOG.md")
    entry = next(e for e in entries if e["rev"] == rev)
    nxt = [e for e in entries if e["start"] > entry["start"]]
    end = nxt[0]["start"] if nxt else len(log)
    line = f"Technical drawings: `technical/{d.name}/` issued {today()}"
    body = log[entry["end"]:end].rstrip("\n") + "\n" + line + "\n\n"
    (pd / "CHANGELOG.md").write_text(log[:entry["end"]] + body + log[end:], encoding="utf-8")
    print(f"issued technical/{d.name}/ (read-only); noted in the rev. {rev} CHANGELOG.md entry")
    return 0


def cmd_diff(a):
    pd = part_dir(a.part)
    revs, _ = spec_files(pd)
    if not revs:
        sys.exit("no spec/rev-<N>.md")
    ra = int(a.a)
    rb = int(a.b) if a.b else max(revs)
    for r in (ra, rb):
        if "md" not in revs.get(r, {}):
            sys.exit(f"no spec/rev-{r}.md")
    ta, tb = read(revs[ra]["md"]), read(revs[rb]["md"])
    print(f"# {pd.name}: rev. {ra} → rev. {rb}\n")

    pa = {r[0]: r for r in md_table(ta, "Parameters") if r and r[0]}
    pb = {r[0]: r for r in md_table(tb, "Parameters") if r and r[0]}
    show = lambda r: r[1] if len(r) < 3 or r[1] == r[2] else f"{r[1]} (= {r[2]})"
    print("## Parameter changes\n| Name | Before | After | Reason |\n|---|---|---|---|")
    n = 0
    for k in list(pa) + [k for k in pb if k not in pa]:
        before = show(pa[k]) if k in pa else "—"
        after = (show(pb[k]) + (" (added)" if k not in pa else "")) if k in pb else "— (removed)"
        if before != after:
            print(f"| {k} | {before} | {after} | |")
            n += 1
    if not n:
        print("| none | | | |")

    ca = {r[0]: r for r in md_table(ta, "Checks") if r and r[0]}
    cb = {r[0]: r for r in md_table(tb, "Checks") if r and r[0]}
    desc = lambda r: f"{r[1]}: {r[3]}" if len(r) > 3 else " · ".join(r[1:])
    print("\n## Check changes\n| # | Before | After |\n|---|---|---|")
    n = 0
    for k in list(ca) + [k for k in cb if k not in ca]:
        before = desc(ca[k]) if k in ca else "— (added)"
        after = desc(cb[k]) if k in cb else "— (removed)"
        if before != after:
            print(f"| {k} | {before} | {after} |")
            n += 1
    if not n:
        print("| none | | |")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("status"); s.add_argument("part")
    n = sub.add_parser("new"); n.add_argument("part")
    n.add_argument("--origin"); n.add_argument("--summary")
    r = sub.add_parser("release"); r.add_argument("part"); r.add_argument("--accept-failing", action="store_true")
    d = sub.add_parser("diff"); d.add_argument("part"); d.add_argument("a"); d.add_argument("b", nargs="?")
    tn = sub.add_parser("tech-new"); tn.add_argument("part"); tn.add_argument("--rev")
    ti = sub.add_parser("tech-issue"); ti.add_argument("part"); ti.add_argument("folder", nargs="?")
    a = ap.parse_args()
    sys.exit({"status": cmd_status, "new": cmd_new, "release": cmd_release, "diff": cmd_diff,
              "tech-new": cmd_tech_new, "tech-issue": cmd_tech_issue}[a.cmd](a))


if __name__ == "__main__":
    main()
