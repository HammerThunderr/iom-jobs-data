// "My Manx One": the visitor's interests, kept in this browser, and used for
// the personalised home page and (when signed in) daily email alerts.
// Field names match Firestore alert_subscriptions/{uid} and the app.
import { store } from './client';

export type JobPrefs = { on: boolean; categories: string[]; keywords: string[]; gov: boolean };
export type PropertyPrefs = {
  on: boolean;
  type: 'sale' | 'rent';
  cats: string[];
  areas: string[];
  minPrice: number | null;
  maxPrice: number | null;
  minBeds: number | null;
};
export type EventPrefs = { on: boolean; categories: string[] };
export type My = { favourites: string[]; jobs: JobPrefs; property: PropertyPrefs; events: EventPrefs };

export const EMPTY: My = {
  favourites: [],
  jobs: { on: false, categories: [], keywords: [], gov: false },
  property: { on: false, type: 'sale', cats: ['residential'], areas: [], minPrice: null, maxPrice: null, minBeds: null },
  events: { on: false, categories: [] },
};

export function loadMy(): My {
  const m = store.get<Partial<My>>('my', {});
  return {
    favourites: Array.isArray(m.favourites) ? m.favourites : [],
    jobs: { ...EMPTY.jobs, ...(m.jobs || {}) },
    property: { ...EMPTY.property, ...(m.property || {}) },
    events: { ...EMPTY.events, ...(m.events || {}) },
  };
}

export function saveMy(m: My) {
  store.set('my', m);
}

export const hasInterests = (m: My) => m.jobs.on || m.property.on || m.events.on || m.favourites.length > 0;

// ── matching (same rules as scripts/alerts/send_alerts.py) ──

export type LiteJob = { id: string; slug: string; t: string; e: string; c: string; h: string; x: string | null; gov?: boolean };
export type LiteEvent = { slug: string; t: string; v: string; a: string; c: string; tags: string[]; s: string; e: string; dates: string[]; img: string };

/** "Port St. Mary" and "Port St Mary", "St John's" and "St Johns" are the same place. */
export const normPlace = (s: string) => String(s || '').toLowerCase().replace(/[.']/g, '').replace(/\s+/g, ' ').trim();

const kwHit = (kws: string[], text: string) => !kws.length || kws.some((k) => text.toLowerCase().includes(k.toLowerCase()));

export function matchJob(p: JobPrefs, j: LiteJob): boolean {
  if (!p.on) return false;
  if (j.gov) return p.gov && kwHit(p.keywords, `${j.t} ${j.e}`);
  return (!p.categories.length || p.categories.includes(j.c)) && kwHit(p.keywords, `${j.t} ${j.e}`);
}

export function matchProperty(p: PropertyPrefs, l: any): boolean {
  if (!p.on || l.listingType !== p.type || !p.cats.includes(l.category)) return false;
  if (p.areas.length) {
    const places = [l.locality, l.parish].filter(Boolean).map(normPlace);
    if (!p.areas.some((a) => places.includes(normPlace(a)))) return false;
  }
  if (p.minPrice && (l.price == null || l.price < p.minPrice)) return false;
  if (p.maxPrice && l.price != null && l.price > p.maxPrice) return false;
  if (p.minBeds && (l.bedrooms ?? 0) < p.minBeds) return false;
  return true;
}

export function matchEvent(p: EventPrefs, e: LiteEvent): boolean {
  if (!p.on) return false;
  return !p.categories.length || p.categories.includes(e.c) || e.tags.some((t) => p.categories.includes(t));
}

export const SALE_STEPS = [100000, 150000, 200000, 250000, 300000, 350000, 400000, 500000, 600000, 750000, 1000000, 1500000];
export const RENT_STEPS = [500, 750, 1000, 1250, 1500, 2000, 2500, 3000];
