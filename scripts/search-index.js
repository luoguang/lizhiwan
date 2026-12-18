/* Build-time JSON index for the header search (paths match deployed permalinks). */
hexo.extend.generator.register('xhs-search-index', function (locals) {
  var posts = locals.posts.sort('-date').toArray();
  var items = posts.map(function (post) {
    var categories = post.categories ? post.categories.toArray() : [];
    var path = String(post.path || '').replace(/index\.html$/, '');
    return {
      title: post.title || '',
      category: categories.length ? categories[0].name : '',
      path: path
    };
  });

  return {
    path: 'search-index.json',
    data: JSON.stringify(items)
  };
});
