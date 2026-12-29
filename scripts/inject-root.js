/* Resolve __ROOT__ in theme inject entries against the active config.root.
   Same repo can build for GitHub Pages (/lizhiwan/) and EdgeOne Makers (/). */
hexo.extend.filter.register('before_generate', function () {
  var root = hexo.config.root || '/';
  var prefix = root.endsWith('/') ? root : root + '/';
  var inject = hexo.theme.config && hexo.theme.config.inject;
  if (!inject) return;
  ['head', 'bottom'].forEach(function (key) {
    if (!Array.isArray(inject[key])) return;
    inject[key] = inject[key].map(function (line) {
      return String(line).replace(/__ROOT__/g, prefix);
    });
  });
});
