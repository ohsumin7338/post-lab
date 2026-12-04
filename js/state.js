// 편집 상태의 유일한 출처. 문서는 change()로만 바꾸고, 바뀔 때마다 구독자에게 알린다.
import { history } from './history.js';
import { boundsOf } from './layers.js';
import { RATIOS } from './config.js';

export const state = {
  doc: null, // { ratio, background, layers[] } — 아래에 깔린 레이어가 먼저
  assets: new Map(), // assetId → { id, mime, bytes, width, height, bitmap }
  selectedId: null,
  session: { templateId: null, name: '새 디자인', baseline: '' },
};

const listeners = new Set();
export const subscribe = (fn) => listeners.add(fn);
const emit = (why) => listeners.forEach((fn) => fn(why));

// ── 저장 여부 ─────────────────────────────────────────────
const savedSigs = new Map(); // templateId → 마지막으로 저장된 내용
// 키 순서는 내용이 아니다. 저장소에서 되살린 문서는 키 순서가 달라질 수 있어 정렬한 뒤 비교한다.
const sorted = (_, v) => (v && typeof v === 'object' && !Array.isArray(v)
  ? Object.fromEntries(Object.entries(v).sort(([a], [b]) => (a < b ? -1 : 1))) : v);
export const sigOf = (name, doc) => JSON.stringify([name, doc], sorted);
const signature = () => sigOf(state.session.name, state.doc);
export function isDirty() {
  const { templateId, baseline } = state.session;
  return signature() !== (savedSigs.get(templateId) ?? baseline);
}
/** sig: 실제로 저장된 내용. 저장하는 동안 더 편집했다면 계속 '변경 있음'으로 남는다. */
export function markSaved(templateId, sig) {
  state.session = { ...state.session, templateId, baseline: sig };
  savedSigs.set(templateId, sig);
  emit('session');
}
export function forgetTemplate(templateId) {
  savedSigs.delete(templateId);
  if (state.session.templateId === templateId) {
    state.session = { ...state.session, templateId: null, baseline: '' };
    emit('session');
  }
}

// ── 변경과 이력 ───────────────────────────────────────────
const snapshot = () => ({ doc: state.doc, session: state.session, selectedId: state.selectedId });
let gesture = null; // 드래그 한 번을 하나의 이력으로 묶는다
let lastKey = null;
let lastAt = 0;

function dropUnusedAssets() {
  const used = new Set();
  for (const s of [snapshot(), ...history.all()]) {
    for (const l of s.doc.layers) if (l.type === 'image') used.add(l.assetId);
  }
  for (const [id, a] of state.assets) if (!used.has(id)) { a.bitmap.close?.(); state.assets.delete(id); }
}

function record(snap) {
  history.push(snap);
  dropUnusedAssets();
}

/**
 * 문서를 바꾼다. fn은 복사본을 직접 고친다.
 * key가 같은 변경이 1초 안에 이어지면(슬라이더·연속 입력) 하나의 이력으로 합친다.
 */
export function change(fn, { key = null, select } = {}) {
  const next = structuredClone(state.doc);
  fn(next);
  const before = snapshot();
  const now = performance.now();
  if (JSON.stringify(next) !== JSON.stringify(state.doc)) {
    const merge = key && key === lastKey && now - lastAt < 1000;
    state.doc = next;
    if (select !== undefined) state.selectedId = select;
    if (!gesture && !merge) record(before);
    lastKey = key;
    lastAt = now;
  } else if (select !== undefined) state.selectedId = select;
  emit('doc');
}

export function changeLayer(id, patch, { key, keepTop = false } = {}) {
  change((doc) => {
    const l = doc.layers.find((x) => x.id === id);
    if (!l) return;
    const top = keepTop ? boundsOf(l, doc.ratio).y : 0;
    Object.assign(l, typeof patch === 'function' ? patch(l) : patch);
    // 문구가 늘거나 글자가 커져도 윗변은 제자리에 둔다.
    if (keepTop) l.y = (top + boundsOf(l, doc.ratio).h / 2) / RATIOS[doc.ratio].h;
  }, { key: key ? `${id}:${key}` : null });
}

export function beginGesture() { gesture = snapshot(); }
export function endGesture() {
  if (gesture && JSON.stringify(gesture.doc) !== JSON.stringify(state.doc)) record(gesture);
  gesture = null;
  lastKey = null;
  emit('doc');
}
export function cancelGesture() {
  if (!gesture) return;
  state.doc = gesture.doc;
  gesture = null;
  emit('doc');
}

function restore(snap) {
  if (!snap) return;
  Object.assign(state, snap);
  if (!selected()) state.selectedId = null;
  lastKey = null;
  emit('restore');
}
export const undo = () => { if (!gesture) restore(history.undo(snapshot())); };
export const redo = () => { if (!gesture) restore(history.redo(snapshot())); };

// ── 선택·이름·문서 교체 ───────────────────────────────────
export const selected = () => state.doc.layers.find((l) => l.id === state.selectedId) ?? null;
export function select(id) {
  if (state.selectedId === id) return;
  state.selectedId = id;
  emit('select');
}
export function rename(name) {
  state.session = { ...state.session, name };
  emit('session');
}

/** 문서 전체를 바꾼다. 이전 작업은 실행 취소로 되돌릴 수 있다. */
export function openDocument({ doc, assets = [], name, templateId = null, selectedId = null, baseline }, { first = false } = {}) {
  const before = first ? null : snapshot();
  for (const a of assets) state.assets.set(a.id, a);
  state.doc = doc;
  state.selectedId = selectedId;
  state.session = { templateId, name, baseline: baseline ?? sigOf(name, doc) };
  if (templateId) savedSigs.set(templateId, state.session.baseline);
  if (before) record(before);
  lastKey = null;
  emit('restore');
}
