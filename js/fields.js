// 패널에서 쓰는 입력 부품.
// 각 부품은 { el, sync(force) }를 돌려준다. sync는 상태 → 화면 방향으로만 쓰고,
// 사용자가 입력 중인 칸은 force일 때만 덮어쓴다(한글 조합이 끊기지 않게).
import { SWATCHES } from './config.js';
import { h, icon, toast } from './ui.js';

let seq = 0;
export const nextId = () => `f${++seq}`;
/** 패널이 통째로 바뀌며 사라진 입력칸은 정리하지 않는다(그때는 선택된 레이어가 없을 수 있다). */
const afterBlur = (el, fn) => setTimeout(() => { if (el.isConnected) fn(); });
export const typing = (el) => document.activeElement === el;

export function numberField({ label, min, max, step = 1, unit = '', get, set, slider = true }) {
  const id = nextId();
  const digits = step < 1 ? String(step).split('.')[1].length : 0;
  const show = () => String(+get().toFixed(digits));
  const ok = (v) => v !== '' && Number.isFinite(+v) && +v >= min && +v <= max;
  const box = h('input', {
    id, type: 'number', min, max, step, class: 'num',
    oninput: () => {
      const good = ok(box.value);
      box.setAttribute('aria-invalid', String(!good));
      if (good) set(+box.value);
    },
    onblur: () => afterBlur(box, () => {
      if (!ok(box.value)) toast(`${label}: ${min}~${max}${unit} 사이의 숫자를 입력해 주세요. 이전 값을 유지했습니다.`, 'error');
      box.value = show();
      box.setAttribute('aria-invalid', 'false');
    }),
  });
  const range = slider && h('input', { type: 'range', min, max, step, 'aria-label': `${label} 조절`, oninput: () => set(+range.value) });
  return {
    el: h('div', { class: slider ? 'field field-slider' : 'field field-num' },
      h('label', { for: id }, label), range, h('span', { class: 'num-wrap' }, box, unit && h('span', { class: 'unit' }, unit))),
    sync(force) {
      if (force || !typing(box)) { box.value = show(); box.setAttribute('aria-invalid', 'false'); }
      if (range) range.value = get();
    },
  };
}

export function segField({ label, options, get, set }) {
  const btns = options.map(([value, text, ic]) => h('button', {
    type: 'button', 'aria-label': ic ? text : null, title: ic ? text : null, onclick: () => set(value),
  }, ic ? icon(ic) : text));
  return {
    el: h('div', { class: 'field' }, h('span', { class: 'label' }, label), h('div', { class: 'seg', role: 'group', 'aria-label': label }, btns)),
    sync: () => btns.forEach((b, i) => b.setAttribute('aria-pressed', String(options[i][0] === get()))),
  };
}

export function selectField({ label, options, get, set }) {
  const id = nextId();
  const el = h('select', { id, onchange: () => set(el.value) }, Object.entries(options).map(([v, t]) => h('option', { value: v }, t)));
  return { el: h('div', { class: 'field field-inline' }, h('label', { for: id }, label), el), sync: () => { el.value = get(); } };
}

export function textField({ label, hint, max, get, set, check = () => true }) {
  const id = nextId();
  const el = h('input', {
    id, type: 'text', maxlength: max, placeholder: hint,
    oninput: () => {
      const good = check(el.value);
      el.setAttribute('aria-invalid', String(!good));
      if (good) set(el.value);
    },
  });
  return {
    el: h('div', { class: 'field' }, h('label', { for: id }, label), el),
    sync: (force) => { if (force || !typing(el)) { el.value = get(); el.setAttribute('aria-invalid', 'false'); } },
  };
}

export function colorField({ label, get, set }) {
  const id = nextId();
  const pick = h('input', { type: 'color', 'aria-label': `${label} 고르기`, oninput: () => set(pick.value.toUpperCase()) });
  const hex = h('input', {
    id, type: 'text', class: 'hex', maxlength: 7, spellcheck: 'false', autocomplete: 'off',
    oninput: () => {
      const good = /^#[0-9a-f]{6}$/i.test(hex.value);
      hex.setAttribute('aria-invalid', String(!good));
      if (good) set(hex.value.toUpperCase());
    },
    onblur: () => afterBlur(hex, () => { hex.value = get(); hex.setAttribute('aria-invalid', 'false'); }),
  });
  const dots = SWATCHES.map((c) => {
    const b = h('button', { type: 'button', class: 'swatch', 'aria-label': `${label} ${c}`, title: c, onclick: () => set(c) });
    b.style.background = c;
    return b;
  });
  return {
    el: h('div', { class: 'field' }, h('div', { class: 'color-row' }, h('label', { for: id }, label), pick, hex), h('div', { class: 'swatches' }, dots)),
    sync(force) {
      pick.value = get().toLowerCase();
      if (force || !typing(hex)) hex.value = get();
      dots.forEach((d, i) => d.setAttribute('aria-pressed', String(SWATCHES[i] === get())));
    },
  };
}

// ── 묶음 ─────────────────────────────────────────────────
const syncAll = (parts) => (force) => parts.forEach((p) => p.sync(force));
export const plain = (el) => ({ el, sync() {} });
export const section = (title, ...parts) => ({ el: h('section', { class: 'group' }, title && h('h3', {}, title), parts.map((p) => p.el)), sync: syncAll(parts) });
export const row = (...parts) => ({ el: h('div', { class: 'row' }, parts.map((p) => p.el)), sync: syncAll(parts) });
/** 조건이 맞을 때만 보이는 부품 */
export const when = (show, part) => ({ el: part.el, sync: (force) => { part.el.hidden = !show(); part.sync(force); } });
