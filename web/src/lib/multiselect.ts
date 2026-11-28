// A small multi-select dropdown (button + searchable checkbox list).
import { esc, ic } from './client';

export type Opt = { value: string; label?: string; count?: number };

export function multiSelect(host: HTMLElement, opts: { options: Opt[]; selected?: string[]; placeholder: string; noun: string; onChange: (v: string[]) => void }) {
  let selected = new Set(opts.selected || []);
  host.classList.add('ms-select');
  host.innerHTML = `<button type="button" class="input ms-btn" aria-haspopup="listbox" aria-expanded="false"></button>
    <div class="ms-pop" hidden>
      <input class="input ms-find" type="search" placeholder="Search ${esc(opts.noun)}s" aria-label="Search ${esc(opts.noun)}s">
      <div class="ms-list" role="listbox" aria-multiselectable="true">${opts.options
        .map((o) => `<label class="ms-opt"><input type="checkbox" value="${esc(o.value)}"><span>${esc(o.label ?? o.value)}</span>${o.count != null ? `<span class="tiny muted">${o.count}</span>` : ''}</label>`)
        .join('')}</div>
      <div class="ms-foot"><button type="button" class="btn ghost sm ms-clear">Clear</button><button type="button" class="btn sm ms-done">Done</button></div>
    </div>`;
  const btn = host.querySelector<HTMLButtonElement>('.ms-btn')!;
  const pop = host.querySelector<HTMLElement>('.ms-pop')!;
  const find = host.querySelector<HTMLInputElement>('.ms-find')!;
  const boxes = Array.from(host.querySelectorAll<HTMLInputElement>('.ms-list input'));
  const label = () => {
    const v = [...selected];
    btn.innerHTML = `${ic('location_on')} <span>${v.length === 0 ? esc(opts.placeholder) : v.length === 1 ? esc(v[0]) : `${esc(v[0])} +${v.length - 1}`}</span>`;
    btn.classList.toggle('on', v.length > 0);
  };
  const sync = () => boxes.forEach((b) => (b.checked = selected.has(b.value)));
  const open = (o: boolean) => {
    pop.hidden = !o;
    btn.setAttribute('aria-expanded', String(o));
    if (o) {
      find.value = '';
      boxes.forEach((b) => (b.closest('label')!.hidden = false));
      setTimeout(() => find.focus(), 20);
    }
  };
  btn.addEventListener('click', () => open(pop.hidden));
  find.addEventListener('input', () => {
    const q = find.value.trim().toLowerCase();
    boxes.forEach((b) => (b.closest('label')!.hidden = !!q && !b.value.toLowerCase().includes(q)));
  });
  boxes.forEach((b) =>
    b.addEventListener('change', () => {
      b.checked ? selected.add(b.value) : selected.delete(b.value);
      label();
      opts.onChange([...selected]);
    }),
  );
  host.querySelector('.ms-clear')!.addEventListener('click', () => {
    selected.clear();
    sync();
    label();
    opts.onChange([]);
  });
  host.querySelector('.ms-done')!.addEventListener('click', () => open(false));
  document.addEventListener('click', (e) => {
    if (!pop.hidden && !host.contains(e.target as Node)) open(false);
  });
  host.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      open(false);
      btn.focus();
    }
  });
  sync();
  label();
  return {
    set(v: string[]) {
      selected = new Set(v);
      sync();
      label();
    },
    get: () => [...selected],
  };
}

/*icons*/ ['location_on'];
