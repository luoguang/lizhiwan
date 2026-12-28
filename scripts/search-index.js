/* Build-time search indexes:
   - search-index.json             : lightweight (title / category / excerpt / tags / words)
   - search-index.full.json        : tiny manifest of per-category text shards
   - search-index.full/<hash>-<n>.json : capped (~180KB) full body text shards, loaded on demand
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

// Stable, ASCII-only shard prefix so adding/removing categories never disturbs others.
function partPrefix(category) {
  var h = 2166136261;
  for (var i = 0; i < category.length; i++) {
    h ^= category.charCodeAt(i);
    h = Math.imul(h, 16777619) >>> 0;
  }
  return 'search-index.full/' + ('00000000' + h.toString(16)).slice(-8);
}

var MAX_SHARD_CHARS = 60000; // ~180KB UTF-8 for Chinese prose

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
  var groups = {};
  locals.posts.sort('-date').toArray().forEach(function (post) {
    var item = baseItem(post);
    var cat = item.category || '_uncategorized';
    if (!groups[cat]) groups[cat] = [];
    groups[cat].push({ path: item.path, text: plainText(post.raw || post.content || '') });
  });

  var parts = {};
  var files = {};
  var out = [];
  Object.keys(groups).sort().forEach(function (cat) {
    var prefix = partPrefix(cat);
    var chunks = [];
    var buf = [];
    var chars = 0;
    groups[cat].forEach(function (row) {
      if (buf.length && chars + row.text.length > MAX_SHARD_CHARS) {
        chunks.push(buf);
        buf = [];
        chars = 0;
      }
      buf.push(row);
      chars += row.text.length;
    });
    if (buf.length) chunks.push(buf);

    parts[cat] = [];
    chunks.forEach(function (chunk, idx) {
      var file = prefix + '-' + idx + '.json';
      parts[cat].push(file);
      files[file] = chunk.length;
      out.push({ path: file, data: JSON.stringify(chunk) });
    });
  });
  out.unshift({
    path: 'search-index.full.json',
    data: JSON.stringify({ version: 3, maxChars: MAX_SHARD_CHARS, parts: parts, files: files })
  });
  return out;
});
