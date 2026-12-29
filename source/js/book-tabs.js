/* ============================================================
   书籍页：小红书风格合集头部 + 目录 / 下载 TXT tab
   ============================================================ */
(function () {
  'use strict';

  var ROOT = (document.querySelector('meta[name="site-root"]') || {}).content || '/lizhiwan/';

  function countChapters(list) {
    var current = list.querySelectorAll('.article-sort-item:not(.year)').length;
    var currentPath = window.location.pathname;
    var urls = [];
    var seen = {};

    document.querySelectorAll('.pagination a').forEach(function (link) {
      var text = link.textContent.trim();
      if (!/^\d+$/.test(text)) return;
      var path = new URL(link.href, window.location.origin).pathname;
      if (path === currentPath || seen[path]) return;
      seen[path] = true;
      urls.push(path);
    });

    if (!urls.length) return Promise.resolve(current);

    return Promise.all(urls.map(function (path) {
      return fetch(path)
        .then(function (response) { return response.text(); })
        .then(function (html) {
          var doc = new DOMParser().parseFromString(html, 'text/html');
          return doc.querySelectorAll('#category .article-sort-item:not(.year)').length;
        })
        .catch(function () { return 0; });
    })).then(function (counts) {
      return current + counts.reduce(function (sum, value) { return sum + value; }, 0);
    });
  }

  function createHero(book, list) {
    var hero = document.createElement('div');
    hero.className = 'xhs-book-hero';

    var cover = document.createElement('div');
    cover.className = 'xhs-book-cover';
    var img = list.querySelector('.article-sort-item-img img');
    if (img) {
      var copy = document.createElement('img');
      copy.src = img.getAttribute('src') || img.src;
      copy.alt = book;
      cover.appendChild(copy);
    }

    var info = document.createElement('div');
    info.className = 'xhs-book-info';

    var name = document.createElement('h2');
    name.className = 'xhs-book-name';
    name.textContent = book;

    var meta = document.createElement('div');
    meta.className = 'xhs-book-meta';

    var count = document.createElement('span');
    count.className = 'xhs-book-count';
    count.innerHTML = '<i class="fas fa-book-open"></i>';
    var countText = document.createElement('span');
    countText.textContent = '读取章节…';
    count.appendChild(countText);

    var tag = document.createElement('span');
    tag.textContent = 'TXT 可下载';

    meta.appendChild(count);
    meta.appendChild(tag);

    var desc = document.createElement('p');
    desc.className = 'xhs-book-desc';
    desc.textContent = '点击章节开始阅读，支持整本下载。';

    info.appendChild(name);
    info.appendChild(meta);
    info.appendChild(desc);
    hero.appendChild(cover);
    hero.appendChild(info);

    return { el: hero, countText: countText };
  }

  function createDownloadPanel(book, url) {
    var panel = document.createElement('div');
    panel.className = 'book-tab-panel book-download-panel';
    panel.hidden = true;

    var icon = document.createElement('i');
    icon.className = 'fas fa-file-arrow-down';

    var title = document.createElement('div');
    title.className = 'book-download-title';
    title.textContent = '《' + book + '》全集';

    var meta = document.createElement('div');
    meta.className = 'book-download-meta';
    meta.textContent = 'TXT · UTF-8';

    var link = document.createElement('a');
    link.className = 'book-download-btn';
    link.href = url;
    link.setAttribute('download', book + '.txt');
    link.textContent = '下载 TXT';

    panel.appendChild(icon);
    panel.appendChild(title);
    panel.appendChild(meta);
    panel.appendChild(link);

    return { el: panel, meta: meta };
  }

  function init() {
    var category = document.getElementById('category');
    if (!category) return;

    var list = category.querySelector('.article-sort');
    if (!list) return;

    var titleEl = document.querySelector('#site-title');
    var book = titleEl ? titleEl.textContent.trim() : '';
    if (!book) return;

    var url = ROOT + 'downloads/' + encodeURIComponent(book) + '.txt';

    var hero = createHero(book, list);
    category.insertBefore(hero.el, category.firstChild);

    var tabs = document.createElement('div');
    tabs.className = 'book-tabs';
    tabs.setAttribute('role', 'tablist');

    var chapterTab = document.createElement('button');
    chapterTab.className = 'book-tab active';
    chapterTab.type = 'button';
    chapterTab.setAttribute('role', 'tab');
    chapterTab.setAttribute('aria-selected', 'true');
    chapterTab.textContent = '目录';

    var downloadTab = document.createElement('button');
    downloadTab.className = 'book-tab';
    downloadTab.type = 'button';
    downloadTab.setAttribute('role', 'tab');
    downloadTab.setAttribute('aria-selected', 'false');
    downloadTab.textContent = '下载 TXT';

    tabs.appendChild(chapterTab);
    tabs.appendChild(downloadTab);

    var panel = createDownloadPanel(book, url);
    list.parentNode.insertBefore(tabs, list);
    list.parentNode.insertBefore(panel.el, list.nextSibling);

    countChapters(list).then(function (count) {
      hero.countText.textContent = '共 ' + count + ' 章';
      panel.meta.textContent = '共 ' + count + ' 章 · TXT · UTF-8';
    });

    function select(tab) {
      var isDownload = tab === downloadTab;

      chapterTab.classList.toggle('active', !isDownload);
      downloadTab.classList.toggle('active', isDownload);
      chapterTab.setAttribute('aria-selected', String(!isDownload));
      downloadTab.setAttribute('aria-selected', String(isDownload));
      list.hidden = isDownload;
      panel.el.hidden = !isDownload;
    }

    chapterTab.addEventListener('click', function () { select(chapterTab); });
    downloadTab.addEventListener('click', function () { select(downloadTab); });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
