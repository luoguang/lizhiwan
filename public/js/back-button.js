/* ============================================================
   返回上一页 · 左下角悬浮按钮
   ============================================================ */
(function () {
  'use strict';

  var HOME = (document.querySelector('meta[name="site-root"]') || {}).content || '/lizhiwan/';

  function isHomePage() {
    var path = window.location.pathname.replace(/\/index\.html$/, '/');
    return path === HOME;
  }

  function goBack() {
    if (window.history.length > 1) {
      window.history.back();
    } else {
      window.location.href = HOME;
    }
  }

  function renderButton() {
    if (isHomePage()) return;
    if (document.getElementById('back-button')) return;

    var button = document.createElement('button');
    button.id = 'back-button';
    button.type = 'button';
    button.title = '返回上一页';
    button.setAttribute('aria-label', '返回上一页');
    button.innerHTML = '<i class="fas fa-arrow-left"></i>';
    button.addEventListener('click', goBack);

    document.body.appendChild(button);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', renderButton);
  } else {
    renderButton();
  }
})();
