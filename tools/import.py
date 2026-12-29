"""One-step import: copy source files into the project, split chapters, build site.

Usage:
    python tools/import.py <file-or-dir> [more...]      # import + build
    python tools/import.py <path> --no-build            # import + split only

Step 1: copy source .txt/.md (and sibling 封面/ if any) into source/_incoming/<name>/
Step 2: register the local copy in source_config.json extra_sources
Step 3: run build.py (generate_posts.py auto-splits chapters -> hexo generate)
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(TOOLS))
import generate_posts as gp  # noqa: E402

CONFIG = ROOT / "source_config.json"
INCOMING = ROOT / "source" / "_incoming"
BUILTIN = {"温柔予你", "回声囚笼", "金鱼还在", "漫长的失踪", "碎瓷无声"}
SKIP_NAMES = {".git", "旧版备份", "__pycache__"}
TEXT_EXTS = {".txt", ".md"}


def load_cfg() -> dict:
    return json.loads(CONFIG.read_text(encoding="utf-8")) if CONFIG.is_file() else {}


def save_cfg(cfg: dict):
    CONFIG.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def copy_if_changed(src: Path, dst: Path) -> bool:
    """Copy only when content differs; return True if written."""
    if dst.is_file() and digest(src) == digest(dst):
        return False
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return True


def copy_tree(src: Path, dst: Path) -> tuple[int, int]:
    written = skipped = 0
    for item in sorted(src.rglob("*")):
        rel = item.relative_to(src)
        if any(part in SKIP_NAMES or part.startswith("~$") for part in rel.parts):
            continue
        target = dst / rel
        if item.is_dir():
            target.mkdir(parents=True, exist_ok=True)
        elif item.is_file():
            if copy_if_changed(item, target):
                written += 1
            else:
                skipped += 1
    return written, skipped


def unique_name(name: str, entries: list[dict]) -> str:
    used = {str(e.get("name", "")).casefold() for e in entries} | {c.casefold() for c in BUILTIN}
    if name.casefold() not in used:
        return name
    suffix = datetime.now().strftime("%m%d%H%M")
    return f"{name}_{suffix}"


def import_one(raw: str, cfg: dict) -> tuple[str, int, int, int] | None:
    """Copy one source into source/_incoming and register it. Returns (name, chapters, copied, skipped)."""
    src = Path(raw).expanduser()
    if not src.is_absolute():
        src = ROOT / src
    if not src.exists():
        print(f"[跳过] 不存在：{src}")
        return None

    entries = cfg.setdefault("extra_sources", [])
    name = gp.infer_name(src).strip() or src.stem
    kind = "single" if src.is_file() else "dir"

    if src.is_file():
        if src.suffix.lower() not in TEXT_EXTS:
            print(f"[跳过] 非正文文件（仅支持 .txt / .md）：{src.name}")
            return None
        # A sibling 封面/ folder is copied alongside so the cover is picked up automatically.
        cover_src = src.parent / "封面"
        rel_cover = cover_src if cover_src.is_dir() else None
        dest_dir = INCOMING / name
        dest = dest_dir / src.name
        copied, skipped = (1, 0) if copy_if_changed(src, dest) else (0, 1)
        if rel_cover:
            c, s = copy_tree(rel_cover, dest_dir / "封面")
            copied += c
            skipped += s
        chapters_path = dest
    else:
        dest_dir = INCOMING / name
        copied, skipped = copy_tree(src, dest_dir)
        chapters_path = dest_dir / "分章" if (dest_dir / "分章").is_dir() else dest_dir

    rel_path = chapters_path.relative_to(ROOT).as_posix()
    entry = {
        "name": name,
        "path": rel_path,
        "type": kind,
        "date": datetime.now().strftime("%Y-%m-%d"),
    }
    existing = next((e for e in entries if str(e.get("name", "")).casefold() == name.casefold()
                     or str(e.get("path", "")).casefold() == rel_path.casefold()), None)
    if existing is not None:
        if existing["name"] != name or existing["path"] != rel_path:
            print(f"  更新扫描源：{existing['name']} -> {rel_path}")
        existing.update(entry)
    else:
        name = unique_name(name, entries)
        entry["name"] = name
        entries.append(entry)

    try:
        chapters = gp.read_single(chapters_path) if kind == "single" else gp.read_dir(chapters_path)
    except (OSError, FileNotFoundError) as exc:
        print(f"  [警告] 暂无法拆章：{exc}")
        chapters = []

    print(f"  导入「{name}」：{'整本拆章' if kind == 'single' else '分章目录'} | "
          f"复制 {copied} / 跳过 {skipped} | 识别 {len(chapters)} 章")
    if not chapters:
        print("  [警告] 未识别到「第X章 标题」标记，请检查源文件格式")
    return entry["name"], len(chapters), copied, skipped


def run_build():
    cmd = [sys.executable, str(ROOT / "tools" / "build.py")]
    print(f"\n>>> {' '.join(cmd)}")
    return subprocess.run(cmd, cwd=ROOT, shell=sys.platform == "win32").returncode


def main():
    p = argparse.ArgumentParser(description="一键导入：复制源文件 → 自动分章 → 生成站点")
    p.add_argument("paths", nargs="+", help="源 .txt/.md 文件或目录")
    p.add_argument("--no-build", action="store_true", help="只复制并注册，不执行生成")
    args = p.parse_args()

    cfg = load_cfg()
    results = []
    for raw in args.paths:
        r = import_one(raw, cfg)
        if r:
            results.append(r)
    if not results:
        print("没有可导入的源文件")
        return
    save_cfg(cfg)
    print(f"\n已复制到本地目录：{INCOMING.relative_to(ROOT).as_posix()}")

    if args.no_build:
        print("已注册扫描源，运行 python tools/build.py 即可生成文章。")
        return
    code = run_build()
    if code != 0:
        sys.exit(code)
    print(f"\n一键导入完成：{len(results)} 部作品，共 {sum(r[1] for r in results)} 章。")


if __name__ == "__main__":
    main()
