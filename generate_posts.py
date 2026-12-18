"""Generate Hexo posts from novel sources (local directory or Gitee repo).

Each novel is either:
  - "dir":   a 分章 directory containing one .txt per chapter
  - "single": one full-text .txt with inline "第X章　标题" chapter markers

Source is selected in source_config.json:
  - "local": read from a local directory
  - "git":   clone/pull a git repo into a local cache, then read from it
"""
from pathlib import Path
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime, timedelta
from typing import Literal, TypedDict

DST = Path(__file__).resolve().parent
POSTS = DST / "source" / "_posts"
COVERS = DST / "source" / "images" / "covers"
CONFIG_FILE = DST / "source_config.json"

DEFAULT_CONFIG = {
    "mode": "local",
    "local_dir": r"D:\新建文件夹 (2)",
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
    cover_file: str
    date: datetime


def build_novels(src: Path) -> list[Novel]:
    return [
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

CN_DIGITS = {"零": 0, "一": 1, "二": 2, "三": 3, "四": 4,
             "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
CHAPTER_RE = re.compile(r"^第([一二三四五六七八九十百零]+)章[\s\u3000]+(.+)$")
IMAGE_EXTS = ("*.png", "*.jpg", "*.jpeg", "*.webp", "*.gif", "*.bmp")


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
    """Convert a Chinese numeral (e.g. 八, 十二) to an int."""
    if s in CN_DIGITS:
        return CN_DIGITS[s]
    if s.startswith("十"):
        return 10 + (CN_DIGITS.get(s[1:], 0) if len(s) > 1 else 0)
    if "十" in s:
        tens, ones = s.split("十", 1)
        return CN_DIGITS.get(tens, 1) * 10 + (CN_DIGITS.get(ones, 0) if ones else 0)
    return 0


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
    """Return [(stem, title, body)] from one-file-per-chapter directory."""
    result = []
    for file in sorted(path.glob("*.txt")):
        content = clean(file.read_text(encoding="utf-8"))
        lines = content.split("\n")
        title = next((ln.strip() for ln in lines if ln.strip()), file.stem)
        body = "\n".join(lines[1:]).strip()
        result.append((file.stem, title, body))
    return result


def read_single(path: Path):
    """Split a full text into chapters at inline '第X章　标题' markers."""
    result = []
    stem = title = None
    num = 0
    buf = []
    for line in path.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n"):
        m = CHAPTER_RE.match(line.strip())
        if m:
            if title is not None:
                result.append((stem, title, "\n".join(buf).strip()))
            num = cn_to_int(m.group(1))
            title = f"第{num:02d}章 {m.group(2).strip()}"
            stem = f"第{num:02d}章_{m.group(2).strip()}"
            buf = []
        elif title is not None:
            if line.strip() == "《落瓷》":  # repeated page header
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


def main():
    cfg = load_config()
    src = resolve_source(cfg)
    print(f"Source ({cfg['mode']}): {src}")

    clear_generated()
    COVERS.mkdir(parents=True, exist_ok=True)
    total = 0

    for novel in build_novels(src):
        category_dir = POSTS / novel["name"]
        category_dir.mkdir(parents=True, exist_ok=True)

        cover_src = find_cover(novel["cover_dir"])
        shutil.copy2(cover_src, COVERS / novel["cover_file"])
        print(f"  cover: {cover_src.name}")

        if novel["type"] == "dir":
            chapters = read_dir(novel["chapters"])
        else:
            chapters = read_single(novel["chapters"])
        print(f"{novel['name']}: {len(chapters)} chapters")

        for i, (stem, title, body) in enumerate(chapters):
            # Newest date on chapter 01 so the default -date order reads
            # chronologically, with novels kept in blocks.
            date = novel["date"] - timedelta(days=i)
            date_str = date.strftime("%Y-%m-%d %H:%M:%S")

            m = re.search(r"第(\d+)章", stem)
            chapter = int(m.group(1)) if m else i + 1

            front_matter = (
                "---\n"
                f"title: {title}\n"
                f"date: {date_str}\n"
                "categories:\n"
                f"  - {novel['name']}\n"
                f"cover: /images/covers/{novel['cover_file']}\n"
                f"chapter: {chapter}\n"
                "---\n\n"
            )

            (category_dir / f"{stem}.md").write_text(
                front_matter + to_markdown(body) + "\n", encoding="utf-8"
            )
            total += 1

    print(f"\nTotal posts generated: {total}")


if __name__ == "__main__":
    main()
