"""Graphical control panel for the Hexo site (tkinter, zero third-party deps).

Launch: double-click tools/启动工具.bat, or run `pythonw tools/gui.pyw`
"""
import ctypes
import os
from collections import deque
import queue
import re
import subprocess
import sys
import threading

# Declare DPI awareness BEFORE Tk creates its window. Without this, Windows
# renders the UI at 96 DPI and upscales the whole window as a bitmap on a
# 200% display, producing blurry / jagged text and 1px borders.
if sys.platform == "win32":
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass
    try:
        DPI = ctypes.windll.user32.GetDpiForSystem()
    except Exception:
        DPI = 96
else:
    DPI = 96

SCALE = max(1.0, DPI / 96.0)


def px(v: int) -> int:
    """Scale layout pixels to the current DPI."""
    return max(1, int(round(v * SCALE)))


import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
sys.path.insert(0, str(TOOLS))
import sources as src_mgr  # noqa: E402

PYTHON = sys.executable
PYW = PYTHON.lower().endswith("pythonw.exe")

RED = "#d91e3d"
RED_DARK = "#bd1733"
RED_SOFT = "#fff1f4"
BG = "#f6f7f9"
CARD = "#ffffff"
LINE = "#e8eaef"
BTN_BG = "#f8f9fb"
BTN_LINE = "#dfe3e9"
TEXT = "#1f2329"
TEXT_2 = "#5c626c"
TEXT_3 = "#949aa4"
GREEN = "#18a058"
AMBER = "#d98200"
FONT = "Microsoft YaHei UI"
# Hexo / Node colorize logs with ANSI CSI sequences (e.g. ESC[32m ... ESC[39m).
# Tk's Text widget does not interpret them, so strip before display.
ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]")


def python_exe() -> str:
    return str(Path(PYTHON).with_name("python.exe")) if PYW else PYTHON


def run_python(script: str, *args: str) -> list[str]:
    """script is relative to project root, e.g. 'build.py' or 'tools/check.py'."""
    return [python_exe(), str(ROOT / script), *args]


def card(parent, **kw):
    """Single-frame white card with a 1px hairline border."""
    return tk.Frame(parent, bg=CARD, highlightbackground=LINE,
                    highlightcolor=LINE, highlightthickness=px(1), **kw)


def flat_button(parent, text, command, *, primary=False, small=False):
    return tk.Button(
        parent, text=text, command=command,
        font=(FONT, 10 if small else 11, "bold" if primary else "normal"),
        bg=RED if primary else BTN_BG,
        fg="#ffffff" if primary else TEXT,
        # Tk on Windows replaces fg with #6d6d6d when disabled; keep white explicit.
        disabledforeground="#ffffff" if primary else TEXT_3,
        activebackground=RED_DARK if primary else RED_SOFT,
        activeforeground="#ffffff" if primary else RED,
        highlightbackground=RED if primary else BTN_LINE,
        highlightcolor=RED if primary else BTN_LINE,
        highlightthickness=0 if primary else px(1),
        relief="flat", bd=0, cursor="hand2",
        pady=px(6 if small else 9), padx=px(10 if small else 4),
    )


class App:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("站点发布工具")
        w, h = px(920), px(720)
        self.root.geometry(f"{w}x{h}")
        self.root.minsize(px(780), px(620))
        self.root.configure(bg=BG)
        self.root.option_add("*Font", (FONT, 10))
        x = (self.root.winfo_screenwidth() - w) // 2
        y = (self.root.winfo_screenheight() - h) // 2
        self.root.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.q = queue.Queue()
        self.busy = False
        self.daemon = False
        self.stopping = False
        self.proc = None
        self.task_name = ""
        self.tail = deque(maxlen=8)
        self.buttons = []

        self.build_ui()
        self.refresh_sources()
        self.refresh_status()
        self.root.after(60, self.poll_queue)

    def build_ui(self):
        # 顶栏
        top = tk.Frame(self.root, bg=CARD, height=px(56))
        top.pack(fill="x")
        top.pack_propagate(False)
        tk.Frame(top, bg=LINE, height=px(1)).pack(side="bottom", fill="x")

        badge = tk.Label(top, text="书", bg=RED, fg="#ffffff", font=(FONT, 12, "bold"), width=2)
        badge.pack(side="left", padx=(px(20), px(10)), pady=px(10),
                   ipadx=px(3), ipady=px(3))
        box = tk.Frame(top, bg=CARD)
        box.pack(side="left")
        tk.Label(box, text="站点发布工具", bg=CARD, fg=TEXT,
                 font=(FONT, 16, "bold")).pack(anchor="w")
        tk.Label(box, text="同步 · 体检 · 构建 · 发布", bg=CARD, fg=TEXT_3,
                 font=(FONT, 9)).pack(anchor="w")

        self.stop_btn = flat_button(top, "停止", self.stop_process, small=True)
        self.stop_btn.pack(side="right", padx=(0, px(16)))
        self.stop_btn.configure(state="disabled")

        self.dot = tk.Label(top, text="●", bg=CARD, fg=GREEN, font=(FONT, 11))
        self.dot.pack(side="right", padx=(0, px(6)))
        self.task_var = tk.StringVar(value="空闲")
        tk.Label(top, textvariable=self.task_var, bg=CARD, fg=TEXT_2,
                 font=(FONT, 10)).pack(side="right")

        # 概览条
        self.status_var = tk.StringVar(value="准备就绪")
        tk.Label(self.root, textvariable=self.status_var, bg=BG, fg=TEXT_2,
                 font=(FONT, 10), anchor="w").pack(fill="x",
                 padx=px(22), pady=(px(14), px(8)))

        # 主操作区
        panel = card(self.root)
        panel.pack(fill="x", padx=px(20))
        grid = tk.Frame(panel, bg=CARD)
        grid.pack(fill="x", padx=px(14), pady=px(14))
        actions = [
            ("发布前体检", lambda: self.start("体检", run_python("tools/check.py", "--built")), False),
            ("增量构建", lambda: self.start("构建", run_python("build.py")), False),
            ("全量重建", self.confirm_force, False),
            ("发布预检", lambda: self.start("预检", run_python("tools/deploy.py", "--dry-run")), False),
            ("一键发布", self.confirm_publish, True),
            ("快速预览", self.start_dev, False),
            ("变更摘要", lambda: self.start("变更摘要", run_python("tools/diff.py")), False),
            ("本地预览", self.start_preview, False),
            ("打开 public", lambda: self.open_path(ROOT / "public"), False),
            ("打开项目目录", lambda: self.open_path(ROOT), False),
        ]
        for i, (label, cmd, primary) in enumerate(actions):
            btn = flat_button(grid, label, cmd, primary=primary)
            btn.grid(row=i // 5, column=i % 5, sticky="ew",
                     padx=px(5), pady=px(5))
            grid.grid_columnconfigure(i % 5, weight=1)
            self.buttons.append(btn)

        # 扫描源 · 自动拆章
        src_card = card(self.root)
        src_card.pack(fill="x", padx=px(20), pady=(px(12), 0))
        head = tk.Frame(src_card, bg=CARD)
        head.pack(fill="x", padx=px(14), pady=(px(12), px(8)))
        tk.Label(head, text="扫描源 · 自动拆分章节", bg=CARD, fg=TEXT,
                 font=(FONT, 11, "bold")).pack(side="left")

        src_actions = [
            ("添加文件", self.add_source_files, False),
            ("添加目录", self.add_source_dir, False),
            ("移除选中", self.remove_selected, False),
            ("预览拆章", self.preview_selected, False),
            ("一键导入并生成", self.one_click_import, True),
        ]
        for label, cmd, primary in reversed(src_actions):
            btn = flat_button(head, label, cmd, primary=primary, small=True)
            btn.pack(side="right", padx=(px(6), 0))
            self.buttons.append(btn)

        table = tk.Frame(src_card, bg=CARD)
        table.pack(fill="x", padx=px(14), pady=(0, px(12)))
        cols = ("name", "kind", "count", "path")
        self.src_tree = ttk.Treeview(table, columns=cols, show="headings", height=4,
                                     selectmode="browse")
        style = ttk.Style()
        style.configure("Clean.Treeview", background=CARD, fieldbackground=CARD,
                        foreground=TEXT, borderwidth=0, rowheight=px(30), font=(FONT, 10))
        style.configure("Clean.Treeview.Heading", background=BG, foreground=TEXT_2,
                        borderwidth=0, relief="flat", font=(FONT, 10, "bold"))
        style.map("Clean.Treeview.Heading", background=[("active", BG)])
        style.map("Clean.Treeview", background=[("selected", RED_SOFT)],
                  foreground=[("selected", TEXT)])
        self.src_tree.configure(style="Clean.Treeview")
        for col, text, width in (("name", "作品名", 140), ("kind", "类型", 90),
                                 ("count", "章数", 60), ("path", "源路径", 460)):
            self.src_tree.heading(col, text=text, anchor="w")
            self.src_tree.column(col, width=px(width), anchor="w", stretch=(col == "path"))
        sb = ttk.Scrollbar(table, orient="vertical", command=self.src_tree.yview)
        self.src_tree.configure(yscrollcommand=sb.set)
        self.src_tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.src_tree.bind("<Double-1>", lambda e: self.preview_selected())

        # 日志区
        log_head = tk.Frame(self.root, bg=BG)
        log_head.pack(fill="x", padx=px(20), pady=(px(14), px(6)))
        tk.Label(log_head, text="运行日志", bg=BG, fg=TEXT_2, anchor="w",
                 font=(FONT, 10, "bold")).pack(side="left")
        flat_button(log_head, "清空", self.clear_log, small=True).pack(side="right")
        wrap = card(self.root)
        wrap.pack(fill="both", expand=True, padx=px(20), pady=(0, px(16)))
        self.log = tk.Text(wrap, bg=CARD, fg=TEXT, font=("Consolas", 10),
                           relief="flat", wrap="word", state="disabled",
                           padx=px(12), pady=px(10), spacing1=px(2), spacing3=px(2),
                           highlightthickness=0)
        self.log.tag_configure("cmd", foreground=TEXT_3)
        self.log.tag_configure("err", foreground=RED)
        self.log.tag_configure("warn", foreground=AMBER)
        self.log.tag_configure("ok", foreground=GREEN)
        self.log.tag_configure("muted", foreground=TEXT_3, font=(FONT, 10))
        sb = ttk.Scrollbar(wrap, orient="vertical", command=self.log.yview)
        self.log.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.log.pack(side="left", fill="both", expand=True)
        self.log_line("点击上方按钮开始操作，日志会显示在这里。", "muted")

    def clear_log(self):
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.configure(state="disabled")
        self.log_line("日志已清空", "muted")

    def refresh_status(self):
        try:
            posts = list((ROOT / "source" / "_posts").rglob("*.md"))
            cats = {p.parent.name for p in posts}
            cache = ROOT / ".sync_cache.json"
            sync = "增量缓存已就绪" if cache.is_file() else "首次运行将建立增量缓存"
            self.status_var.set(f"文章 {len(posts)} 篇   ·   分类 {len(cats)} 个   ·   {sync}   ·   {ROOT}")
        except OSError:
            self.status_var.set(f"项目目录：{ROOT}")

    def refresh_sources(self):
        for item in self.src_tree.get_children():
            self.src_tree.delete(item)
        entries = src_mgr.load_cfg().get("extra_sources", [])
        for i, entry in enumerate(entries, 1):
            path = Path(str(entry.get("path", "")))
            kind = entry.get("type") or ("single" if path.is_file() else "dir")
            name = entry.get("name") or src_mgr.gp.infer_name(path)
            try:
                count = str(len(src_mgr.chapters_of(entry)))
            except (OSError, FileNotFoundError):
                count = "?"
            self.src_tree.insert(
                "", "end", iid=str(i),
                values=(name, "整本拆章" if kind == "single" else "分章目录", count, str(path)),
            )

    def selected_source(self):
        sel = self.src_tree.selection()
        if not sel:
            messagebox.showinfo("提示", "请先选中一项扫描源")
            return None
        idx = int(sel[0]) - 1
        entries = src_mgr.load_cfg().get("extra_sources", [])
        return entries[idx] if 0 <= idx < len(entries) else None

    def add_source_files(self):
        paths = filedialog.askopenfilenames(
            title="选择要扫描拆章的正文文件",
            filetypes=[("正文文件", "*.txt *.md"), ("所有文件", "*.*")],
        )
        self.apply_source_add(paths)

    def add_source_dir(self):
        path = filedialog.askdirectory(title="选择要扫描的目录")
        if path:
            self.apply_source_add([path])

    def apply_source_add(self, paths):
        if not paths:
            return
        cmd = [python_exe(), str(TOOLS / "sources.py"), "add", *paths]
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        for line in (r.stdout + r.stderr).splitlines():
            self.log_line(line, "ok" if "已添加" in line else ("warn" if "[警告]" in line else ""))
        self.refresh_sources()
        self.refresh_status()

    def remove_selected(self):
        entry = self.selected_source()
        if not entry:
            return
        target = str(entry.get("name") or entry.get("path"))
        cmd = [python_exe(), str(TOOLS / "sources.py"), "remove", target]
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        for line in (r.stdout + r.stderr).splitlines():
            self.log_line(line)
        self.refresh_sources()
        self.refresh_status()

    def preview_selected(self):
        entry = self.selected_source()
        if not entry:
            return
        self.start("预览拆章", [python_exe(), str(TOOLS / "sources.py"), "preview", str(entry["path"])])

    def one_click_import(self):
        """Copy source files to the project, auto-split chapters, then build the site."""
        paths = filedialog.askopenfilenames(
            title="选择要导入的正文文件（可多选，自动复制、分章并生成）",
            filetypes=[("正文文件", "*.txt *.md"), ("所有文件", "*.*")],
        )
        if not paths:
            return
        self.start("一键导入并生成", run_python("tools/import.py", *paths))
        self.log_line("步骤：复制源文件到本地 → 自动分章 → 生成站点", "ok")

    def log_line(self, line: str, tag: str = ""):
        line = ANSI_RE.sub("", line).rstrip()
        self.log.configure(state="normal")
        self.log.insert("end", line + "\n", tag or ())
        self.log.see("end")
        self.log.configure(state="disabled")

    def set_busy(self, busy: bool):
        self.busy = busy
        for btn in self.buttons:
            btn.configure(state="disabled" if busy else "normal")
        self.stop_btn.configure(state="normal" if self.proc and self.proc.poll() is None else "disabled")
        self.dot.configure(fg=AMBER if (busy or (self.proc and self.proc.poll() is None)) else GREEN)

    def start(self, name: str, cmd: list[str], *, daemon: bool = False):
        if self.busy:
            return
        self.stopping = False
        self.daemon = daemon
        self.task_name = name
        self.tail.clear()
        if daemon:
            self.dot.configure(fg=AMBER)
        else:
            self.set_busy(True)
        self.task_var.set(f"运行中：{name}")
        self.log_line(f"[{datetime.now():%H:%M:%S}] ━━ 开始：{name} ━━", "cmd")
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        self.proc = subprocess.Popen(
            cmd, cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace", bufsize=1,
            shell=(sys.platform == "win32"),
        )
        self.stop_btn.configure(state="normal")
        threading.Thread(target=self.read_output, args=(self.proc,), daemon=True).start()

    def stop_process(self):
        if not self.proc or self.proc.poll() is not None:
            return
        self.stopping = True
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(self.proc.pid)],
                       capture_output=True, shell=sys.platform == "win32")
        self.log_line("已手动停止任务", "warn")

    def read_output(self, proc):
        try:
            for line in proc.stdout:
                text = ANSI_RE.sub("", line.rstrip("\r\n")).rstrip()
                self.tail.append(text)
                self.q.put(text)
        finally:
            try:
                proc.stdout.close()
            except Exception:
                pass
            # stdout EOF can arrive before the process exits; wait() gives a real returncode.
            code = proc.wait()
            self.q.put(("__done__", code))

    def poll_queue(self):
        try:
            while True:
                item = self.q.get_nowait()
                if isinstance(item, tuple) and item[0] == "__done__":
                    code = item[1]
                    self.proc = None
                    self.daemon = False
                    self.set_busy(False)
                    self.stop_btn.configure(state="disabled")
                    self.refresh_status()
                    self.refresh_sources()
                    if self.stopping:
                        self.stopping = False
                        self.task_var.set("空闲")
                        self.log_line(
                            f"[{datetime.now():%H:%M:%S}] ━━ 已停止：{self.task_name or '任务'} ━━",
                            "warn",
                        )
                        continue
                    if code is None:
                        code = 0
                    self.dot.configure(fg=RED if code != 0 else GREEN)
                    self.task_var.set("完成" if code == 0 else f"失败（退出码 {code}）")
                    result = "成功" if code == 0 else f"失败（退出码 {code}）"
                    self.log_line(
                        f"[{datetime.now():%H:%M:%S}] ━━ 结束：{self.task_name or '任务'} · {result} ━━",
                        "ok" if code == 0 else "err",
                    )
                    if code != 0:
                        detail = "\n".join(list(self.tail)[-5:]).strip()
                        msg = f"{self.task_name or '任务'} 失败（退出码 {code}）"
                        if detail:
                            msg += "\n\n" + detail
                        msg += "\n\n完整输出请查看运行日志"
                        messagebox.showerror("任务失败", msg)
                else:
                    tag = "err" if any(k in item for k in ("[错误]", "Error", "failed", "Failed")) else (
                        "warn" if "[警告]" in item else ("ok" if "发布完成" in item or "体检通过" in item else "")
                    )
                    self.log_line(item, tag)
        except queue.Empty:
            pass
        self.root.after(60, self.poll_queue)

    def confirm_force(self):
        if messagebox.askyesno("全量重建", "将重写所有生成的文章与封面，并执行 hexo clean。继续？"):
            self.start("全量重建", run_python("build.py", "--force"))

    def confirm_publish(self):
        if messagebox.askyesno("一键发布", "将执行体检、增量构建，并提交推送到 Gitee 与 GitHub。继续？"):
            self.start("一键发布", run_python("tools/deploy.py"))

    def start_dev(self):
        self.start("快速预览", run_python("tools/dev.py"), daemon=True)
        self.log_line("快速预览：改动样式/模板后自动增量构建；点右上角「停止」退出", "ok")

    def start_preview(self):
        self.start("本地预览", run_python("build.py", "--no-regen", "--serve"), daemon=True)
        self.log_line("预览地址：http://localhost:4000/ （点右上角「停止」退出）", "ok")

    def open_path(self, path: Path):
        if path.is_dir():
            os.startfile(str(path))
        else:
            messagebox.showwarning("目录不存在", str(path))

    def on_close(self):
        if self.proc and self.proc.poll() is None:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(self.proc.pid)],
                           capture_output=True, shell=sys.platform == "win32")
        self.root.destroy()


if __name__ == "__main__":
    App().root.mainloop()
