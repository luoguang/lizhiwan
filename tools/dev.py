"""Fast preview for editing styles / templates / scripts.

Skips novel sync (generate_posts.py / generate_txt.py). Watches only front-end
files, rebuilds with `hexo generate` on change, and serves public/ over LAN so
a phone can open the mobile layout directly.

Usage:
    python tools/dev.py             # build, serve on :4000, watch for changes
    python tools/dev.py --port 5000 # custom port
"""
import argparse
import os
import socket
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HEXO = ROOT / "node_modules" / ".bin" / ("hexo.cmd" if sys.platform == "win32" else "hexo")

WATCH_DIRS = (
    "source/css",
    "source/js",
    "layout",
    "scripts",
)
WATCH_FILES = (
    "_config.yml",
    "_config.butterfly.yml",
)
WATCH_EXTS = {".css", ".js", ".pug", ".yml", ".yaml", ".json"}


def lan_ip() -> str:
    for host in ("8.8.8.8", "223.5.5.5"):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect((host, 80))
            ip = s.getsockname()[0]
            s.close()
            if ip and not ip.startswith("127."):
                return ip
        except OSError:
            pass
    try:
        return socket.gethostbyname(socket.gethostname())
    except OSError:
        return "127.0.0.1"


def snapshot() -> dict[str, tuple[int, int]]:
    files = []
    for rel in WATCH_DIRS:
        d = ROOT / rel
        if d.is_dir():
            files.extend(p for p in d.rglob("*") if p.is_file() and p.suffix.lower() in WATCH_EXTS)
    for rel in WATCH_FILES:
        p = ROOT / rel
        if p.is_file():
            files.append(p)
    result = {}
    for p in files:
        try:
            st = p.stat()
            result[p.relative_to(ROOT).as_posix()] = (st.st_mtime_ns, st.st_size)
        except OSError:
            pass
    return result


def run_hexo(*args: str) -> bool:
    cmd = [str(HEXO), *args]
    print(f"[{datetime.now():%H:%M:%S}] >>> {' '.join(args)}", flush=True)
    r = subprocess.run(cmd, cwd=ROOT, shell=sys.platform == "win32")
    return r.returncode == 0


def dev(port: int = 4000, clean: bool = False, interval: float = 0.8):
    if not HEXO.is_file():
        raise RuntimeError("Hexo 未安装，请先在项目根目录执行 npm install")

    if clean:
        run_hexo("clean")
    if not run_hexo("generate"):
        raise RuntimeError("初次构建失败")
    (ROOT / "public" / ".nojekyll").write_text("", encoding="utf-8")

    ip = lan_ip()
    root = "/lizhiwan/"
    print(f"\n本机预览：http://localhost:{port}{root}", flush=True)
    print(f"手机扫码/访问：http://{ip}:{port}{root}", flush=True)
    print("监听：source/css, source/js, layout, scripts, _config*.yml（Ctrl+C 停止）\n", flush=True)

    server = subprocess.Popen(
        [str(HEXO), "server", "-s", "-p", str(port), "-i", "0.0.0.0"],
        cwd=ROOT, shell=sys.platform == "win32",
    )
    prev = snapshot()
    try:
        while server.poll() is None:
            time.sleep(interval)
            cur = snapshot()
            if cur == prev:
                continue
            changed = [k for k in set(cur) | set(prev) if cur.get(k) != prev.get(k)]
            prev = cur
            print(f"[{datetime.now():%H:%M:%S}] 检测到变更：{', '.join(sorted(changed)[:6])}", flush=True)
            time.sleep(0.2)  # debounce editors that write in multiple passes
            if run_hexo("generate"):
                (ROOT / "public" / ".nojekyll").write_text("", encoding="utf-8")
                print(f"[{datetime.now():%H:%M:%S}] 已更新 public/，刷新浏览器即可", flush=True)
    except KeyboardInterrupt:
        print("\n停止快速预览", flush=True)
    finally:
        if server.poll() is None:
            server.terminate()
            try:
                server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(server.pid)],
                               capture_output=True, shell=sys.platform == "win32")


def main():
    parser = argparse.ArgumentParser(description="Fast preview for front-end edits.")
    parser.add_argument("--port", type=int, default=4000, help="preview port (default 4000)")
    parser.add_argument("--clean", action="store_true", help="run hexo clean before first build")
    parser.add_argument("--interval", type=float, default=0.8, help="watch interval in seconds")
    args = parser.parse_args()
    try:
        dev(port=args.port, clean=args.clean, interval=args.interval)
    except RuntimeError as exc:
        sys.exit(str(exc))


if __name__ == "__main__":
    main()
