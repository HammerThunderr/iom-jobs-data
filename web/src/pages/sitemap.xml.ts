import type { APIRoute } from 'astro';

// Every built page, from Astro's own page list.
const pages = import.meta.glob('./**/*.astro');
import { jobs, govJobs } from '../lib/jobs';
import { events } from '../lib/events';
import { load } from '../lib/data';

export const GET: APIRoute = ({ site }) => {
  const statics = Object.keys(pages)
    .map((p) => p.replace(/^\.\//, '/').replace(/index\.astro$/, '').replace(/\.astro$/, '/'))
    .filter((p) => !p.includes('[') && !/\/(404|bookmarks|events\/(my|review|community|submit))\/?$/.test(p));
  // lastmod only where we know a real date; a date that changes every build is ignored by Google.
  const seen = load<any>('seen.json') ?? {};
  const urls: (string | [string, string])[] = [
    ...statics,
    ...jobs().map((j): [string, string] => [`/jobs/${j.slug}/`, seen.jobs?.[j.id]]),
    ...govJobs().map((j): [string, string] => [`/gov-jobs/${j.slug}/`, seen.govJobs?.[j.id]]),
    ...events().map((e) => `/events/${e.slug}/`),
    ...(load<any>('bus/index.json')?.routes ?? []).map((r: any) => `/bus/route/${r.code}/`),
  ];
  const body = `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls
    .map((x) => {
      const [u, d] = Array.isArray(x) ? x : [x, ''];
      return `  <url><loc>${new URL(u, site)}</loc>${d ? `<lastmod>${d}</lastmod>` : ''}</url>`;
    })
    .join('\n')}\n</urlset>\n`;
  return new Response(body, { headers: { 'Content-Type': 'application/xml' } });
};
