// Small job index for the personalised home page (built with the site).
import type { APIRoute } from 'astro';
import { jobs, govJobs } from '../../../lib/jobs';
import { isoDay } from '../../../lib/format';

export const GET: APIRoute = () => {
  const today = isoDay();
  const open = (x: string | null) => !x || x >= today;
  const list = [
    ...jobs().filter((j) => open(j.closingIso)).sort((a, b) => Number(b.id) - Number(a.id)).map((j) => ({ id: j.id, slug: `/jobs/${j.slug}/`, t: j.title, e: j.employer, c: j.category, h: j.hours, x: j.closingIso })),
    ...govJobs().filter((j) => open(j.closingIso)).map((j) => ({ id: j.id, slug: `/gov-jobs/${j.slug}/`, t: j.title, e: j.department, c: 'Government', h: j.salary, x: j.closingIso, gov: true })),
  ];
  return new Response(JSON.stringify(list), { headers: { 'Content-Type': 'application/json' } });
};
