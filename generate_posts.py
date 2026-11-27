"""Generate Hexo posts from the three novel chapter directories."""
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
        "chapters": SRC / "回声囚笼" / "分章" / "回声囚笼_正文",
        "cover": SRC / "回声囚笼" / "封面" / "封面_回声囚笼_ChatGPT新图2_排版版.png",
        "cover_file": "echo-cage.png",
        "date": datetime(2026, 4, 29),
    },
    {
        "name": "金鱼还在",
        "chapters": SRC / "金鱼还在" / "分章" / "金鱼还在_正文",
        "cover": SRC / "金鱼还在" / "封面" / "封面_金鱼还在_ChatGPT新图_排版版.png",
        "cover_file": "goldfish.png",
        "date": datetime(2026, 3, 21),
    },
    {
        "name": "十六月囚笼",
        "chapters": SRC / "十六月囚笼" / "分章" / "《十六月囚笼》正文_重写版",
        "cover": SRC / "十六月囚笼" / "封面" / "封面.png",
        "cover_file": "sixteen-moon.png",
        "date": datetime(2026, 2, 14),
    },
]


def clean(text: str) -> str:
    """Normalize line endings and strip trailing whitespace per line."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return "\n".join(line.rstrip() for line in text.split("\n")).strip()


def main():
    COVERS.mkdir(parents=True, exist_ok=True)
    total = 0

    for novel in NOVELS:
        category_dir = POSTS / novel["name"]
        category_dir.mkdir(parents=True, exist_ok=True)

        # Copy cover image into Hexo source
        cover_dst = COVERS / novel["cover_file"]
        shutil.copy2(novel["cover"], cover_dst)

        files = sorted(novel["chapters"].glob("*.txt"))
        print(f"{novel['name']}: {len(files)} chapters")

        for i, path in enumerate(files):
            raw = path.read_text(encoding="utf-8")
            content = clean(raw)

            # First non-empty line is the chapter title
            lines = content.split("\n")
            title = next((ln.strip() for ln in lines if ln.strip()), path.stem)
            body = "\n".join(lines[1:]).strip()

            # Extract chapter number from filename for ordering
            m = re.search(r"第(\d+)章", path.stem)
            chapter = int(m.group(1)) if m else i + 1

            # Newest date on chapter 01 so the default -date order reads
            # chronologically (chapter 01 first), with novels kept in blocks.
            date = novel["date"] - timedelta(days=i)
            date_str = date.strftime("%Y-%m-%d %H:%M:%S")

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

            out = category_dir / f"{path.stem}.md"
            out.write_text(front_matter + body + "\n", encoding="utf-8")
            total += 1

    print(f"\nTotal posts generated: {total}")


if __name__ == "__main__":
    main()
