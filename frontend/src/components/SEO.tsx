import type { FC } from 'react';
import { useEffect } from 'react';
import { useLocation } from 'react-router-dom';
import { siteConfig } from '../config/site';
import { getImageUrl, isSafeHttpUrl, truncateMeta } from '../utils/url';

export interface BreadcrumbItem {
  name: string;
  url: string;
}

export interface CollectionListItem {
  name: string;
  url: string;
}

interface SEOProps {
  title?: string;
  description?: string;
  canonicalUrl?: string;
  ogImage?: string;
  type?: 'website' | 'article' | 'product' | 'profile';
  noindex?: boolean;
  product?: any;
  selectedVariant?: any;
  price?: number | string;
  store?: any;
  fullTitle?: string;
  breadcrumbs?: BreadcrumbItem[];
  collectionItems?: CollectionListItem[];
}

const toAbsoluteUrl = (url: string): string => {
  if (url.startsWith('http://') || url.startsWith('https://')) return url;
  return `${siteConfig.url}${url.startsWith('/') ? '' : '/'}${url}`;
};

const updateTag = (
  tagType: 'meta' | 'link',
  attr: string,
  attrValue: string,
  contentAttr: string,
  contentValue: string
) => {
  let element = document.querySelector(`${tagType}[${attr}="${attrValue}"]`);
  if (!element) {
    element = document.createElement(tagType);
    element.setAttribute(attr, attrValue);
    document.head.appendChild(element);
  }
  element.setAttribute(contentAttr, contentValue);
};

export const SEO: FC<SEOProps> = ({
  title,
  description = siteConfig.description,
  canonicalUrl,
  ogImage,
  type = 'website',
  noindex = false,
  product,
  selectedVariant,
  price,
  store,
  fullTitle,
  breadcrumbs,
  collectionItems,
}) => {
  const location = useLocation();

  useEffect(() => {
    const originalTitle = document.title;

    try {
      const computedTitle = fullTitle
        ? fullTitle
        : title
          ? `${title} | ${siteConfig.name}`
          : siteConfig.name;

      const baseCanonical =
        canonicalUrl ||
        `${siteConfig.url}${location.pathname === '/' ? '/' : location.pathname}`;

      const safeDescription = truncateMeta(description || siteConfig.description, 158);
      const effectiveOgImage = ogImage || (siteConfig.ogImage ? toAbsoluteUrl(siteConfig.ogImage) : '');

      document.title = computedTitle;
      updateTag('meta', 'name', 'description', 'content', safeDescription);
      updateTag('link', 'rel', 'canonical', 'href', baseCanonical);
      updateTag('meta', 'name', 'robots', 'content', noindex ? 'noindex, nofollow' : 'index, follow');

      updateTag('meta', 'property', 'og:title', 'content', computedTitle);
      updateTag('meta', 'property', 'og:description', 'content', safeDescription);
      updateTag('meta', 'property', 'og:url', 'content', baseCanonical);
      updateTag('meta', 'property', 'og:type', 'content', type);
      updateTag('meta', 'property', 'og:site_name', 'content', siteConfig.name);
      updateTag('meta', 'property', 'og:locale', 'content', 'az_AZ');

      if (effectiveOgImage) {
        updateTag('meta', 'property', 'og:image', 'content', effectiveOgImage);
        updateTag('meta', 'name', 'twitter:image', 'content', effectiveOgImage);
        updateTag('meta', 'name', 'twitter:card', 'content', 'summary_large_image');
      } else {
        document.querySelector('meta[property="og:image"]')?.remove();
        document.querySelector('meta[name="twitter:image"]')?.remove();
        updateTag('meta', 'name', 'twitter:card', 'content', 'summary');
      }

      updateTag('meta', 'name', 'twitter:title', 'content', computedTitle);
      updateTag('meta', 'name', 'twitter:description', 'content', safeDescription);

      const graph: Record<string, any>[] = [];

      if (breadcrumbs && breadcrumbs.length > 0) {
        graph.push({
          '@type': 'BreadcrumbList',
          itemListElement: breadcrumbs.map((crumb, index) => ({
            '@type': 'ListItem',
            position: index + 1,
            name: crumb.name,
            item: toAbsoluteUrl(crumb.url),
          })),
        });
      }

      if (product) {
        const productPrice = price !== undefined ? price : product.base_price;
        const hasStock = selectedVariant
          ? Number(selectedVariant.stock) > 0
          : Array.isArray(product.variants) && product.variants.some((v: any) => Number(v.stock) > 0);

        const brandName =
          (product.brand && String(product.brand).trim()) ||
          product.store?.name ||
          siteConfig.name;

        const productSchema: Record<string, any> = {
          '@type': 'Product',
          '@id': `${baseCanonical}#product`,
          name: product.name,
          url: baseCanonical,
          brand: {
            '@type': 'Brand',
            name: brandName,
          },
          sku: selectedVariant?.sku || `AZC-${product.id}`,
        };

        if (effectiveOgImage) {
          productSchema.image = [effectiveOgImage];
        }
        if (product.description) {
          productSchema.description = product.description;
        }
        if (product.category?.name) {
          productSchema.category = product.category.name;
        }

        const numericPrice = Number(productPrice);
        if (!Number.isNaN(numericPrice) && numericPrice > 0) {
          productSchema.offers = {
            '@type': 'Offer',
            url: baseCanonical,
            priceCurrency: 'AZN',
            price: numericPrice.toFixed(2),
            availability: hasStock ? 'https://schema.org/InStock' : 'https://schema.org/OutOfStock',
            itemCondition: 'https://schema.org/NewCondition',
            ...(product.store?.name
              ? {
                  seller: {
                    '@type': 'ClothingStore',
                    name: product.store.name,
                    ...(product.store.slug
                      ? { url: `${siteConfig.url}/store/${product.store.slug}` }
                      : {}),
                  },
                }
              : {}),
          };
        }

        const reviewCount = Number(product.review_count || 0);
        const avgRating = Number(product.avg_rating || 0);
        if (reviewCount > 0 && avgRating > 0) {
          productSchema.aggregateRating = {
            '@type': 'AggregateRating',
            ratingValue: avgRating.toFixed(1),
            reviewCount,
            bestRating: 5,
            worstRating: 1,
          };
        }

        graph.push(productSchema);
      }

      if (store) {
        const sameAsLinks = [
          isSafeHttpUrl(store.instagram_url),
          isSafeHttpUrl(store.tiktok_url),
        ].filter(Boolean) as string[];

        const storeImages = [
          store.cover_image ? getImageUrl(store.cover_image) : null,
          store.logo ? getImageUrl(store.logo) : null,
        ].filter(Boolean) as string[];

        const storeSchema: Record<string, any> = {
          '@type': 'ClothingStore',
          '@id': `${baseCanonical}#store`,
          name: store.name,
          url: baseCanonical,
          ...(store.description ? { description: store.description } : {}),
          ...(storeImages.length > 0 ? { image: storeImages } : {}),
          ...(store.logo ? { logo: getImageUrl(store.logo) } : {}),
          ...(store.phone ? { telephone: store.phone } : {}),
          ...(store.address
            ? {
                address: {
                  '@type': 'PostalAddress',
                  streetAddress: store.address,
                  addressCountry: 'AZ',
                },
              }
            : {}),
          ...(sameAsLinks.length > 0 ? { sameAs: sameAsLinks } : {}),
        };

        graph.push(storeSchema);
      }

      if (collectionItems && collectionItems.length > 0) {
        const capped = collectionItems.slice(0, 24);
        graph.push({
          '@type': 'CollectionPage',
          '@id': `${baseCanonical}#collection`,
          name: title || siteConfig.name,
          description: safeDescription,
          url: baseCanonical,
          mainEntity: {
            '@type': 'ItemList',
            numberOfItems: capped.length,
            itemListElement: capped.map((item, idx) => ({
              '@type': 'ListItem',
              position: idx + 1,
              name: item.name,
              item: toAbsoluteUrl(item.url),
            })),
          },
        });
      }

      let schemaScript = document.getElementById('route-schema');
      if (graph.length > 0) {
        if (!schemaScript) {
          schemaScript = document.createElement('script');
          schemaScript.id = 'route-schema';
          schemaScript.setAttribute('type', 'application/ld+json');
          document.head.appendChild(schemaScript);
        }
        schemaScript.textContent = JSON.stringify({
          '@context': 'https://schema.org',
          '@graph': graph,
        });
      } else if (schemaScript) {
        schemaScript.remove();
      }
    } catch (e) {
      console.error('SEO Error:', e);
    }

    return () => {
      document.title = originalTitle;
    };
  }, [
    title,
    description,
    canonicalUrl,
    ogImage,
    type,
    noindex,
    product,
    selectedVariant,
    price,
    store,
    fullTitle,
    breadcrumbs,
    collectionItems,
    location.pathname,
  ]);

  return null;
};
