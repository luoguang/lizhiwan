"""One-command publish: check -> incremental build -> check -> commit -> push both remotes.

Usage:
    python tools/deploy.py            # full publish
    python tools/deploy.py --dry-run  # check + build only, no commit/push
    python tools/deploy.py --force    # rewrite all generated files and clean before publish
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from check import check as run_check
import build as site_build


def git(args: list[str]) -> str:
    cmd = ["git", *args]
    result = subprocess.run(
        cmd, cwd=ROOT, capture_output=True, text=True,
        encoding="utf-8", errors="replace"
    )
    if result.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {result.stderr.strip() or result.stdout.strip()}")
    return result.stdout.strip()


def commit_message() -> str:
    staged = git(["diff", "--cached", "--name-status"])
    posts = [line for line in staged.splitlines() if line.split("\t")[-1].startswith("source/_posts/")]
    added = sum(1 for line in posts if line.startswith("A"))
    modified = sum(1 for line in posts if line.startswith("M"))
    deleted = sum(1 for line in posts if line.startswith("D"))
    parts = [f"更新站点: 新增 {added} / 修改 {modified} / 删除 {deleted} 章"] if posts else ["更新站点配置"]
    return "；".join(parts)


def deploy(dry_run=False, clean=False, force=False, log=print) -> dict:
    os.environ["PYTHONIOENCODING"] = "utf-8"
    log("[1/5] 发布前体检…")
    result = run_check(built=False)
    log(f"      文章 {result['stats']['posts']} 篇，错误 {len(result['errors'])}，警告 {len(result['warnings'])}")
    for item in result["errors"]:
        log("      [错误] " + item)
    for item in result["warnings"]:
        log("      [警告] " + item)
    if not result["ok"]:
        raise RuntimeError("体检未通过，已阻断发布")

    log("[2/5] 同步与构建…")
    site_build.build(clean=clean, regen=True, force=force)
    log("      构建完成：public/")

    log("[3/5] 构建后自检…")
    built = run_check(built=True)
    for item in built["errors"]:
        log("      [错误] " + item)
    if not built["ok"]:
        raise RuntimeError("构建产物自检未通过，已阻断发布")

    if dry_run:
        log("预检完成（未提交、未推送）")
        return {"status": "dry-run", "check": result}

    log("[4/5] 提交变更…")
    status = git(["status", "--porcelain"])
    if not status:
        log("      工作区无变更，跳过提交与推送")
        return {"status": "unchanged", "check": result}
    git(["add", "-A"])
    msg = commit_message()
    git(["commit", "-m", msg])
    log("      " + msg)

    log("[5/5] 推送 Gitee 与 GitHub…")
    git(["push", "origin", "main"])
    log("      origin (Gitee) 已推送")
    git(["push", "github", "main"])
    log("      github (GitHub) 已推送，Actions 将自动构建")
    log("发布完成。Gitee Pages 请到仓库 Pages 页面手动点「更新」。")
    return {"status": "published", "check": result, "message": msg}


def main():
    parser = argparse.ArgumentParser(description="One-command publish.")
    parser.add_argument("--dry-run", action="store_true", help="check and build only")
    parser.add_argument("--clean", action="store_true", help="run hexo clean before generate")
    parser.add_argument("--force", action="store_true", help="rewrite all generated files and clean")
    args = parser.parse_args()
    try:
        deploy(dry_run=args.dry_run, clean=args.clean, force=args.force)
    except (RuntimeError, SystemExit) as exc:
        sys.exit(str(exc) or "发布失败")


if __name__ == "__main__":
    main()
