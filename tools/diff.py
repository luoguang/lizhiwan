"""Summarize chapter changes in source/_posts against a git ref (default HEAD).

Usage:
    python tools/diff.py                 # readable summary
    python tools/diff.py --message       # single-line commit message
    python tools/diff.py --json          # machine-readable output
    python tools/diff.py --ref HEAD~1    # compare against an older commit
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
POSTS = ROOT / "source" / "_posts"
PREFIX = "source/_posts/"
FRONT_MATTER_RE = re.compile(r"^---\n(.*?)\n---\n?", re.S)


def git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args], cwd=ROOT, capture_output=True, text=True,
        encoding="utf-8", errors="replace",
    )


def ref_files(ref: str) -> dict[str, str]:
    r = git("ls-tree", "-r", "--name-only", ref, "--", PREFIX)
    if r.returncode != 0:
        return {}
    files = {}
    for rel in r.stdout.splitlines():
        if not rel.startswith(PREFIX) or not rel.endswith(".md"):
            continue
        show = git("show", f"{ref}:{rel}")
        if show.returncode == 0:
            files[rel] = show.stdout
    return files


def work_files() -> dict[str, str]:
    if not POSTS.is_dir():
        return {}
    return {
        p.relative_to(ROOT).as_posix(): p.read_text(encoding="utf-8", errors="replace")
        for p in sorted(POSTS.rglob("*.md"))
    }


def describe(rel: str, text: str) -> str:
    m = FRONT_MATTER_RE.match(text.replace("\r\n", "\n"))
    if not m:
        return rel.removeprefix(PREFIX)
    fields = {}
    lines = m.group(1).splitlines()
    i = 0
    while i < len(lines):
        fm = re.match(r"^([A-Za-z_][A-Za-z0-9_-]*):\s*(.*)$", lines[i])
        if fm:
            key, val = fm.group(1), fm.group(2).strip()
            if not val:
                items, j = [], i + 1
                while j < len(lines) and re.match(r"^\s+-\s+", lines[j]):
                    items.append(re.sub(r"^\s+-\s+", "", lines[j]).strip())
                    j += 1
                fields[key] = items
                i = j
                continue
            fields[key] = val.strip("'\"")
        i += 1
    cats = fields.get("categories", [])
    cat = (cats[0] if isinstance(cats, list) and cats else
           (cats if isinstance(cats, str) else "")).strip("'\"")
    title = fields.get("title", "")
    chapter = fields.get("chapter", "")
    if cat and chapter.isdigit() and not re.match(r"^第[0-9一二三四五六七八九十百零]+章", title):
        label = f"{cat} 第{int(chapter):02d}章"
    else:
        label = cat
    return f"{label} {title}".strip() if label else title or rel.removeprefix(PREFIX)


def summary(ref: str = "HEAD") -> dict:
    old = ref_files(ref)
    new = work_files()
    added = sorted(set(new) - set(old))
    deleted = sorted(set(old) - set(new))
    modified = sorted(k for k in set(new) & set(old) if new[k] != old[k])
    return {
        "ref": ref,
        "added": [{"path": p, "label": describe(p, new[p])} for p in added],
        "modified": [{"path": p, "label": describe(p, new[p])} for p in modified],
        "deleted": [{"path": p, "label": describe(p, old[p])} for p in deleted],
    }


def message(data: dict) -> str:
    a, m, d = len(data["added"]), len(data["modified"]), len(data["deleted"])
    if not (a or m or d):
        return "更新站点配置"
    base = f"更新站点: 新增 {a} / 修改 {m} / 删除 {d} 章"
    details = [x["label"] for x in (data["added"] + data["modified"] + data["deleted"])[:3]]
    return f"{base}（{'、'.join(details)}{'…' if a + m + d > 3 else ''}）" if details else base


def main():
    parser = argparse.ArgumentParser(description="Summarize chapter changes.")
    parser.add_argument("--ref", default="HEAD", help="git ref to compare (default HEAD)")
    parser.add_argument("--message", action="store_true", help="print single-line commit message")
    parser.add_argument("--json", action="store_true", help="print JSON")
    args = parser.parse_args()

    data = summary(args.ref)
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    elif args.message:
        print(message(data))
    else:
        print(f"对比 {args.ref}：新增 {len(data['added'])} / 修改 {len(data['modified'])} / 删除 {len(data['deleted'])} 章")
        for key, sign in (("added", "+"), ("modified", "~"), ("deleted", "-")):
            for item in data[key]:
                print(f"  {sign} {item['label']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
