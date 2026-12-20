/* ============================================================
   小红书风格交互：顶部搜索栏 + 手机底部 tab 栏
   ============================================================ */
(function () {
  'use strict';

  var ROOT = '/lizhiwan/';
  var indexData = null;
  var indexPromise = null;

  function loadIndex() {
    if (indexPromise) return indexPromise;
    indexPromise = fetch(ROOT + 'search-index.json')
      .then(function (response) { return response.ok ? response.json() : []; })
      .then(function (data) {
        indexData = Array.isArray(data) ? data : [];
        return indexData;
      })
      .catch(function () {
        indexData = [];
        return indexData;
      });
    return indexPromise;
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
    input.placeholder = '搜索书名 / 章节';
    input.setAttribute('aria-label', '搜索书名或章节');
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

    function makeLink(item, titleText, countText, withCategory) {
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

      return link;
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

    function renderMatches(query) {
      var q = query.toLowerCase();
      var matches = (indexData || []).filter(function (item) {
        return String(item.title || '').toLowerCase().indexOf(q) > -1 ||
          String(item.category || '').toLowerCase().indexOf(q) > -1;
      });

      results.innerHTML = '';
      if (!matches.length) {
        var empty = document.createElement('div');
        empty.className = 'xhs-search-empty';
        empty.textContent = '没有找到相关章节';
        results.appendChild(empty);
        return;
      }

      matches.slice(0, 12).forEach(function (item) {
        results.appendChild(makeLink(item, item.title, ''));
      });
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
