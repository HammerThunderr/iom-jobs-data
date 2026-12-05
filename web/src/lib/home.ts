// Plain-English lines for the home page, worked out from the data feeds.
// Shared by the build (first paint) and the browser (kept fresh), so no Node
// imports here. Every function returns escaped HTML.

const TZ = 'Europe/London';
const esc = (s: unknown) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]!));
const MONTHS = ['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october', 'november', 'december'];
const DAYS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];

export type Now = { iso: string; mins: number; dow: number };

/** The date, minute of the day and weekday on the Island right now. */
export function islandNow(d = new Date()): Now {
  const p = Object.fromEntries(
    new Intl.DateTimeFormat('en-GB', { timeZone: TZ, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false })
      .formatToParts(d)
      .map((x) => [x.type, x.value]),
  );
  const iso = `${p.year}-${p.month}-${p.day}`;
  return { iso, mins: (Number(p.hour) % 24) * 60 + Number(p.minute), dow: new Date(iso + 'T12:00:00Z').getUTCDay() };
}

const addDays = (iso: string, n: number) => new Date(Date.parse(iso + 'T12:00:00Z') + n * 86400000).toISOString().slice(0, 10);
const dowOf = (iso: string) => new Date(iso + 'T12:00:00Z').getUTCDay();
const toMins = (hm: string) => {
  const [h, m] = String(hm || '').split(':').map(Number);
  return isNaN(h) ? -1 : h * 60 + (m || 0);
};

/** 19:00 -> 7pm, 17:10 -> 5.10pm, 12:00 -> noon. Takes "HH:MM" or minutes. */
export function clock(v: string | number): string {
  const m = typeof v === 'number' ? v : toMins(v);
  if (m < 0) return String(v);
  const h = Math.floor(m / 60) % 24;
  const mm = m % 60;
  if (h === 12 && !mm) return 'noon';
  if (h === 0 && !mm) return 'midnight';
  return `${h % 12 || 12}${mm ? '.' + String(mm).padStart(2, '0') : ''}${h < 12 ? 'am' : 'pm'}`;
}

/** "2026-12-22" -> "22 December" (adds the weekday when asked). */
export function longDate(iso: string, weekday = false): string {
  const d = new Date(iso + 'T12:00:00Z');
  if (isNaN(d.getTime())) return '';
  return d.toLocaleDateString('en-GB', { timeZone: 'UTC', day: 'numeric', month: 'long', ...(weekday ? { weekday: 'long' } : {}) });
}

/** '' for today, ' tomorrow', or ' on Monday'. */
function when(iso: string, now: Now): string {
  if (iso === now.iso) return '';
  if (iso === addDays(now.iso, 1)) return ' tomorrow';
  return ` on ${DAYS[dowOf(iso)]}`;
}

function list(items: string[]): string {
  return items.length < 2 ? items.join('') : `${items.slice(0, -1).join(', ')} and ${items[items.length - 1]}`;
}

// ── Ferry ──
function ferryIso(label: string): string {
  const m = String(label || '').match(/(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})/);
  if (!m) return '';
  const mi = MONTHS.indexOf(m[2].toLowerCase());
  return mi < 0 ? '' : `${m[3]}-${String(mi + 1).padStart(2, '0')}-${m[1].padStart(2, '0')}`;
}
const shipName = (s: string) => String(s || '').replace(/ben-my-chree/i, 'Ben-my-Chree');

export function ferryLine(f: any, now: Now = islandNow()): string {
  const notes: string[] = [];
  for (const day of f?.days || []) {
    const iso = ferryIso(day.date);
    if (!iso || iso < now.iso) continue;
    for (const s of day.sailings || []) {
      if (iso === now.iso && toMins(s.departTime) <= now.mins) continue;
      if (/cancel/i.test(`${s.status} ${s.statusType}`)) {
        notes.push(`The ${clock(s.departTime)} from ${esc(s.departPort)}${when(iso, now)} is cancelled.`);
        continue;
      }
      const odd = s.statusType && !/scheduled|on.?time/i.test(s.statusType) && s.status ? ` (${esc(String(s.status).toLowerCase())})` : '';
      const ship = s.ferry ? `The ${esc(shipName(s.ferry))}` : 'The next ferry';
      return `${notes.join(' ')}${notes.length ? ' ' : ''}${ship} leaves ${esc(s.departPort)} at ${clock(s.departTime)}${when(iso, now)}${odd}, due in ${esc(s.arrivePort)} ${clock(s.arriveTime)}.`;
    }
  }
  return notes.length ? notes.join(' ') : 'No more sailings listed. See the full timetable.';
}

// ── Flights ──
export function flightsLine(f: any, now: Now = islandNow()): string {
  const next = (f?.departures || [])
    .filter((d: any) => toMins(d.scheduled) >= now.mins && !/departed|airborne|closed/i.test(d.status || ''))
    .slice(0, 3);
  if (!next.length) return 'No more departures today.';
  const parts = next.map((d: any) => {
    const st = String(d.status || '');
    const note = /cancel/i.test(st) ? ' (cancelled)' : /delay|expected|estimated|revised/i.test(st) ? ` (${esc(st.toLowerCase())})` : '';
    return `${esc(d.destination)} ${clock(d.scheduled)}${note}`;
  });
  return `${list(parts)}.`;
}

// ── Tide ──
export function tideLine(h: any, now: Now = islandNow()): string {
  for (const d of h?.tides?.days || []) {
    for (const t of d.tides || []) {
      if (t.type !== 'high') continue;
      if (d.date < now.iso || (d.date === now.iso && toMins(t.time) <= now.mins)) continue;
      const m = typeof t.height_m === 'number' ? `, ${t.height_m.toFixed(1)} metres` : '';
      return `High water in ${esc(h.tides.port || 'Douglas')} at ${clock(t.time)}${when(d.date, now)}${m}.`;
    }
  }
  return 'See high and low water times.';
}

// ── Roads ──
export function roadLine(h: any): string {
  const top = (h?.roads?.top || []).find((r: any) => r.road && !/^various/i.test(r.road)) || h?.roads?.top?.[0];
  if (!top) return 'No closures listed for today.';
  const pill = /closure/i.test(top.type || 'closure') ? 'closed' : String(top.type).toLowerCase();
  const where = [top.road, top.area].filter(Boolean).map(esc).join(', ');
  return `${where} <span class="closed">${esc(pill)}</span>${top.endDate ? ` until ${longDate(top.endDate)}` : ''}.`;
}

export function roadsCount(h: any): string {
  const n = h?.roads?.today;
  if (n == null) return 'Roadworks and events';
  return n === 0 ? 'No closures today' : `${n} closure${n === 1 ? '' : 's'} today`;
}

// ── Pharmacies ──
type Open = { area: string; name: string; slots: number[][] };
const shortArea = (a: string) => String(a || '').replace(/\s*\(.*\)\s*$/, '');

function openOn(h: any, iso: string): Open[] {
  const dow = dowOf(iso);
  if (dow === 0 || (h?.bankHolidays || []).includes(iso)) {
    return (h?.pharmacyRota || []).filter((r: any) => r.date === iso && r.slots?.length);
  }
  return (h?.pharmacies || []).map((p: any) => ({ area: p.area, name: p.name, slots: dow === 6 ? p.sat : p.monFri })).filter((p: Open) => p.slots?.length);
}

export function pharmacyLine(h: any, now: Now = islandNow()): string {
  if (!h?.pharmacies?.length) return 'Opening hours and the duty rota';
  const today = openOn(h, now.iso);
  const open = today.filter((p) => p.slots.some(([a, b]) => a <= now.mins && now.mins < b));
  if (open.length) {
    const ends = open.map((p) => p.slots.find(([a, b]) => a <= now.mins && now.mins < b)![1]);
    if (open.length <= 3) {
      const areas = [...new Set(open.map((p) => shortArea(p.area)))];
      return `Open now in ${esc(list(areas))}, until ${clock(Math.max(...ends))}`;
    }
    const counts = new Map<number, number>();
    ends.forEach((e) => counts.set(e, (counts.get(e) || 0) + 1));
    const most = [...counts.entries()].sort((a, b) => b[1] - a[1])[0][0];
    return `${open.length} open now. Most close at ${clock(most)}`;
  }
  for (let i = 0; i < 8; i++) {
    const iso = addDays(now.iso, i);
    const starts = openOn(h, iso).flatMap((p) => p.slots.filter(([a]) => i > 0 || a > now.mins).map(([a]) => ({ a, area: shortArea(p.area) })));
    if (!starts.length) continue;
    const first = Math.min(...starts.map((s) => s.a));
    const areas = [...new Set(starts.filter((s) => s.a === first).map((s) => s.area))];
    const who = areas.length > 3 ? 'Most' : esc(list(areas));
    const verb = areas.length === 1 ? 'opens' : 'open';
    return `All closed now. ${who} ${verb} ${clock(first)}${when(iso, now) || ' today'}`;
  }
  return 'All closed now. See the duty rota';
}

// ── Schools ──
export function schoolLine(h: any): string {
  const n = h?.schools?.next;
  if (!n?.date) return 'Term dates for every school';
  const label = n.label || (n.type === 'term_start' ? 'Back to school' : n.type === 'half_term' ? 'Half term' : 'Term ends');
  return `${esc(label)} on ${longDate(n.date, true)}`;
}

// ── Homes ──
const NUM = ['', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight'];
const TYPE: Record<string, string> = { terraced: 'terrace', 'semi-detached': 'semi', semi_detached: 'semi', flat: 'flat', apartment: 'apartment' };

export function homeTitle(l: any): string {
  const t = TYPE[l.propertyType] || String(l.propertyType || 'home').replace(/[-_]/g, ' ');
  const beds = l.bedrooms && NUM[l.bedrooms] ? `${NUM[l.bedrooms]}-bed ${t}` : t.charAt(0).toUpperCase() + t.slice(1);
  const where = shortArea(l.locality || l.parish || '').replace(/^Port St\. Mary$/, 'Port St Mary');
  return `${beds}${l.listingType === 'rent' ? ' to rent' : ''}${where ? ', ' + where : ''}`;
}

export function homePrice(l: any): string {
  if (l.price == null) return l.priceNote || 'Price on application';
  const n = '£' + Math.round(l.price).toLocaleString('en-GB');
  if (l.listingType === 'rent') return l.priceQualifier === 'pa' ? `${n} a year` : `${n} a month`;
  return n;
}

/** Job board salaries are often cut short ("£29,336 - £35,386 per a"). */
export function tidySalary(s: string): string {
  let v = String(s || '').split('\n')[0].replace(/\s+/g, ' ').trim();
  if (!v.includes('£')) return '';
  v = v.replace(/\s+per\s+a(nn?u?m?)?$/i, ' a year').replace(/\s+per$/i, '').replace(/\s+-\s+/g, ' to ');
  return v;
}

/** "Today", "Tomorrow", "Sat and Sun" or "Fri" for the dates an event runs this week. */
export function eventTag(dates: string[], now: Now = islandNow()): string {
  const next = dates.filter((d) => d >= now.iso).sort();
  if (!next.length) return '';
  if (next[0] === now.iso) return 'Today';
  if (next[0] === addDays(now.iso, 1)) return 'Tomorrow';
  const short = (d: string) => new Date(d + 'T12:00:00Z').toLocaleDateString('en-GB', { timeZone: 'UTC', weekday: 'short' });
  const week = next.filter((d) => d <= addDays(now.iso, 6));
  if (week.length === 2) return `${short(week[0])} and ${short(week[1])}`;
  return short(next[0]);
}
