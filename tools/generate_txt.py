"""Merge generated chapter posts into one downloadable TXT per novel."""
from pathlib import Path
import html
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
POSTS = ROOT / "source" / "_posts"
OUT = ROOT / "source" / "downloads"

BOOKS = ["温柔予你", "回声囚笼", "金鱼还在", "漫长的失踪", "碎瓷无声"]

FRONT_MATTER_RE = re.compile(r"^---\n(.*?)\n---\n?", re.S)
TAG_RE = re.compile(r"<[^>]+>")


def parse_post(path: Path):
    text = path.read_text(encoding="utf-8")
    match = FRONT_MATTER_RE.match(text)
    if not match:
        return None
    meta, body = match.group(1), text[match.end():]

    title_match = re.search(r"^title:\s*(.+)$", meta, re.M)
    chapter_match = re.search(r"^chapter:\s*(\d+)$", meta, re.M)
    if not title_match:
        return None

    title = title_match.group(1).strip().strip("'\"")
    chapter = int(chapter_match.group(1)) if chapter_match else 0
    return chapter, title, clean_body(body)


def clean_body(body: str) -> str:
    body = body.replace("\r\n", "\n").replace("\r", "\n")
    body = re.sub(r"<br\s*/?>", "\n", body, flags=re.I)
    body = TAG_RE.sub("", body)
    body = html.unescape(body)
    body = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", body)
    body = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", body)
    body = re.sub(r"^\s{0,3}#{1,6}\s*", "", body, flags=re.M)
    body = body.replace("**", "").replace("__", "")
    body = re.sub(r"\n{3,}", "\n\n", body)
    return body.strip()


def main():
    if not POSTS.is_dir():
        sys.exit(f"Posts directory not found: {POSTS}")

    OUT.mkdir(parents=True, exist_ok=True)
    # Remove stale downloads so renamed/removed books leave no old files behind.
    expected = {f"{book}.txt" for book in BOOKS}
    for old in OUT.glob("*.txt"):
        if old.name not in expected:
            old.unlink()
    total = 0

    for book in BOOKS:
        book_dir = POSTS / book
        if not book_dir.is_dir():
            print(f"skip missing book: {book}")
            continue

        chapters = []
        for path in book_dir.glob("*.md"):
            parsed = parse_post(path)
            if parsed:
                chapters.append(parsed)
        if not chapters:
            print(f"skip empty book: {book}")
            continue

        chapters.sort(key=lambda item: item[0])
        parts = [f"《{book}》", ""]
        for _chapter, title, body in chapters:
            parts.append(title)
            parts.append("")
            if body:
                parts.append(body)
                parts.append("")

        text = "\n".join(parts).rstrip() + "\n"
        target = OUT / f"{book}.txt"
        content = text.encode("utf-8-sig")
        if not (target.exists() and target.read_bytes() == content):
            target.write_bytes(content)
            print(f"  updated: {target.name}")
        total += 1
        print(f"{book}: {len(chapters)} chapters, {len(text)} chars -> {target.relative_to(ROOT)}")

    print(f"\nTXTs generated: {total}")


if __name__ == "__main__":
    main()
