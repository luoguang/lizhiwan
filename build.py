"""One-click build: regenerate posts from source novels, then build the Hexo site.

Usage:
    python build.py            # incremental sync + hexo generate
    python build.py --serve    # build, then start local preview server
    python build.py --clean    # clean public before generate
    python build.py --force    # rewrite all generated posts and clean public
    python build.py --no-regen # skip post regeneration, just build
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HEXO = ROOT / "node_modules" / ".bin" / ("hexo.cmd" if sys.platform == "win32" else "hexo")


def run(cmd, cwd=ROOT):
    print(f"\n>>> {' '.join(str(c) for c in cmd)}")
    result = subprocess.run([str(c) for c in cmd], cwd=cwd, shell=sys.platform == "win32")
    if result.returncode != 0:
        raise RuntimeError(f"Command failed with exit code {result.returncode}: {cmd[0]}")


def build(clean=False, regen=True, force=False, serve=False):
    if not HEXO.exists():
        raise RuntimeError("Hexo not found. Run `npm install` in the project root first.")

    if regen:
        cmd = [sys.executable, ROOT / "generate_posts.py"]
        if force:
            cmd.append("--force")
        run(cmd)

    run([sys.executable, ROOT / "generate_txt.py"])

    if clean or force:
        run([HEXO, "clean"])
    run([HEXO, "generate"])

    (ROOT / "public" / ".nojekyll").write_text("", encoding="utf-8")

    print("\nBuild complete. Output: public/")
    if serve:
        print("Starting preview server at http://localhost:4000/ (Ctrl+C to stop)")
        run([HEXO, "server", "-p", "4000"])


def main():
    parser = argparse.ArgumentParser(description="Build the Hexo novel site.")
    parser.add_argument("--serve", action="store_true", help="start local preview server after build")
    parser.add_argument("--no-regen", action="store_true", help="skip regenerating posts from source novels")
    parser.add_argument("--clean", action="store_true", help="run hexo clean before generate")
    parser.add_argument("--force", action="store_true", help="rewrite all generated files and clean")
    args = parser.parse_args()
    try:
        build(clean=args.clean, regen=not args.no_regen, force=args.force, serve=args.serve)
    except RuntimeError as exc:
        sys.exit(str(exc))


if __name__ == "__main__":
    main()
