"""Generate Hexo posts from novel sources (local directory or Gitee repo).

Each novel is either:
  - "dir":   a 分章 directory containing one .txt or .md per chapter
  - "single": one full-text .txt / .md with inline "第X章 标题" chapter markers

Markdown sources keep their Markdown syntax (and optional YAML front matter);
plain-text sources keep the existing behavior. Encodings UTF-8 (with/without BOM)
and GB18030 are auto-detected.

Source is selected in source_config.json:
  - "local": read from a local directory
  - "git":   clone/pull a git repo into a local cache, then read from it
"""
from pathlib import Path
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime, timedelta
from typing import Literal, TypedDict

DST = Path(__file__).resolve().parent.parent
POSTS = DST / "source" / "_posts"
COVERS = DST / "source" / "images" / "covers"
CONFIG_FILE = DST / "source_config.json"
CACHE_FILE = DST / ".sync_cache.json"

DEFAULT_CONFIG = {
    "mode": "local",
    "local_dir": r"..\lzw",
    "git_url": "https://gitee.com/luoguang/luzhiwan.git",
    "git_branch": "master",
    "cache_dir": ".source_cache"
}


def load_config():
    """Load source_config.json, filling in defaults for missing keys."""
    cfg = dict(DEFAULT_CONFIG)
    if CONFIG_FILE.exists():
        cfg.update(json.loads(CONFIG_FILE.read_text(encoding="utf-8")))
    return cfg


def resolve_source(cfg):
    """Return the Path to novel sources, cloning/updating git if configured."""
    if cfg["mode"] == "local":
        path = Path(cfg["local_dir"]).expanduser()
        if not path.is_absolute():
            path = DST / path
        if not path.is_dir():
            sys.exit(f"Local source directory not found: {path}")
        return path

    if cfg["mode"] == "git":
        cache = Path(cfg["cache_dir"]).expanduser()
        if not cache.is_absolute():
            cache = DST / cache
        if (cache / ".git").exists():
            print(f"Updating source repo in {cache} ...")
            subprocess.run(["git", "-C", str(cache), "fetch", "--all"], check=True)
            subprocess.run(
                ["git", "-C", str(cache), "reset", "--hard", f"origin/{cfg['git_branch']}"],
                check=True
            )
        else:
            print(f"Cloning {cfg['git_url']} into {cache} ...")
            cache.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(
                ["git", "clone", "--depth", "1", "-b", cfg["git_branch"],
                 cfg["git_url"], str(cache)],
                check=True
            )
        return cache

    sys.exit(f"Unknown source mode: {cfg['mode']} (expected 'local' or 'git')")


class Novel(TypedDict):
    name: str
    type: Literal["dir", "single"]
    chapters: Path
    cover_dir: Path
    cover_file: str | None
    date: datetime


NAME_SUFFIX_RE = re.compile(
    r"(_正文(_V\d+)?|_V\d+|_改造版|_分章|_定稿|_终稿|_完整版)+$", re.I
)


def infer_name(path: Path) -> str:
    """Derive a display/category name from a source file or directory."""
    if path.is_file():
        stem = NAME_SUFFIX_RE.sub("", path.stem)
        return stem.strip("_ -") or path.stem
    if path.name in ("分章", "封面") and path.parent.name:
        return path.parent.name
    return path.name


def extra_novel(entry: dict, index: int) -> Novel | None:
    """Turn a source_config.json 'extra_sources' entry into a Novel."""
    raw = str(entry.get("path", "")).strip()
    if not raw:
        return None
    path = Path(raw).expanduser()
    if not path.is_absolute():
        path = DST / path
    if not path.exists():
        print(f"  [跳过] 扫描源不存在: {path}")
        return None

    kind = entry.get("type", "").lower()
    if kind not in ("dir", "single"):
        kind = "single" if path.is_file() else "dir"

    base = path.parent if path.is_file() else path
    chapters = path if kind == "single" else (
        path / "分章" if (path / "分章").is_dir() else path
    )

    cover_dir = Path(entry["cover_dir"]).expanduser() if entry.get("cover_dir") else base / "封面"
    if not cover_dir.is_absolute():
        cover_dir = DST / cover_dir
    cover_file = None
    if cover_dir.is_dir():
        try:
            cover_src = find_cover(cover_dir)
            ext = cover_src.suffix.lower() or ".png"
            cover_file = f"extra-{index:02d}-{safe_name(infer_name(path))}{ext}"
        except FileNotFoundError:
            pass

    date_raw = str(entry.get("date", "")).strip()
    try:
        date = datetime.strptime(date_raw[:10], "%Y-%m-%d")
    except ValueError:
        date = datetime.fromtimestamp(path.stat().st_mtime).replace(
            hour=0, minute=0, second=0, microsecond=0
        )

    return {
        "name": str(entry.get("name") or infer_name(path)).strip() or f"作品{index:02d}",
        "type": kind,
        "chapters": chapters,
        "cover_dir": cover_dir,
        "cover_file": cover_file,
        "date": date,
    }


def build_novels(src: Path, cfg: dict | None = None) -> list[Novel]:
    novels: list[Novel] = [
        {
            "name": "温柔予你",
            "type": "dir",
            "chapters": src / "温柔予你" / "分章",
            "cover_dir": src / "温柔予你" / "封面",
            "cover_file": "wenrou.png",
            "date": datetime(2026, 6, 1),
        },
        {
            "name": "回声囚笼",
            "type": "dir",
            "chapters": src / "回声囚笼" / "分章",
            "cover_dir": src / "回声囚笼" / "封面",
            "cover_file": "echo-cage.png",
            "date": datetime(2026, 4, 29),
        },
        {
            "name": "金鱼还在",
            "type": "dir",
            "chapters": src / "金鱼还在" / "分章",
            "cover_dir": src / "金鱼还在" / "封面",
            "cover_file": "goldfish.png",
            "date": datetime(2026, 3, 21),
        },
        {
            "name": "漫长的失踪",
            "type": "dir",
            "chapters": src / "漫长的失踪" / "分章",
            "cover_dir": src / "漫长的失踪" / "封面",
            "cover_file": "manchang.png",
            "date": datetime(2026, 2, 14),
        },
        {
            "name": "碎瓷无声",
            "type": "dir",
            "chapters": src / "碎瓷无声" / "分章",
            "cover_dir": src / "碎瓷无声" / "封面",
            "cover_file": "suici.png",
            "date": datetime(2026, 1, 8),
        },
    ]

    for i, entry in enumerate((cfg or {}).get("extra_sources", []), 1):
        extra = extra_novel(entry, i)
        if extra is not None:
            novels.append(extra)
    return novels


CN_DIGITS = {"零": 0, "〇": 0, "一": 1, "二": 2, "三": 3, "四": 4,
             "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
# Matches: "第1章 标题", "第一章　标题", "第一章《标题》", "# 第一章　标题", "## 第一章《标题》"
CHAPTER_LINE_RE = re.compile(
    r"^#{0,6}\s*第\s*([0-9]+|[一二三四五六七八九十百零〇]+)\s*章"
    r"[\s\u3000_：:·\-—]*[《〈]?\s*(.+?)\s*[》〉]?\s*$"
)
MD_HEADING_RE = re.compile(r"^#{1,6}\s+(.+?)\s*$")
YAML_DELIM_RE = re.compile(r"^-{3,}\s*$")
INVALID_NAME_RE = re.compile(r'[\\/:*?"<>|\r\n\t]')
SOURCE_GLOBS = ("*.txt", "*.md")
IMAGE_EXTS = ("*.png", "*.jpg", "*.jpeg", "*.webp", "*.gif", "*.bmp")


def read_text_auto(path: Path) -> str:
    """Decode UTF-8 (with/without BOM) or legacy GB18030 text."""
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "gb18030"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def split_front_matter(text: str) -> tuple[dict[str, str], str]:
    """Strip a leading YAML front-matter block, returning (fields, body)."""
    lines = text.split("\n")
    if not lines or not YAML_DELIM_RE.match(lines[0].strip()):
        return {}, text
    end = next((i for i in range(1, min(len(lines), 40))
                if YAML_DELIM_RE.match(lines[i].strip())), None)
    if end is None:
        return {}, text
    fields = {}
    for line in lines[1:end]:
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_-]*):\s*(.*)$", line)
        if m:
            fields[m.group(1)] = m.group(2).strip().strip("'\"")
    return fields, "\n".join(lines[end + 1:]).strip()


def safe_name(text: str) -> str:
    """Sanitize a string for use in a Windows filename."""
    return INVALID_NAME_RE.sub("_", text).strip(" .")


def yaml_scalar(text: str) -> str:
    """Quote a YAML scalar only when needed, preserving existing plain titles."""
    if any(c in text for c in ":#[]{}&*!|>\"'%@`") or text.startswith("- "):
        return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'
    return text


def find_cover(cover_dir: Path) -> Path:
    """Pick the cover image from a directory regardless of its filename."""
    images = [f for ext in IMAGE_EXTS for f in cover_dir.glob(ext)]
    if not images:
        raise FileNotFoundError(f"No cover image found in {cover_dir}")
    final = [f for f in images if "定稿" in f.stem]
    if final:
        return max(final, key=lambda f: f.stat().st_mtime)
    # Prefer the newest file when several images exist
    return max(images, key=lambda f: f.stat().st_mtime)


def cn_to_int(s: str) -> int:
    """Convert an Arabic or Chinese numeral (e.g. 8, 十二, 一百二十) to an int."""
    if s.isdigit():
        return int(s)
    total = section = 0
    for ch in s:
        if ch in CN_DIGITS:
            section = CN_DIGITS[ch]
        elif ch == "十":
            section = (section or 1) * 10
            total += section
            section = 0
        elif ch == "百":
            section = (section or 1) * 100
            total += section
            section = 0
    return total + section


def clean(text: str) -> str:
    """Normalize line endings and strip trailing whitespace per line."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return "\n".join(line.rstrip() for line in text.split("\n")).strip()


SCENE_BREAK_RE = re.compile(r"^\s*(?:-{3,}|\*{3,}|_{3,})\s*$")


def to_markdown(body: str) -> str:
    """Isolate scene-break lines so Markdown renders them as <hr>, not headings."""
    out: list[str] = []
    for line in body.split("\n"):
        if SCENE_BREAK_RE.match(line):
            out.extend(["", "---", ""])
        else:
            out.append(line)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip()


def read_dir(path: Path):
    """Return [(stem, title, body)] from a one-file-per-chapter .txt/.md directory.

    If both .txt and .md exist for the same stem, .md wins; otherwise the newest
    modified file wins.
    """
    by_stem: dict[str, Path] = {}
    for pattern in SOURCE_GLOBS:
        for file in path.glob(pattern):
            if file.name.startswith("~$") or "旧版备份" in file.stem:
                continue
            prev = by_stem.get(file.stem)
            if prev is None:
                by_stem[file.stem] = file
            elif (file.suffix.lower() == ".md" and prev.suffix.lower() != ".md") or (
                file.suffix.lower() == prev.suffix.lower()
                and file.stat().st_mtime > prev.stat().st_mtime
            ):
                by_stem[file.stem] = file

    result = []
    for stem, file in sorted(by_stem.items(), key=lambda kv: kv[0]):
        content = clean(read_text_auto(file))
        fm: dict[str, str] = {}
        if file.suffix.lower() == ".md":
            fm, content = split_front_matter(content)
            lines = content.split("\n")
            heading = MD_HEADING_RE.match(lines[0]) if lines else None
            if heading:
                title = heading.group(1).strip()
                body = "\n".join(lines[1:]).strip()
            elif fm.get("title"):
                title = fm["title"]
                body = content
            else:
                title = next((ln.strip() for ln in lines if ln.strip()), stem)
                body = "\n".join(lines[1:]).strip()
        else:
            lines = content.split("\n")
            title = next((ln.strip() for ln in lines if ln.strip()), stem)
            body = "\n".join(lines[1:]).strip()
        result.append((stem, title, body))
    return result


def read_single(path: Path):
    """Split a full .txt/.md text into chapters at inline '第X章 标题' markers."""
    if path.is_dir():
        candidates = [
            f for pattern in SOURCE_GLOBS
            for f in path.glob(pattern)
            if "正文" in f.stem and "旧版备份" not in f.stem
        ]
        if not candidates:
            raise FileNotFoundError(f"No full-text source found in {path}")
        path = max(candidates, key=lambda f: (f.suffix.lower() == ".md", f.stat().st_mtime))

    content = clean(read_text_auto(path))
    if path.suffix.lower() == ".md":
        _, content = split_front_matter(content)

    result = []
    stem = title = None
    buf = []
    for line in content.split("\n"):
        stripped = line.strip()
        m = CHAPTER_LINE_RE.match(stripped)
        if m and len(m.group(2)) <= 60:
            if title is not None:
                result.append((stem, title, "\n".join(buf).strip()))
            num = cn_to_int(m.group(1))
            ch_title = safe_name(m.group(2).strip())
            title = f"第{num:02d}章 {ch_title}"
            stem = f"第{num:02d}章_{ch_title}"
            buf = []
        elif title is not None:
            if stripped == "《落瓷》":  # repeated page header
                continue
            buf.append(line.rstrip())
    if title is not None:
        result.append((stem, title, "\n".join(buf).strip()))
    return result


def clear_generated():
    """Remove previously generated posts/covers so renamed novels leave no leftovers."""
    if POSTS.exists():
        for child in POSTS.iterdir():
            if child.is_dir():
                shutil.rmtree(child)
            else:
                child.unlink()
    if COVERS.exists():
        for child in COVERS.iterdir():
            if child.is_file():
                child.unlink()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_cache() -> dict:
    if CACHE_FILE.exists():
        try:
            return json.loads(CACHE_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return {}
    return {}


def save_cache(cache: dict):
    CACHE_FILE.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")


def write_if_changed(path: Path, text: str, cache: dict, stats: dict) -> None:
    digest = sha256_bytes(text.encode("utf-8"))
    rel = path.relative_to(DST).as_posix()
    if cache.get(rel) == digest and path.exists():
        stats["skipped"] += 1
        return
    existed = path.exists()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    cache[rel] = digest
    stats["updated" if existed else "created"] += 1


def copy_cover_if_changed(src: Path, dst: Path, cache: dict, stats: dict) -> None:
    data = src.read_bytes()
    digest = sha256_bytes(data)
    rel = dst.relative_to(DST).as_posix()
    if cache.get(rel) == digest and dst.exists():
        stats["skipped"] += 1
        return
    existed = dst.exists()
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(data)
    cache[rel] = digest
    stats["updated" if existed else "created"] += 1


def prune_generated(expected: set[str], novels: list[Novel], cache: dict, stats: dict) -> None:
    """Remove generated files that no longer exist in source, leaving manual posts intact."""
    for novel in novels:
        category_dir = POSTS / novel["name"]
        if category_dir.is_dir():
            for f in category_dir.glob("*.md"):
                rel = f.relative_to(DST).as_posix()
                if rel not in expected:
                    f.unlink()
                    stats["deleted"] += 1
                    cache.pop(rel, None)
        if not novel.get("cover_file"):
            continue
        cover = COVERS / novel["cover_file"]
        rel = cover.relative_to(DST).as_posix()
        if cover.is_file() and rel not in expected:
            cover.unlink()
            stats["deleted"] += 1
            cache.pop(rel, None)
    for rel in list(cache.keys()):
        if rel not in expected:
            cache.pop(rel, None)


def main():
    parser = argparse.ArgumentParser(description="Sync novel chapters into Hexo posts.")
    parser.add_argument("--force", action="store_true", help="rewrite every generated file")
    args = parser.parse_args()

    cfg = load_config()
    src = resolve_source(cfg)
    print(f"Source ({cfg['mode']}): {src}")

    novels = build_novels(src, cfg)
    cache = {} if args.force else load_cache()
    stats = {"created": 0, "updated": 0, "skipped": 0, "deleted": 0}
    expected: set[str] = set()

    if args.force:
        clear_generated()
    COVERS.mkdir(parents=True, exist_ok=True)
    total = 0
    active_novels: list[Novel] = []

    for novel in novels:
        category_dir = POSTS / novel["name"]
        category_dir.mkdir(parents=True, exist_ok=True)

        if novel.get("cover_file"):
            cover_src = find_cover(novel["cover_dir"])
            cover_dst = COVERS / novel["cover_file"]
            copy_cover_if_changed(cover_src, cover_dst, cache, stats)
            expected.add(cover_dst.relative_to(DST).as_posix())
            print(f"  cover: {cover_src.name}")

        if novel["type"] == "dir":
            chapters = read_dir(novel["chapters"])
        else:
            chapters = read_single(novel["chapters"])
        print(f"{novel['name']}: {len(chapters)} chapters")
        if not chapters:
            print(f"  [警告] 未找到章节，保留已有文章: {novel['chapters']}")
            continue
        active_novels.append(novel)

        for i, (stem, title, body) in enumerate(chapters):
            # Newest date on chapter 01 so the default -date order reads
            # chronologically, with novels kept in blocks.
            date = novel["date"] - timedelta(days=i)
            date_str = date.strftime("%Y-%m-%d %H:%M:%S")

            m = re.search(r"第(\d+)章", stem)
            chapter = int(m.group(1)) if m else i + 1

            cover_line = (
                f"cover: /images/covers/{novel['cover_file']}\n"
                if novel.get("cover_file") else ""
            )
            front_matter = (
                "---\n"
                f"title: {yaml_scalar(title)}\n"
                f"date: {date_str}\n"
                "categories:\n"
                f"  - {novel['name']}\n"
                f"{cover_line}"
                f"chapter: {chapter}\n"
                "---\n\n"
            )

            target = category_dir / f"{safe_name(stem)}.md"
            write_if_changed(target, front_matter + to_markdown(body) + "\n", cache, stats)
            expected.add(target.relative_to(DST).as_posix())
            total += 1

    if total == 0:
        print("[错误] 所有作品均未找到章节，已中止同步，不清理已有文章与缓存")
        sys.exit(1)

    prune_generated(expected, active_novels, cache, stats)
    save_cache(cache)
    print(
        f"\nTotal posts: {total} | created {stats['created']}, updated {stats['updated']}, "
        f"skipped {stats['skipped']}, deleted {stats['deleted']}"
    )


if __name__ == "__main__":
    main()
