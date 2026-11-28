// Small events index for the personalised home page (built with the site).
import type { APIRoute } from 'astro';
import { upcoming, days, dateLabel } from '../../../lib/events';

export const GET: APIRoute = () => {
  const list = upcoming().map((e) => ({ slug: `/events/${e.slug}/`, t: e.title, v: e.venue, a: e.area, c: e.category, tags: e.tags, s: e.start, e: e.end || e.start, dates: e.occurrences.length ? days(e) : [], img: e.image, l: dateLabel(e) }));
  return new Response(JSON.stringify(list), { headers: { 'Content-Type': 'application/json' } });
};
