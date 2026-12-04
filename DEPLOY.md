# 囚笼三部曲 · 静态站点部署文档

本文档说明如何把本项目的静态站点部署到 Gitee Pages。

## 站点信息

| 项目 | 值 |
|---|---|
| 源码仓库 | https://gitee.com/luoguang/lizhiwan_post.git |
| GitHub 仓库 | https://github.com/luoguang/lizhiwan.git |
| 小说源仓库 | https://gitee.com/luoguang/luzhiwan.git（通过 `source_config.json` 配置） |
| 源码分支 | `main` |
| Gitee 部署分支 / 目录 | `main` / `/public` |
| GitHub 部署方式 | GitHub Actions（`.github/workflows/deploy.yml`） |
| 访问地址 | https://luoguang.gitee.io/lizhiwan/ ｜ https://luoguang.github.io/lizhiwan/ |

## 目录结构

```
butterfly/
├── source/
│   ├── _posts/            # 67 篇文章（4 部小说，按章节命名）
│   ├── images/covers/     # 4 张封面（脚本自动生成）
│   ├── css/mobile.css     # 移动端阅读样式
│   ├── css/xhs-style.css  # 小红书风格瀑布流卡片
│   ├── css/continue-reading.css  # 继续阅读入口样式
│   ├── js/continue-reading.js    # 继续阅读进度记录脚本
│   ├── avatar/            # 360° 人像查看器（独立 HTML 页面）
│   └── categories|tags/   # 分类、标签页
├── themes/butterfly/      # Butterfly 5.7.2 主题源码
├── public/                # hexo generate 生成的静态站点（部署内容）
├── _config.yml            # 站点配置（URL、root、主题）
├── _config.butterfly.yml  # 主题配置（导航、封面、样式注入）
├── generate_posts.py      # 从源小说生成文章
└── build.py / build.bat   # 一键构建脚本
```

## 首次部署（Gitee Pages 配置）

1. 推送 `main` 分支到 Gitee（见下方「更新站点」）
2. 打开仓库页面 → **服务** → **Gitee Pages**
3. 配置如下：
   - **部署分支**：`main`
   - **部署目录**：`/public`
   - **HTTPS**：勾选（如可用）
4. 点击 **启动**，等待构建完成
5. 访问 https://luoguang.gitee.io/lizhiwan/ 验证

> 若 Gitee Pages 的「部署目录」不接受 `/public`，需要改用只含静态文件的独立分支方案：
> 把 `public/` 内容提交到 `gh-pages` 分支根目录，并将部署分支改为 `gh-pages`。
> 出现样式丢失（CSS 404）时优先检查此项。

## 部署到 GitHub Pages

GitHub 侧已配置好仓库 https://github.com/luoguang/lizhiwan.git ，Pages 源为 **GitHub Actions**。推送 `main` 后工作流自动执行：

1. 拉取 `main` 分支代码
2. 克隆小说源仓库 `luzhiwan.git` 到 `.source_cache`，并把 `source_config.json` 的 `local_dir` 指向它（绕过本机路径）
3. 运行 `generate_posts.py` 生成 67 篇文章
4. `hexo clean && hexo generate` 构建
5. 上传 `public/` 为 Pages 制品并部署

查看进度：仓库 → **Actions** → **Deploy to GitHub Pages**。首次运行约需 2-4 分钟。

手动触发：Actions 页面选该工作流 → **Run workflow**。

访问地址：https://luoguang.github.io/lizhiwan/

> GitHub Pages 分支部署的部署目录只能是 `/` 或 `/docs`，因此这里用 Actions 制品部署（`public/` 直接作为站点根目录），无需额外配置。

## 更新站点（日常流程）

在**源目录内容变化**或**样式/配置调整**后，执行：

```bash
# 在项目根目录
python build.py
```

该脚本依次完成：
1. `generate_posts.py`：按 `source_config.json` 读取小说源文本（本地目录或 Git 仓库），重新生成 67 篇文章并复制封面
   - 自动发现封面目录下任意文件名的图片
   - 落瓷按整本正文内的「第X章　标题」标记自动拆章
2. `hexo clean`：清理旧的静态文件
3. `hexo generate`：重新生成 `public/`

然后提交推送：

```bash
git add -A
git commit -m "更新站点内容"
git push origin main    # Gitee，需手动到 Pages 页面点「更新」
git push github main    # GitHub，Actions 自动构建并部署
```

最后到 Gitee Pages 页面点击 **更新**（Gitee Pages 不会自动同步仓库变更）。

## 关键配置说明

### 小说源文件来源

`generate_posts.py` 从 `source_config.json` 读取来源设置，支持本地目录和 Git 仓库两种方式：

```json
{
  "mode": "local",
  "local_dir": "D:\\新建文件夹 (2)",
  "git_url": "https://gitee.com/luoguang/luzhiwan.git",
  "git_branch": "master",
  "cache_dir": ".source_cache"
}
```

- **`mode: "local"`**：直接从 `local_dir` 读取四部小说的分章与封面
- **`mode: "git"`**：把 `git_url` 克隆/拉取到 `cache_dir`（首次 clone，之后 fetch + reset 到 `git_branch` 最新），再从缓存目录读取

切换方式：修改 `mode` 后运行 `python build.py`。远程源适合在无本地小说的机器上构建；本地源适合日常写作时快速预览。缓存目录 `.source_cache/` 已加入 `.gitignore`，不会提交到仓库。

### 子路径部署

站点部署在 `https://luoguang.gitee.io/lizhiwan/`，含子路径 `/lizhiwan/`，因此 `_config.yml` 中：

```yaml
url: https://luoguang.gitee.io/lizhiwan/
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

输出到博客的文件名固定为 `echo-cage.png` / `goldfish.png` / `wuqi-cage.png` / `luoci.png`，文章引用路径保持稳定。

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
A：检查 `_config.yml` 的 `root` 和 `url`，以及 `_config.butterfly.yml` 的 `inject.head` 路径是否带 `/lizhiwan/` 前缀。重新 `python build.py` 并确保 Gitee Pages 部署目录为 `/public`。

**Q：Gitee Pages 更新后仍是旧内容**
A：Gitee Pages 有缓存，需要在 Pages 页面手动点「更新」，并等待 1-2 分钟。浏览器可用 Ctrl+F5 强制刷新。

**Q：新增小说怎么办**
A：在 `generate_posts.py` 的 `NOVELS` 列表中新增一项，指定 `name`、`type`（`dir` 或 `single`）、`chapters` 路径、`cover_dir`、`cover_file` 和 `date`。同时在 `_config.butterfly.yml` 的 `category_per_img` 中添加对应分类封面。

**Q：`master` 和 `main` 分支有什么区别**
A：内容基本相同。`master` 的 `.gitignore` 忽略 `public/`，只存源码；`main` 不忽略 `public/`，额外提交静态站点供 Gitee Pages 部署。日常更新只需推送 `main`。
