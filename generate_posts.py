"""Generate Hexo posts from the novel sources in D:\\新建文件夹 (2).

Each novel is either:
  - "dir":   a 分章 directory containing one .txt per chapter
  - "single": one full-text .txt with inline "第X章　标题" chapter markers
"""
from pathlib import Path
import re
import shutil
from datetime import datetime, timedelta

SRC = Path(r"D:\新建文件夹 (2)")
DST = Path(r"c:\Users\luoguang\CodeBuddy\butterfly")
POSTS = DST / "source" / "_posts"
COVERS = DST / "source" / "images" / "covers"

NOVELS = [
    {
        "name": "回声囚笼",
        "type": "dir",
        "chapters": SRC / "回声囚笼" / "分章",
        "cover_dir": SRC / "回声囚笼" / "封面",
        "cover_file": "echo-cage.png",
        "date": datetime(2026, 4, 29),
    },
    {
        "name": "金鱼还在",
        "type": "dir",
        "chapters": SRC / "金鱼还在" / "分章",
        "cover_dir": SRC / "金鱼还在" / "封面",
        "cover_file": "goldfish.png",
        "date": datetime(2026, 3, 21),
    },
    {
        "name": "无期之笼",
        "type": "dir",
        "chapters": SRC / "无期之笼" / "分章",
        "cover_dir": SRC / "无期之笼" / "封面",
        "cover_file": "wuqi-cage.png",
        "date": datetime(2026, 2, 14),
    },
    {
        "name": "落瓷",
        "type": "single",
        "chapters": SRC / "落瓷" / "落瓷_正文.txt",
        "cover_dir": SRC / "落瓷" / "封面",
        "cover_file": "luoci.png",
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
    clear_generated()
    COVERS.mkdir(parents=True, exist_ok=True)
    total = 0

    for novel in NOVELS:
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
                front_matter + body + "\n", encoding="utf-8"
            )
            total += 1

    print(f"\nTotal posts generated: {total}")


if __name__ == "__main__":
    main()
