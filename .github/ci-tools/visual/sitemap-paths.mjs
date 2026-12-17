// Page paths listed by /sitemap.xml. The sitemap is a sitemap index (one
// child per language and content type, plus the news sitemaps), so an index
// is followed into its children; a flat <urlset> is read as it is.
// `load(pathname)` returns the text of one sitemap (fetch or disk).
const LOC_RE = /<loc>\s*([^<]+?)\s*<\/loc>/g;

export async function sitemapPaths(load, pathname = '/sitemap.xml') {
  const xml = await load(pathname);
  const paths = [...xml.matchAll(LOC_RE)].map((match) => new URL(match[1]).pathname);
  if (!xml.includes('<sitemapindex')) return paths;
  const children = await Promise.all(paths.map((child) => sitemapPaths(load, child)));
  return children.flat();
}
