/* Build-time search indexes:
   - search-index.json      : lightweight (title / category / excerpt / tags / words)
   - search-index.full.json : full body text, loaded on demand for content search
*/
function plainText(raw) {
  return String(raw || '')
    .replace(/^---\r?\n[\s\S]*?\r?\n---\r?\n?/, '')
    .replace(/!\[[^\]]*\]\([^)]*\)/g, '')
    .replace(/\[([^\]]+)\]\([^)]*\)/g, '$1')
    .replace(/<[^>]+>/g, ' ')
    .replace(/^\s{0,3}#{1,6}\s+/gm, '')
    .replace(/^\s{0,3}>\s?/gm, '')
    .replace(/^\s{0,3}[-*+]\s+/gm, '')
    .replace(/(\*\*|__|~~|`)/g, '')
    .replace(/^\s*---+\s*$/gm, '')
    .replace(/\s+/g, '');
}

function baseItem(post) {
  var categories = post.categories ? post.categories.toArray() : [];
  var tags = post.tags ? post.tags.toArray() : [];
  return {
    title: post.title || '',
    category: categories.length ? categories[0].name : '',
    tags: tags.map(function (t) { return t.name; }),
    path: String(post.path || '').replace(/index\.html$/, '')
  };
}

hexo.extend.generator.register('xhs-search-index', function (locals) {
  var items = locals.posts.sort('-date').toArray().map(function (post) {
    var item = baseItem(post);
    var text = plainText(post.raw || post.content || '');
    item.excerpt = text.slice(0, 180);
    item.words = text.length;
    return item;
  });
  return { path: 'search-index.json', data: JSON.stringify(items) };
});

hexo.extend.generator.register('xhs-search-full', function (locals) {
  var items = locals.posts.sort('-date').toArray().map(function (post) {
    return {
      path: String(post.path || '').replace(/index\.html$/, ''),
      text: plainText(post.raw || post.content || '')
    };
  });
  return { path: 'search-index.full.json', data: JSON.stringify(items) };
});
