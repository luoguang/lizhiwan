# 小说成稿站 · 静态站点部署文档

本文档说明本项目如何把写作工程同步过来的成稿构建并部署到 GitHub Pages。写作工程与站点工程同级、相对位置固定，站点工程只做同步、构建与发布。

## 站点信息

| 项目 | 值 |
|---|---|
| 源码仓库 | https://gitee.com/luoguang/lizhiwan_post.git |
| GitHub 仓库 | https://github.com/luoguang/lizhiwan.git |
| 小说源仓库 | https://gitee.com/luoguang/luzhiwan.git（通过 `source_config.json` 配置） |
| 源码分支 | `main` |
| Gitee 部署分支 / 目录 | `main` / `/public` |
| GitHub 部署方式 | GitHub Actions（`.github/workflows/deploy.yml`） |
| 线上访问地址 | https://luoguang.github.io/lizhiwan/ |
| EdgeOne 项目 / 域名 | `luzhiwan` / `lizhiwan-wuv1srpi.edgeone.run`（国内镜像） |
| EdgeOne 部署方式 | Git 自动部署（Gitee `main`，配置 `_config.edgeone.yml`） |
| Gitee Pages | 服务已下线，Gitee 仓库仅作代码备份 |

## 工程路径约定

`lzw_cmd` 为父工程，管理同级两个子工程；相对位置固定，整体移动后无需改配置。完整说明见父工程 `README.md`：

```
D:\code\luzhiwan\                 # lzw_cmd 父工程
├── 一键生成.bat                  # 双击：干净环境一键式运行（小白模式）
├── 一键拉取.bat                  # pull / clone 两个子工程 + 生成站点
├── 一键推送.bat                  # commit + push 三个工程
├── README.md                     # 父工程详细文档
├── tools\pull.py / gen.py / push.py
├── lzw\                          # 子工程：写作工程（原稿）
│   └── <作品>\                   # 正文、封面、分章（中间产物，已 gitignore）
└── lzw_page\                     # 子工程：站点发布工程（本目录）
    ├── build.bat / build.py      # 分章 → 同步 → 生成
    ├── tools\启动工具.bat        # 桌面面板入口
    └── tools\deploy.py           # 主发布入口（体检 → 构建 → commit → 双端 push）
```

主发布链路路径：`..\lzw`（原稿，由 `source_config.json:local_dir` 指定）→ `build.py`（调用写作工程分章脚本、生成 `source/_posts` 与 `public/`）→ `tools\deploy.py`（提交并推送 `origin` / `github`）。所有脚本以自身位置定位项目根，不依赖当前工作目录。

## 目录结构

```
lzw_page/
├── source/
│   ├── _posts/            # 71 篇章节（5 部作品，按作品目录分放）
│   ├── downloads/         # 每部作品合并后的 TXT 下载（generate_txt.py 生成）
│   ├── images/covers/     # 5 张封面（脚本自动复制）
│   ├── css/               # xhs-style.css / mobile.css / continue-reading.css
│   ├── js/                # xhs-ui.js / book-tabs.js / continue-reading.js / back-button.js
│   └── categories|tags/   # 分类、标签页
├── layout/index.pug       # 首页覆写：小红书风格作品卡片
├── scripts/search-index.js # Generator：生成轻量索引与分片全文索引
├── scripts/inject-root.js # 按 config.root 替换主题注入中的 __ROOT__
├── themes/butterfly/      # Butterfly 5.7.2 主题源码
├── public/                # hexo generate 生成的静态站点（GitHub Pages 部署内容）
├── public_edgeone/        # EdgeOne 构建产物（gitignore，不提交）
├── _config.yml            # 站点配置（URL、root、主题）
├── _config.edgeone.yml    # EdgeOne 覆盖配置（root: /、public_dir）
├── _config.butterfly.yml  # 主题配置（导航、分类封面、样式注入）
├── generate_posts.py      # 从源小说增量同步文章（哈希缓存 .sync_cache.json）
├── generate_txt.py        # 合并章节为单本 TXT（内容不变则跳过写入）
├── build.py / build.bat   # 一键同步 + 构建脚本
└── tools/
    ├── check.py           # 发布前/后体检 + 站点一致性自检
    ├── deploy.py          # 一键发布（体检 → 构建 → 提交 → 双端推送）
    ├── diff.py            # 章节级变更摘要（对比 HEAD，生成 commit message）
    ├── dev.py             # 快速预览（跳过同步，监听样式/模板自动构建）
    ├── import.py          # 一键导入：复制源文件 → 自动分章 → 生成
    ├── sources.py         # 扫描源管理（添加/移除/预览自动拆章）
    ├── gui.pyw            # tkinter 高清桌面面板（含扫描源管理）
    └── 启动工具.bat       # 双击启动桌面程序
```

## 部署到 GitHub Pages

GitHub 侧已配置好仓库 https://github.com/luoguang/lizhiwan.git ，Pages 源为 **GitHub Actions**（见 `.github/workflows/deploy.yml`）。推送 `main` 后工作流自动执行：

1. 拉取 `main` 分支代码
2. 安装 Node 20.19+ 与 npm 依赖
3. `hexo clean && hexo generate` 构建
4. 上传 `public/` 为 Pages 制品并部署

> 注意：CI **不运行** `generate_posts.py`，直接以仓库中已提交的 `source/_posts` 为构建源。源内容有更新时，先在本地运行 `python build.py` 完成同步并提交，两端站点才会一致。

查看进度：仓库 → **Actions** → **Deploy to GitHub Pages**。首次运行约需 2-4 分钟。

手动触发：Actions 页面选该工作流 → **Run workflow**。

访问地址：https://luoguang.github.io/lizhiwan/

> GitHub Pages 分支部署的部署目录只能是 `/` 或 `/docs`，因此这里用 Actions 制品部署（`public/` 直接作为站点根目录），无需额外配置。

## 部署到 EdgeOne Makers（国内镜像）

腾讯云 EdgeOne Makers（控制台 https://console.cloud.tencent.com/edgeone/makers ）负责国内快速访问，源码仍以 Gitee `lizhiwan_post` 的 `main` 分支为准，**push 到 `origin main` 即自动重新构建上线**，与 `一键生成.bat` / `一键发布` 完全兼容，无需额外操作。

控制台项目 `luzhiwan` 的构建配置：

| 项 | 值 |
|---|---|
| 代码源 | `https://gitee.com/luoguang/lizhiwan_post.git`，分支 `main` |
| 构建命令 | `npm ci && npx hexo clean --config _config.yml,_config.edgeone.yml && npx hexo generate --config _config.yml,_config.edgeone.yml` |
| 输出目录 | `public_edgeone` |

原理：GitHub Pages 部署在 `/lizhiwan/` 子路径，EdgeOne 部署在站点根 `/`。`_config.edgeone.yml` 覆盖 `root: /`、`url` 与 `public_dir`；`head.pug` 输出 `meta[name="site-root"]`，`source/js/*.js` 从该 meta 读取站点根路径；`scripts/inject-root.js` 在 `before_generate` 阶段把 `_config.butterfly.yml` 注入路径中的 `__ROOT__` 替换为当前 `config.root`。因此同一套源码可产出两套路径正确、互不干扰的静态站点。

> 默认 `*.edgeone.run` 项目域名的预览链接有效期 3 小时，直接访问裸域名返回 401（`eo_time missing`），需在控制台点「预览」刷新；要长期稳定访问请绑定自定义域名（大陆节点需 ICP 备案；选「全球（不含中国大陆）」免备案但大陆访问可能 401）。绑定后把 `_config.edgeone.yml` 的 `url` 改为新域名并提交即可。

本地手动验证两套产物：

```bash
npx hexo clean && npx hexo generate
npx hexo clean --config _config.yml,_config.edgeone.yml && npx hexo generate --config _config.yml,_config.edgeone.yml
```

## 更新站点（日常流程）

**总控入口（先同步远端）**：双击 `..\一键拉取.bat`（`..\tools\pull.py`），对同级两个子工程逐个处理——有 `.git` 就 `git pull --ff-only`（`..\lzw` 的 `master`、`..\lzw_page` 的 `main`），目录不存在就 `git clone`；若目录已存在但不是 Git 仓库则中止，不覆盖本地文件。两个工程都同步成功后调用 `build.py` 生成；加 `--no-build` 只 pull/clone 不生成。

**一键生成（小白模式）**：双击 `..\一键生成.bat`（`..\tools\gen.py`），干净环境也能一键式运行，完整流程 7 步：
1. **环境自检**：检查 `git` / `node` / `npm`，缺失时打印安装链接并中止
2. **子工程前置同步**：缺工程（任一 `.git` 不存在）先走 `pull.py`（pull / clone）；两个工程齐全先走 `push.py --no-build`（push 已有改动，不重复构建）
3. **依赖准备**：缺 Pillow 自动 `pip install pillow`；缺 `node_modules` 自动 `npm ci` / `npm install`
4. **封面生成**：`..\lzw\tools\封面排版.py` 用 `generated-images/` 底图重绘 6 张封面
5. **分章**：`..\lzw\tools\正文转分章.py` 用最新版正文 → 去 Markdown → 原子重建 `<作品>/分章/`
6. **生成 page**：`build.py`（同步文章、合并 TXT、`hexo generate`）
7. **commit + push**：写作工程 `lzw` 与站点工程 `lzw_page` 各自有变更才 commit，再 push 站点工程到 `origin main`（Gitee 备份并触发 EdgeOne 国内镜像自动构建）与 `github main`（触发 Actions 自动上线）

加 `--no-commit` 只生成不 commit 不 push，`--no-push` 生成并 commit 但不 push 站点工程，`--no-install` 跳过依赖自动安装，`--env-only` 只做环境自检与依赖准备。push 失败时自动交替尝试直连（应对代理 502），最多 4 次。

**主发布路径**：在同级写作工程 `..\lzw` 更新原稿 → `build.py` 从 `..\lzw` 分章并同步文章 → `tools\deploy.py` 体检、提交、推送双端。

**图形界面**：双击 `tools\启动工具.bat`（tkinter 本地小程序，使用本机官方 Python 3.13）。日常上线点「一键发布」（体检、增量构建、提交与双端推送）；外部单篇 `.txt` / `.md` 入库点「一键导入并生成」（复制源文件 → 自动分章 → 生成）。

命令行等价流程：

```bash
# 在项目根目录 lzw_page\
python tools/deploy.py
```

`deploy.py` 依次完成：
1. **发布前体检**（`tools/check.py`）：校验 front matter、章号连续性、封面文件、分类封面映射与 TXT 清单；有错误直接中止
2. **增量同步与构建**（`build.py`）：
   - `run_split()`：若 `..\lzw\tools\正文转分章.py` 存在，先从写作工程最新正文重建 `<作品>/分章/`
   - `generate_posts.py`：按 `source_config.json`（`local_dir: ..\lzw`）读取源文本，用 `.sync_cache.json` 记录内容哈希，只写入变更文章与封面，删除源中已移除的章节
   - `generate_txt.py`：内容不变则跳过 TXT 重写
   - `hexo generate`：默认不 `hexo clean`，依赖 `db.json` 增量生成
3. **构建后自检**：核对 `public/index.html`、轻量索引与全文分片清单、`downloads/*.txt`、`.nojekyll` 与实际文章/分类一一对应
4. `git add -A` → 按章节变更摘要自动 commit → `push origin main` → `push github main`

推送 `github main` 后无需手动更新，GitHub Actions 自动构建上线（仓库 → **Actions** 查看进度，约 2–4 分钟）。

常用参数：`python tools/deploy.py --dry-run`（只体检+构建，不提交推送）；`python build.py --serve`（本地 4000 预览）；`python build.py --force`（全量重写文章与封面并 `hexo clean`）。

### 快速预览与变更摘要

- **快速预览**（`python tools/dev.py`，面板「快速预览」）：跳过 `generate_posts.py` / `generate_txt.py`，只监听 `source/css`、`source/js`、`layout`、`scripts` 与 `_config*.yml`，改动后自动跑 `hexo generate`；同时输出局域网地址（`http://<本机IP>:4000/lizhiwan/`）方便手机真机看移动端排版。预览与「本地预览」均为常驻任务，点顶栏「停止」退出。
- **变更摘要**（`python tools/diff.py`，面板「变更摘要」）：对比 `HEAD` 与当前 `source/_posts`，列出新增/修改/删除章节；`--message` 输出单行 commit message（已接入 `deploy.py`），`--json` 供程序消费，`--ref HEAD~1` 可对比更早提交。

### 正文级搜索

`scripts/search-index.js` 产出轻量索引 + 分片全文索引：

| 文件 | 内容 | 体积 | 加载时机 |
|---|---|---|---|
| `search-index.json` | 标题 / 分类 / 标签 / 前 180 字摘录 / 字数 | ~49 KB | 搜索框聚焦即加载 |
| `search-index.full.json` | 分片清单（分类 → 分片文件表） | ~1 KB | 输入 ≥2 字时先加载 |
| `search-index.full/<hash>-<n>.json` | 按分类、每片 ≤6 万字（~180 KB）的正文纯文本 | 12 片 / 共 1.7 MB | 优先加载已命中分类的分片，其余后台补全并缓存 |

搜索结果按「标题命中 → 分类/标签 → 摘要/正文」排序，正文命中展示关键词上下文片段并高亮。分片文件名由分类名哈希生成，新增/改名作品不影响其他分片；构建后自检会核对清单、分片与轻量索引路径完全一致，并提示残留旧分片。

## 关键配置说明

### 小说源文件来源

`generate_posts.py` 从 `source_config.json` 读取来源设置，支持本地目录和 Git 仓库两种方式：

```json
{
  "mode": "local",
  "local_dir": "..\\lzw",
  "git_url": "https://gitee.com/luoguang/luzhiwan.git",
  "git_branch": "master",
  "cache_dir": ".source_cache"
}
```

- **`mode: "local"`**：从 `local_dir` 读取各部小说的分章与封面；相对路径按项目根目录解析。默认 `..\lzw`（同级写作工程原稿目录，两工程相对位置固定、整体移动后无需改配置）；若写作工程存在 `tools/正文转分章.py`，`build.py` 会先调用它，用版本号最新的正文自动重建 `<作品>/分章/`，再同步生成文章；生成的 `分章/` 已在写作工程 `.gitignore` 中忽略
- **`mode: "git"`**：把 `git_url` 克隆/拉取到 `cache_dir`（首次 clone，之后 fetch + reset 到 `git_branch` 最新），再从缓存目录读取

切换方式：修改 `mode` 后运行 `python build.py`。另可用「一键导入并生成」把外部单篇 `.txt` / `.md` 写入 `source/_incoming/` 并注册到 `extra_sources`。同步器在源目录缺失或全部作品 0 章时会中止并保留已有文章与缓存，不会误清空站点。`.source_cache/` 为历史快照副本，已加入 `.gitignore`，不再作为默认源。

### 源格式

`generate_posts.py` 同时支持 `.txt` 与 `.md` 源，自动识别 UTF-8（含 BOM）/ GB18030 编码：

- `type: "dir"`（分章目录）：扫描目录下所有 `.txt` / `.md` 章节文件；同名章节优先 `.md`，否则取修改时间较新的；`.md` 的 YAML front matter 与首个 `# 标题` 会剥离并用作文章标题，正文保留 Markdown 语法，`.txt` 取首行作标题
- `type: "single"`（整本拆章）：文件可直接指向 `.txt` / `.md`，也可指向含 `*_正文*.md` / `*_正文*.txt` 的目录；按 `第X章 标题` 标记拆章，兼容中文/阿拉伯数字、`#`/`##` 标题前缀与 `《标题》` 书名号，卷首元信息自动忽略

### 一键导入并生成（外部单篇补充）

双击 `tools/启动工具.bat` → 「扫描源 · 自动拆分章节」区 → **一键导入并生成**（可多选 `.txt` / `.md` 正文文件），一次完成：

1. **复制源文件到本地目录**：按内容哈希复制到 `source/_incoming/<作品名>/`（含同级「封面」目录），重复导入未变文件自动跳过
2. **自动分章**：把复制后的本地路径注册进 `source_config.json` 的 `extra_sources`，由 `generate_posts.py` 按「第X章 标题」拆章到 `source/_posts/<作品名>/`
3. **生成**：执行 `build.py`，合并下载 TXT 并 `hexo generate` 产出 `public/`

命令行等价：`python tools/import.py "D:\path\正文.md" [更多文件...]`；加 `--no-build` 只复制并注册、不生成。

其余管理按钮：

- **添加文件 / 添加目录**：直接登记外部路径（不复制），写入 `extra_sources`
- **预览拆章**：列出将拆出的章节名与正文字数，不写入站点
- **移除选中**：删除扫描源并清理由它生成的文章与增量缓存；`source/_incoming/` 下已复制的本地副本会保留

命令行等价：`python tools/sources.py list|add|preview|remove`。

新增作品默认不进首页五部卡片（`layout/index.pug` 仍按固定书单展示），分类页、归档与搜索会自动收录；体检会提示新分类缺少封面、`category_per_img` 与 `generate_txt.py:BOOKS` 映射（警告不阻断发布），按需补齐即可。

### 界面精简

站点采用干净阅读向配置：`_config.butterfly.yml` 关闭了文章版权、分享条、相关推荐、侧栏、页脚版权与统计脚本，文章元信息只留「发表于 + 分类」；`source/css/xhs-style.css` 末尾「界面净化」段隐藏模板残留容器与章末大段摘要，右下角只保留极简回顶按钮（手机端隐藏）。首页小红书五卡布局未改动。

### 子路径部署

站点部署在 `https://luoguang.github.io/lizhiwan/`，含子路径 `/lizhiwan/`，因此 `_config.yml` 中：

```yaml
url: https://luoguang.github.io/lizhiwan/
root: /lizhiwan/
```

`root` 让 Hexo 生成的 CSS/JS/图片/文章链接都带 `/lizhiwan/` 前缀。**不要改成 `/`**，否则部署后静态资源全部 404。

对应地，`_config.butterfly.yml` 中注入的自定义样式使用绝对路径，也需带前缀：

```yaml
inject:
  head:
    - <link rel="stylesheet" href="/lizhiwan/css/mobile.css">
```

其他封面路径（正文 front matter 的 `cover:`、主题 `index_img`、`category_per_img`）保持写 `/images/covers/...` 即可——Hexo 的 `url_for` 会自动加上 `/lizhiwan/` 前缀。这也是为什么自定义 CSS 的 `<link>` 需要手写前缀（它不经过 `url_for`）。

### 封面文件

`generate_posts.py` 通过 `find_cover()` 在每部小说的 `封面/` 目录下自动查找图片（png/jpg/jpeg/webp/gif/bmp），取修改时间最新的一张。因此封面文件可以任意改名或替换，无需修改脚本。

输出到博客的文件名由 `generate_posts.py:build_novels()` 固定，当前为 `wenrou.png` / `echo-cage.png` / `goldfish.png` / `manchang.png` / `suici.png`，与 `_config.butterfly.yml` 的 `category_per_img` 对应，文章引用路径保持稳定。

### 继续阅读

`source/js/continue-reading.js` 在读者打开文章时，把该小说的章节号、标题和链接写入浏览器 `localStorage`（键 `lizhiwan_reading_progress`），且只记录更靠后的章节，不回退进度。在非文章页（首页、分类页等）显示「继续阅读」浮动按钮：

- 桌面端：鼠标悬停展开进度面板，列出所有已读小说的当前章节
- 手机端：点击按钮展开/收起面板，点击条目跳转

进度保存在读者本地浏览器，与账号无关；换设备后需重新阅读才会记录。如需修改记录的小说范围，编辑脚本中的 `NOVELS` 数组。

### 本地预览

```bash
python build.py --serve
# 或
hexo server -p 4000
```

访问 http://localhost:4000/ 。注意本地预览时 root 为 `/lizhiwan/`，Hexo server 会自动处理。

## 常见问题

**Q：部署后样式丢失 / CSS 404**
A：检查 `_config.yml` 的 `root` 和 `url`，以及 `_config.butterfly.yml` 的 `inject.head` 路径是否带 `/lizhiwan/` 前缀，重新 `python build.py` 后推送 `github main`。

**Q：GitHub 页面仍是旧内容**
A：确认 `github/main` 已推送，等待 Actions 构建约 2–4 分钟，浏览器 Ctrl+F5 强制刷新。Gitee Pages 已下线，无需（也无法）在 Gitee 点「更新」。

**Q：新增小说怎么办**
A：在 `generate_posts.py` 的 `build_novels()` 中新增一项，指定 `name`、`type`（`dir` 或 `single`）、`chapters` 路径、`cover_dir`、`cover_file` 和 `date`。同步检查这几处：`generate_txt.py:BOOKS`、`layout/index.pug` 的 `order` 与副标题、`_config.butterfly.yml` 的 `category_per_img`、`source/js/continue-reading.js` 的 `NOVELS`。

**Q：`master` 和 `main` 分支有什么区别**
A：内容基本相同。`master` 的 `.gitignore` 忽略 `public/`，只存源码；`main` 不忽略 `public/`，额外提交静态站点产物。线上部署由 GitHub Actions 从 `main` 的 `source/_posts` 自动构建，日常更新只需推送 `main`。
