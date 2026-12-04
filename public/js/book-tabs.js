/* ============================================================
   书籍页 tab：目录 / 下载 TXT
   ============================================================ */
(function () {
  'use strict';

  var ROOT = '/lizhiwan/';

  function formatSize(bytes) {
    if (!bytes) return '';
    if (bytes < 1024 * 1024) return Math.round(bytes / 1024) + ' KB';
    return (bytes / 1024 / 1024).toFixed(1) + ' MB';
  }

  function createDownloadPanel(book, count, url) {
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
    meta.textContent = '共 ' + count + ' 章 · TXT · UTF-8';

    var link = document.createElement('a');
    link.className = 'book-download-btn';
    link.href = url;
    link.setAttribute('download', book + '.txt');
    link.textContent = '下载 TXT';

    panel.appendChild(icon);
    panel.appendChild(title);
    panel.appendChild(meta);
    panel.appendChild(link);

    fetch(url, { method: 'HEAD' })
      .then(function (response) {
        var size = formatSize(Number(response.headers.get('content-length')));
        if (size) meta.textContent = '共 ' + count + ' 章 · ' + size + ' · TXT';
      })
      .catch(function () { /* size is optional */ });

    return panel;
  }

  function init() {
    var category = document.getElementById('category');
    if (!category) return;

    var list = category.querySelector('.article-sort');
    if (!list) return;

    var titleEl = document.querySelector('#site-title');
    var book = titleEl ? titleEl.textContent.trim() : '';
    if (!book) return;

    var count = list.querySelectorAll('.article-sort-item:not(.year)').length;
    var url = ROOT + 'downloads/' + encodeURIComponent(book) + '.txt';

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

    var panel = createDownloadPanel(book, count, url);
    list.parentNode.insertBefore(tabs, list);
    list.parentNode.insertBefore(panel, list.nextSibling);

    function select(tab) {
      var isDownload = tab === downloadTab;

      chapterTab.classList.toggle('active', !isDownload);
      downloadTab.classList.toggle('active', isDownload);
      chapterTab.setAttribute('aria-selected', String(!isDownload));
      downloadTab.setAttribute('aria-selected', String(isDownload));
      list.hidden = isDownload;
      panel.hidden = !isDownload;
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
