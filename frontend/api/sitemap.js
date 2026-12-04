export default async function handler(req, res) {
  res.setHeader('Content-Type', 'application/xml; charset=utf-8');
  const API_URL = process.env.VITE_API_URL || 'https://api.azcloth.store';
  const SITE_URL = 'https://www.azcloth.store';

  const staticPages = [
    '',
    '/stores',
    '/about',
    '/contact',
    '/terms',
    '/privacy',
    '/seller-terms',
  ];

  const escapeXml = (unsafe) =>
    String(unsafe).replace(/[<>&'"]/g, (c) => {
      switch (c) {
        case '<':
          return '&lt;';
        case '>':
          return '&gt;';
        case '&':
          return '&amp;';
        case "'":
          return '&apos;';
        case '"':
          return '&quot;';
        default:
          return c;
      }
    });

  const formatLastmod = (val) => {
    if (!val) return null;
    const d = new Date(val);
    if (Number.isNaN(d.getTime())) return null;
    return d.toISOString();
  };

  let xml = `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">`;

  const addUrl = (path, lastmod) => {
    const safePath = escapeXml(encodeURI(path));
    const formattedDate = formatLastmod(lastmod);
    xml += `\n  <url>\n    <loc>${SITE_URL}${safePath}</loc>${
      formattedDate ? `\n    <lastmod>${formattedDate}</lastmod>` : ''
    }\n  </url>`;
  };

  staticPages.forEach((page) => addUrl(page));

  const fetchWithTimeout = async (url, ms = 8000) => {
    const controller = new AbortController();
    const id = setTimeout(() => controller.abort(), ms);
    try {
      const response = await fetch(url, { signal: controller.signal });
      clearTimeout(id);
      if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
      return await response.json();
    } catch (err) {
      clearTimeout(id);
      throw err;
    }
  };

  const fetchAllPages = async (baseUrl, maxPages = 50) => {
    let results = [];
    let url = baseUrl;
    let pages = 0;

    while (url && pages < maxPages) {
      pages++;
      const data = await fetchWithTimeout(url);
      if (!data) throw new Error('Empty response');

      if (Array.isArray(data)) {
        results = results.concat(data);
        break;
      } else if (data.results && Array.isArray(data.results)) {
        results = results.concat(data.results);
        url = data.next;
      } else {
        throw new Error('Invalid payload structure');
      }
    }
    return results;
  };

  let apiReachable = false;

  try {
    const sitemapData = await fetchWithTimeout(`${API_URL}/api/sitemap-data/`);
    if (sitemapData && (Array.isArray(sitemapData.stores) || Array.isArray(sitemapData.products))) {
      (sitemapData.categories || []).forEach((cat) => {
        if (cat.slug) addUrl(`/category/${cat.slug}`);
      });
      (sitemapData.stores || []).forEach((store) => {
        if (store.slug) addUrl(`/store/${store.slug}`, store.updated_at);
      });
      (sitemapData.products || []).forEach((product) => {
        if (product.slug) addUrl(`/product/${product.slug}`, product.updated_at);
      });
      apiReachable = true;
    }
  } catch (err) {
    console.warn('Primary /api/sitemap-data/ fetch failed, trying fallback endpoints:', err.message);
  }

  if (!apiReachable) {
    let storesSuccess = false;
    let productsSuccess = false;

    try {
      const stores = await fetchAllPages(`${API_URL}/api/stores/`);
      stores.forEach((store) => {
        if (store.slug) addUrl(`/store/${store.slug}`, store.updated_at);
      });
      storesSuccess = true;
    } catch (err) {
      console.error('Stores API fetch failed:', err);
    }

    try {
      const products = await fetchAllPages(`${API_URL}/api/products/`);
      products.forEach((product) => {
        if (product.slug) addUrl(`/product/${product.slug}`, product.updated_at);
      });
      productsSuccess = true;
    } catch (err) {
      console.error('Products API fetch failed:', err);
    }

    if (!storesSuccess && !productsSuccess) {
      res.setHeader('Cache-Control', 'no-store');
      res.status(503).send('<?xml version="1.0" encoding="UTF-8"?><error>Upstream API unavailable</error>');
      return;
    }

    res.setHeader(
      'Cache-Control',
      storesSuccess && productsSuccess
        ? 's-maxage=3600, stale-while-revalidate'
        : 's-maxage=60, stale-while-revalidate'
    );
  } else {
    res.setHeader('Cache-Control', 's-maxage=3600, stale-while-revalidate');
  }

  xml += `\n</urlset>`;
  res.status(200).send(xml);
}
