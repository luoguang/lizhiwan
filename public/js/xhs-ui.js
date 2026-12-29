/* ============================================================
   小红书风格交互：顶部搜索栏 + 手机底部 tab 栏
   ============================================================ */
(function () {
  'use strict';

  var ROOT = (document.querySelector('meta[name="site-root"]') || {}).content || '/lizhiwan/';
  var indexData = null;
  var indexPromise = null;
  var manifestPromise = null;
  var partPromises = {};
  var fullText = {};
  var metaByPath = {};
  var searchSeq = 0;

  function loadIndex() {
    if (indexPromise) return indexPromise;
    indexPromise = fetch(ROOT + 'search-index.json')
      .then(function (response) { return response.ok ? response.json() : []; })
      .then(function (data) {
        indexData = Array.isArray(data) ? data : [];
        metaByPath = {};
        indexData.forEach(function (item) { metaByPath[item.path] = item; });
        return indexData;
      })
      .catch(function () {
        indexData = [];
        return indexData;
      });
    return indexPromise;
  }

  function loadManifest() {
    if (manifestPromise) return manifestPromise;
    manifestPromise = fetch(ROOT + 'search-index.full.json')
      .then(function (response) { return response.ok ? response.json() : { parts: {} }; })
      .then(function (data) { return data && data.parts ? data : { parts: {} }; })
      .catch(function () { return { parts: {} }; });
    return manifestPromise;
  }

  function loadPart(file) {
    if (!partPromises[file]) {
      partPromises[file] = fetch(ROOT + file)
        .then(function (response) { return response.ok ? response.json() : []; })
        .then(function (list) {
          var items = Array.isArray(list) ? list : [];
          items.forEach(function (item) { fullText[item.path] = item.text; });
          return items;
        })
        .catch(function () { return []; });
    }
    return partPromises[file];
  }

  function hrefFor(item) {
    var path = String(item.path || '').replace(/^\/+/, '');
    if (path && !/\/$/.test(path)) path += '/';
    return ROOT + path;
  }

  function initSearch() {
    var nav = document.getElementById('nav');
    if (!nav || nav.querySelector('.xhs-search')) return;

    var anchor = document.getElementById('blog-info');
    if (!anchor) return;

    var wrap = document.createElement('div');
    wrap.className = 'xhs-search';

    var box = document.createElement('div');
    box.className = 'xhs-search-box';

    var icon = document.createElement('i');
    icon.className = 'fas fa-search';

    var input = document.createElement('input');
    input.type = 'search';
    input.placeholder = '搜索书名 / 章节 / 正文';
    input.setAttribute('aria-label', '搜索书名、章节或正文');
    input.autocomplete = 'off';

    box.appendChild(icon);
    box.appendChild(input);

    var results = document.createElement('div');
    results.className = 'xhs-search-results';
    results.setAttribute('data-hide', 'true');

    wrap.appendChild(box);
    wrap.appendChild(results);
    anchor.parentNode.insertBefore(wrap, anchor.nextSibling);

    function hide() {
      results.setAttribute('data-hide', 'true');
    }

    function show() {
      results.removeAttribute('data-hide');
    }

    function makeLink(item, titleText, countText, withCategory, snippet) {
      var link = document.createElement('a');
      link.className = 'xhs-search-item';
      link.href = hrefFor(item);

      if (withCategory !== false && item.category) {
        var cat = document.createElement('span');
        cat.className = 'xhs-search-cat';
        cat.textContent = item.category;
        link.appendChild(cat);
      }

      var title = document.createElement('span');
      title.className = 'xhs-search-title';
      title.textContent = titleText;
      link.appendChild(title);

      if (countText) {
        var count = document.createElement('span');
        count.className = 'xhs-search-count';
        count.textContent = ' ' + countText;
        link.appendChild(count);
      }

      if (snippet) link.appendChild(snippet);
      return link;
    }

    function snippetFor(text, q) {
      var s = String(text || '');
      var idx = s.toLowerCase().indexOf(q.toLowerCase());
      if (idx < 0) return null;
      var start = Math.max(0, idx - 22);
      var end = Math.min(s.length, idx + q.length + 46);
      var frag = document.createDocumentFragment();
      if (start > 0) frag.appendChild(document.createTextNode('…'));
      frag.appendChild(document.createTextNode(s.slice(start, idx)));
      var mark = document.createElement('mark');
      mark.className = 'xhs-search-hit';
      mark.textContent = s.slice(idx, idx + q.length);
      frag.appendChild(mark);
      frag.appendChild(document.createTextNode(s.slice(idx + q.length, end)));
      if (end < s.length) frag.appendChild(document.createTextNode('…'));
      var div = document.createElement('div');
      div.className = 'xhs-search-snippet';
      div.appendChild(frag);
      return div;
    }

    function renderOverview() {
      results.innerHTML = '';
      var books = [];
      var byName = {};
      (indexData || []).forEach(function (item) {
        if (!item.category) return;
        if (!byName[item.category]) {
          byName[item.category] = { category: item.category, path: item.path, count: 0 };
          books.push(byName[item.category]);
        }
        byName[item.category].count += 1;
      });

      if (!books.length) {
        results.innerHTML = '<div class="xhs-search-empty">搜索索引加载中…</div>';
        return;
      }

      books.forEach(function (book) {
        results.appendChild(makeLink(book, book.category, '共 ' + book.count + ' 章', false));
      });
    }

    function scoreItem(item, q) {
      if (String(item.title || '').toLowerCase().indexOf(q) > -1) return 0;
      if (String(item.category || '').toLowerCase().indexOf(q) > -1 ||
          (item.tags || []).some(function (t) { return String(t).toLowerCase().indexOf(q) > -1; })) return 1;
      if (String(item.excerpt || '').toLowerCase().indexOf(q) > -1) return 2;
      return 99;
    }

    function renderMatches(query) {
      var q = query.trim().toLowerCase();
      var seq = ++searchSeq;
      var byPath = {};
      var rankOf = {};

      (indexData || []).forEach(function (item) {
        var rank = scoreItem(item, q);
        if (rank < 99) {
          byPath[item.path] = item;
          rankOf[item.path] = rank;
        }
      });

      function paint() {
        if (seq !== searchSeq) return;
        var paths = Object.keys(byPath).sort(function (a, b) {
          return (rankOf[a] || 0) - (rankOf[b] || 0);
        });
        results.innerHTML = '';
        if (!paths.length) {
          var empty = document.createElement('div');
          empty.className = 'xhs-search-empty';
          empty.textContent = '没有找到相关章节';
          results.appendChild(empty);
          return;
        }
        paths.slice(0, 12).forEach(function (path) {
          var item = byPath[path];
          var rank = rankOf[path] || 0;
          var snippet = rank >= 2 ? snippetFor(fullText[path] || item.excerpt || '', query) : null;
          results.appendChild(makeLink(item, item.title, '', true, snippet));
        });
      }

      paint();
      // Full text is split into per-category shards (~200-500KB each).
      // Load shards of already-matched categories first, then the rest in background.
      if (q.length >= 2) {
        loadManifest().then(function (manifest) {
          if (seq !== searchSeq) return;
          var parts = (manifest && manifest.parts) || {};
          var hitCats = {};
          Object.keys(byPath).forEach(function (p) {
            var c = metaByPath[p] && metaByPath[p].category;
            if (c) hitCats[c] = true;
          });
          var priority = [], rest = [];
          Object.keys(parts).forEach(function (cat) {
            (parts[cat] || []).forEach(function (file) {
              (hitCats[cat] ? priority : rest).push(file);
            });
          });

          function apply(list) {
            var added = false;
            (list || []).forEach(function (f) {
              if (String(f.text || '').toLowerCase().indexOf(q) < 0) return;
              if (rankOf[f.path] === undefined && metaByPath[f.path]) {
                byPath[f.path] = metaByPath[f.path];
                rankOf[f.path] = 3;
                added = true;
              } else if (rankOf[f.path] === 2) {
                added = true;
              }
            });
            return added;
          }

          return Promise.all(priority.map(loadPart)).then(function (lists) {
            if (seq !== searchSeq) return;
            lists.forEach(apply);
            paint();
            return Promise.all(rest.map(loadPart));
          }).then(function (lists) {
            if (seq !== searchSeq) return;
            lists.forEach(apply);
            paint();
          });
        });
      }
    }

    function update() {
      show();
      loadIndex().then(function () {
        var q = input.value.trim();
        if (!q) {
          renderOverview();
        } else {
          renderMatches(q);
        }
      });
    }

    input.addEventListener('focus', update);
    input.addEventListener('input', update);

    input.addEventListener('keydown', function (event) {
      if (event.key === 'Escape') {
        input.blur();
        hide();
      } else if (event.key === 'Enter') {
        var first = results.querySelector('.xhs-search-item');
        if (first) window.location.href = first.href;
      }
    });

    document.addEventListener('click', function (event) {
      if (!wrap.contains(event.target)) hide();
    });

    // 供底部 tab 的“搜索”按钮调用
    window.xhsFocusSearch = function () {
      window.scrollTo({ top: 0, behavior: 'smooth' });
      input.focus();
      update();
    };

    loadIndex();
  }

  function initTabbar() {
    // 文章阅读页保持干净，不显示底部 tab
    if (document.getElementById('post')) return;
    if (document.querySelector('.xhs-tabbar')) return;

    var path = window.location.pathname.replace(/index\.html$/, '');

    var tabs = [
      {
        label: '首页',
        icon: 'fas fa-home',
        href: ROOT,
        active: path === ROOT
      },
      {
        label: '分类',
        icon: 'fas fa-layer-group',
        href: ROOT + 'categories/',
        active: path.indexOf(ROOT + 'categories/') === 0
      },
      {
        label: '归档',
        icon: 'far fa-clock',
        href: ROOT + 'archives/',
        active: path.indexOf(ROOT + 'archives/') === 0
      }
    ];

    var bar = document.createElement('nav');
    bar.className = 'xhs-tabbar';
    bar.setAttribute('aria-label', '底部导航');

    tabs.forEach(function (tab) {
      var link = document.createElement('a');
      link.className = 'xhs-tabbar-item' + (tab.active ? ' active' : '');
      link.href = tab.href;

      var icon = document.createElement('i');
      icon.className = tab.icon;
      link.appendChild(icon);

      var label = document.createElement('span');
      label.textContent = tab.label;
      link.appendChild(label);

      bar.appendChild(link);
    });

    var searchBtn = document.createElement('button');
    searchBtn.type = 'button';
    searchBtn.className = 'xhs-tabbar-item';
    searchBtn.innerHTML = '<i class="fas fa-search"></i><span>搜索</span>';
    searchBtn.addEventListener('click', function () {
      if (typeof window.xhsFocusSearch === 'function') {
        window.xhsFocusSearch();
      }
    });
    bar.appendChild(searchBtn);

    document.body.appendChild(bar);
    document.body.classList.add('xhs-has-tabbar');
  }

  function init() {
    initSearch();
    initTabbar();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
