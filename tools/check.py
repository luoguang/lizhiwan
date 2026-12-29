"""Pre-publish health check for the Hexo site.

Usage:
    python tools/check.py           # source check
    python tools/check.py --built   # also verify public/ build output
    python tools/check.py --json    # machine-readable output (for the GUI)
"""
import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POSTS = ROOT / "source" / "_posts"
COVERS = ROOT / "source" / "images" / "covers"
PUBLIC = ROOT / "public"

FRONT_MATTER_RE = re.compile(r"^---\n(.*?)\n---\n?", re.S)
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}(?: \d{2}:\d{2}:\d{2})?$")


def normalize(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def parse_front_matter(text: str):
    text = normalize(text)
    m = FRONT_MATTER_RE.match(text)
    if not m:
        return None, text
    meta, body = m.group(1), text[m.end():]
    fields = {}
    lines = meta.splitlines()
    i = 0
    while i < len(lines):
        fm = re.match(r"^([A-Za-z_][A-Za-z0-9_-]*):\s*(.*)$", lines[i])
        if fm:
            key, val = fm.group(1), fm.group(2).strip()
            if not val:
                items = []
                j = i + 1
                while j < len(lines) and re.match(r"^\s+-\s+", lines[j]):
                    items.append(re.sub(r"^\s+-\s+", "", lines[j]).strip())
                    j += 1
                fields[key] = items if items else ""
                i = j
                continue
            fields[key] = val
        i += 1
    return fields, body.strip()


def get_category_per_img() -> dict:
    cfg = ROOT / "_config.butterfly.yml"
    if not cfg.exists():
        return {}
    text = normalize(cfg.read_text(encoding="utf-8"))
    m = re.search(r"^category_per_img:\s*\n((?:\s*-\s+.+\n?)+)", text, re.M)
    if not m:
        return {}
    result = {}
    for line in m.group(1).splitlines():
        item = re.match(r"\s*-\s*([^:]+):\s*(.+)$", line)
        if item:
            result[item.group(1).strip()] = item.group(2).strip().strip("'\"")
    return result


def get_txt_books() -> list:
    script = ROOT / "tools" / "generate_txt.py"
    if not script.exists():
        return []
    text = normalize(script.read_text(encoding="utf-8"))
    m = re.search(r"^BOOKS\s*=\s*\[([^\]]+)\]", text, re.M)
    if not m:
        return []
    return [s.strip().strip("'\"") for s in m.group(1).split(",") if s.strip()]


def check(built: bool = False) -> dict:
    errors, warnings = [], []
    posts = sorted(POSTS.rglob("*.md")) if POSTS.is_dir() else []
    by_category = defaultdict(list)
    categories = set()
    covers = set()

    if not posts:
        errors.append("未找到任何文章：source/_posts 为空或不存在")

    for path in posts:
        rel = path.relative_to(ROOT).as_posix()
        text = path.read_text(encoding="utf-8")
        fields, body = parse_front_matter(text)
        if fields is None:
            errors.append(f"缺少 front matter: {rel}")
            continue

        title = fields.get("title", "")
        date = fields.get("date", "")
        cover = fields.get("cover", "")
        chapter = fields.get("chapter", "")
        raw_cats = fields.get("categories", [])
        if isinstance(raw_cats, str):
            raw_cats = [raw_cats] if raw_cats else []
        cats = [c.strip() for c in raw_cats if c.strip()]

        if not title or "{{" in title:
            errors.append(f"标题异常: {rel}")
        if not date or not DATE_RE.match(date):
            errors.append(f"日期缺失或格式错误: {rel} -> {date}")
        if not cats:
            errors.append(f"缺少 categories: {rel}")
        if not cover:
            warnings.append(f"缺少封面字段: {rel}")
        else:
            cover_path = (ROOT / "source" / cover.lstrip("/")) if cover.startswith("/") else (path.parent / cover)
            covers.add(cover_path.relative_to(ROOT).as_posix())
            if not cover_path.is_file():
                errors.append(f"封面文件不存在: {rel} -> {cover}")
        if not chapter:
            warnings.append(f"缺少 chapter 字段: {rel}")
        elif not chapter.isdigit() or int(chapter) < 1:
            errors.append(f"chapter 非法: {rel} -> {chapter}")
        if len(body) < 30:
            warnings.append(f"正文过短（{len(body)} 字）: {rel}")

        for cat in cats:
            categories.add(cat)
            if chapter and chapter.isdigit():
                by_category[cat].append((int(chapter), rel))

    for cat, entries in sorted(by_category.items()):
        nums = [n for n, _ in entries]
        seen = set()
        for n, rel in entries:
            if n in seen:
                errors.append(f"章号重复: {cat} 第{n}章 -> {rel}")
            seen.add(n)
        missing = sorted(set(range(1, max(nums) + 1)) - seen)
        if missing:
            warnings.append(f"{cat} 章号不连续，缺失: {', '.join(map(str, missing[:12]))}")

    mapped = get_category_per_img()
    missing_map = sorted(categories - set(mapped))
    extra_map = sorted(set(mapped) - categories)
    if missing_map:
        warnings.append("category_per_img 缺少分类: " + ", ".join(missing_map))
    if extra_map:
        warnings.append("category_per_img 存在多余旧项: " + ", ".join(extra_map))

    books = get_txt_books()
    missing_books = sorted(categories - set(books))
    extra_books = sorted(set(books) - categories)
    if missing_books:
        warnings.append("generate_txt.py:BOOKS 缺少分类: " + ", ".join(missing_books))
    if extra_books:
        warnings.append("generate_txt.py:BOOKS 存在多余旧项: " + ", ".join(extra_books))

    if built:
        for name in ("index.html", "search-index.json", "search-index.full.json", ".nojekyll"):
            if not (PUBLIC / name).exists():
                errors.append(f"构建产物缺失: public/{name}")

        idx = PUBLIC / "search-index.json"
        items = []
        if idx.exists():
            try:
                items = json.loads(idx.read_text(encoding="utf-8"))
                if len(items) != len(posts):
                    warnings.append(f"search-index.json 条目数 ({len(items)}) 与文章数 ({len(posts)}) 不一致")
                if not isinstance(items, list):
                    errors.append("search-index.json 不是数组")
                    items = []
            except (json.JSONDecodeError, OSError):
                errors.append("search-index.json 无法解析")

        light_paths = set()
        for item in items:
            p = str(item.get("path", "")).strip("/")
            light_paths.add(p)
            if not (PUBLIC / p / "index.html").is_file():
                errors.append(f"搜索索引指向不存在的页面: {p}")
            if not item.get("excerpt"):
                warnings.append(f"搜索索引缺少正文摘录: {p}")
            elif str(item["excerpt"]).startswith("title:"):
                errors.append(f"搜索索引摘录含 front matter 残留: {p}")

        full = PUBLIC / "search-index.full.json"
        if full.exists():
            try:
                manifest = json.loads(full.read_text(encoding="utf-8"))
                parts = manifest.get("parts", {}) if isinstance(manifest, dict) else {}
                files = manifest.get("files", {}) if isinstance(manifest, dict) else {}
                if not isinstance(parts, dict) or not parts:
                    errors.append("全文索引清单缺少分类分片: search-index.full.json")
                    parts = {}
                if not isinstance(files, dict) or not files:
                    errors.append("全文索引清单缺少文件表: search-index.full.json")
                    files = {}
                referenced = set()
                for cat, flist in parts.items():
                    if not isinstance(flist, list) or not flist:
                        errors.append(f"全文索引分类分片为空: {cat}")
                        continue
                    for rel in flist:
                        rel = str(rel).strip("/")
                        referenced.add(rel)
                        if rel not in files:
                            errors.append(f"全文索引文件表缺少分片: {cat} -> {rel}")
                full_paths = set()
                empty = []
                expected_shards = set()
                for rel, count in files.items():
                    shard = PUBLIC / str(rel).strip("/")
                    if not shard.is_file():
                        errors.append(f"全文索引分片缺失: {rel}")
                        continue
                    expected_shards.add(shard.name)
                    try:
                        rows = json.loads(shard.read_text(encoding="utf-8"))
                    except (json.JSONDecodeError, OSError):
                        errors.append(f"全文索引分片无法解析: {rel}")
                        continue
                    if not isinstance(rows, list):
                        errors.append(f"全文索引分片不是数组: {rel}")
                        continue
                    if len(rows) != count:
                        warnings.append(f"全文索引分片条目数与清单不符: {rel}")
                    for row in rows:
                        p = str(row.get("path", "")).strip("/")
                        full_paths.add(p)
                        if not row.get("text"):
                            empty.append(p)
                if full_paths != light_paths:
                    errors.append("全文索引与轻量索引路径不一致")
                if empty:
                    errors.append(f"全文索引存在空正文: {', '.join(empty[:5])}")
                stale_refs = referenced - set(files)
                if stale_refs:
                    errors.append("全文索引引用了未登记分片: " + ", ".join(sorted(stale_refs)))
                shard_dir = PUBLIC / "search-index.full"
                if shard_dir.is_dir():
                    stale = {p.name for p in shard_dir.glob("*.json")} - expected_shards
                    if stale:
                        warnings.append("存在未引用的全文索引分片（建议全量重建）: " + ", ".join(sorted(stale)))
            except (json.JSONDecodeError, OSError):
                errors.append("search-index.full.json 无法解析")

        dl = PUBLIC / "downloads"
        actual_txt = {p.stem for p in dl.glob("*.txt")} if dl.is_dir() else set()
        if set(books) != actual_txt:
            errors.append(f"public/downloads 与 BOOKS 不一致: 缺 {sorted(set(books) - actual_txt)}，多 {sorted(actual_txt - set(books))}")
        for name in sorted(actual_txt):
            if (dl / f"{name}.txt").stat().st_size == 0:
                errors.append(f"下载文件为空: public/downloads/{name}.txt")

    return {
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "stats": {
            "posts": len(posts),
            "categories": len(categories),
            "covers": len(covers),
        },
    }


def main():
    parser = argparse.ArgumentParser(description="Pre-publish health check.")
    parser.add_argument("--built", action="store_true", help="also check public/ output")
    parser.add_argument("--json", action="store_true", help="output JSON")
    args = parser.parse_args()

    result = check(built=args.built)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        s = result["stats"]
        print(f"[体检] 文章 {s['posts']} 篇 / 分类 {s['categories']} 个 / 封面 {s['covers']} 张")
        print(f"错误 {len(result['errors'])} · 警告 {len(result['warnings'])}")
        for item in result["errors"]:
            print("  [错误] " + item)
        for item in result["warnings"]:
            print("  [警告] " + item)
        print("体检通过，可发布" if result["ok"] else "体检未通过，已阻断发布")
    sys.exit(0 if result["ok"] else 1)


if __name__ == "__main__":
    main()
