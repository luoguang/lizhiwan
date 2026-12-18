/* ============================================================
   继续阅读 · 记录每部小说的阅读进度，首页提供快捷入口
   ============================================================ */
(function () {
  'use strict';

  var KEY = 'lizhiwan_reading_progress';
  var NOVELS = ['温柔予你', '回声囚笼', '金鱼还在', '漫长的失踪', '碎瓷无声'];

  function load() {
    try {
      return JSON.parse(localStorage.getItem(KEY) || '{}') || {};
    } catch (e) {
      return {};
    }
  }

  function save(data) {
    try {
      localStorage.setItem(KEY, JSON.stringify(data));
    } catch (e) { /* storage unavailable */ }
  }

  // 从文章页提取 分类/章节号/标题/URL，写入 localStorage
  function recordProgress() {
    var titleEl = document.querySelector('h1.post-title');
    var catEl = document.querySelector('a.post-meta-categories');
    if (!titleEl || !catEl) return;

    var novel = catEl.textContent.trim();
    if (NOVELS.indexOf(novel) === -1) return;

    var title = titleEl.textContent.trim();
    var m = title.match(/第\s*(\d+)\s*章/);
    var chapter = m ? parseInt(m[1], 10) : 0;
    // 落瓷首页标题带 0 前缀（第01章），其余为中文数字（第一章）
    if (!chapter) {
      var urlm = decodeURIComponent(location.pathname).match(/第(\d+)章/);
      chapter = urlm ? parseInt(urlm[1], 10) : 0;
    }

    var data = load();
    var prev = data[novel];
    if (prev && prev.chapter > chapter) return; // 不回退进度

    data[novel] = {
      chapter: chapter,
      title: title,
      url: location.href,
      time: Date.now()
    };
    save(data);
  }

  // 首页浮动按钮：显示全部小说的阅读进度，点击跳转
  function renderButton() {
    var data = load();
    var entries = NOVELS.filter(function (n) { return data[n]; })
      .map(function (n) { return data[n]; })
      .sort(function (a, b) { return b.time - a.time; });
    if (!entries.length) return;

    var latest = entries[0];

    var box = document.createElement('div');
    box.id = 'continue-reading';
    box.innerHTML =
      '<a class="cr-fab" href="' + latest.url + '" title="继续阅读">' +
        '<i class="fas fa-book-open"></i>' +
        '<span class="cr-label">继续阅读</span>' +
      '</a>' +
      '<div class="cr-panel">' +
        '<div class="cr-head">阅读进度</div>' +
        entries.map(function (e, i) {
          var cat = NOVELS.filter(function (n) { return data[n] === e; })[0] || '';
          return '<a class="cr-item' + (i === 0 ? ' cr-latest' : '') + '" href="' + e.url + '">' +
            '<span class="cr-novel">' + cat + '</span>' +
            '<span class="cr-chapter">第' + e.chapter + '章 · ' + e.title.replace(/^第[^章]*章\s*/, '') + '</span>' +
          '</a>';
        }).join('') +
      '</div>';

    document.body.appendChild(box);

    var fab = box.querySelector('.cr-fab');
    var panel = box.querySelector('.cr-panel');
    fab.addEventListener('mouseenter', function () { panel.classList.add('show'); });
    fab.addEventListener('mouseleave', function () { panel.classList.remove('show'); });
    // 手机端点击按钮展开面板，长按/再次点击直接跳转由 a 标签默认行为处理
    fab.addEventListener('click', function (ev) {
      if (window.matchMedia('(max-width: 768px)').matches) {
        ev.preventDefault();
        panel.classList.toggle('show');
      }
    });
  }

  function init() {
    recordProgress();
    // 只在首页/归档等非文章页显示浮动入口；文章页自身已有导航
    if (!document.querySelector('h1.post-title')) renderButton();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
