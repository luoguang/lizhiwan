"""One-click build: regenerate posts from source novels, then build the Hexo site.

Usage:
    python build.py            # regenerate posts + clean + generate
    python build.py --serve    # build, then start local preview server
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
        sys.exit(f"Command failed with exit code {result.returncode}: {cmd[0]}")


def main():
    parser = argparse.ArgumentParser(description="Build the 囚笼三部曲 Hexo blog.")
    parser.add_argument("--serve", action="store_true", help="start local preview server after build")
    parser.add_argument("--no-regen", action="store_true", help="skip regenerating posts from source novels")
    args = parser.parse_args()

    if not HEXO.exists():
        sys.exit("Hexo not found. Run `npm install` in the project root first.")

    if not args.no_regen:
        run([sys.executable, ROOT / "generate_posts.py"])

    run([sys.executable, ROOT / "generate_txt.py"])

    run([HEXO, "clean"])
    run([HEXO, "generate"])

    # Disable Jekyll processing on GitHub Pages
    (ROOT / "public" / ".nojekyll").write_text("", encoding="utf-8")

    print("\n✅ Build complete. Output: public/")
    if args.serve:
        print("Starting preview server at http://localhost:4000/ (Ctrl+C to stop)")
        run([HEXO, "server", "-p", "4000"])


if __name__ == "__main__":
    main()
