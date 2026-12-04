// 공용 UI 조각: 요소 만들기, 알림, 대화상자
export const $ = (sel, root = document) => root.querySelector(sel);

/** h('button', { class:'x', onclick }, '글자', 자식) — 문자열은 항상 텍스트 노드로 들어간다. */
export function h(tag, props = {}, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (v === undefined || v === null || v === false) continue;
    if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else if (k === 'class') el.className = v;
    else if (k === 'value') el.value = v;
    else el.setAttribute(k, v === true ? '' : v);
  }
  el.append(...kids.flat().filter((x) => x !== null && x !== undefined && x !== false));
  return el;
}

export function icon(name) {
  const NS = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(NS, 'svg');
  svg.setAttribute('class', 'icon');
  svg.setAttribute('aria-hidden', 'true');
  const use = document.createElementNS(NS, 'use');
  use.setAttribute('href', `#i-${name}`);
  svg.append(use);
  return svg;
}
export const iconButton = (name, label, props = {}) =>
  h('button', { type: 'button', class: 'icon-btn', 'aria-label': label, title: label, ...props }, icon(name));

// ── 알림 ─────────────────────────────────────────────────
/** kind: success | error | info. 오류는 직접 닫거나 12초가 지날 때까지 남는다. */
export function toast(message, kind = 'info', action = null) {
  const box = $('#toasts');
  const el = h('div', { class: `toast toast-${kind}`, role: kind === 'error' ? 'alert' : 'status' },
    icon(kind === 'error' ? 'alert' : kind === 'success' ? 'check' : 'info'),
    h('p', {}, message),
    action && h('button', { type: 'button', class: 'toast-action', onclick: () => { el.remove(); action.run(); } }, action.label),
    iconButton('close', '알림 닫기', { onclick: () => el.remove() }));
  box.append(el);
  while (box.children.length > 3) box.firstElementChild.remove();
  setTimeout(() => el.remove(), kind === 'error' ? 12_000 : 6000);
}

/** 0.3초 넘게 걸리는 작업만 화면에 진행 중이라고 알린다. */
export async function working(message, promise) {
  const el = $('#working');
  const timer = setTimeout(() => { el.textContent = message; el.hidden = false; }, 300);
  try { return await promise; } finally { clearTimeout(timer); el.hidden = true; }
}

// ── 대화상자 ─────────────────────────────────────────────
/**
 * 버튼 목록을 가진 대화상자. 고른 버튼의 value를, 닫으면 null을 돌려준다.
 * validate(value)가 false를 돌려주면 닫지 않는다.
 */
export function dialog({ title, body, actions, validate, focus }) {
  return new Promise((done) => {
    const close = (v) => { dlg.close(); dlg.remove(); done(v); };
    const form = h('form', {
      method: 'dialog',
      onsubmit: (e) => {
        e.preventDefault();
        const v = e.submitter?.value ?? actions.at(-1).value;
        if (!validate || validate(v)) close(v);
      },
    },
    h('h2', {}, title),
    h('div', { class: 'dialog-body' }, typeof body === 'string' ? h('p', {}, body) : body),
    h('div', { class: 'dialog-actions' }, actions.map((a) =>
      // 취소는 submit이 아니어야 한다. 입력칸에서 Enter를 누르면 첫 번째 submit 버튼이 눌리기 때문이다.
      h('button', { type: a.value ? 'submit' : 'button', class: `btn ${a.kind ?? ''}`, value: a.value, onclick: a.value ? null : () => close(null) }, a.label))));
    const dlg = h('dialog', { class: 'dialog', 'aria-label': title, oncancel: (e) => { e.preventDefault(); close(null); } }, form);
    document.body.append(dlg);
    dlg.showModal();
    (focus ? $(focus, dlg) : dlg.querySelector('.btn.primary, .btn.danger'))?.focus();
    if (focus) $(focus, dlg)?.select?.();
  });
}
export const CANCEL = { label: '취소', value: '' };
