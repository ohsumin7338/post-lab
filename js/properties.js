// 오른쪽 속성 패널과 레이어 조작 명령
import { FONTS, LIMITS, RANGE, RATIOS, RIGHTS, SHAPES, WEIGHTS } from './config.js';
import { colorField, numberField, plain, row, section, segField, selectField, textField, typing, when } from './fields.js';
import { boundsOf, isFullImage, overflowOf, uuid } from './layers.js';
import { change, changeLayer, selected, state, undo } from './state.js';
import { flagsShownAsLetters } from './text.js';
import { $, h, icon, iconButton, toast } from './ui.js';

const W = 1080;
const heightNow = () => RATIOS[state.doc.ratio].h;
const box = () => boundsOf(selected(), state.doc.ratio);
const patch = (p, o) => changeLayer(state.selectedId, p, o);
const prop = (key, opts = {}) => ({ get: () => selected()[key], set: (v) => patch({ [key]: v }, { key, ...opts }) });
const percent = (key) => ({ get: () => selected()[key] * 100, set: (v) => patch({ [key]: v / 100 }, { key }) });

// ── 레이어 명령 ──────────────────────────────────────────
export function reorder(id, target) {
  change((doc) => {
    const from = doc.layers.findIndex((l) => l.id === id);
    const to = Math.min(doc.layers.length - 1, Math.max(0, target(from)));
    doc.layers.splice(to, 0, ...doc.layers.splice(from, 1));
  });
}
export function removeSelected() {
  const l = selected();
  if (!l) return;
  change((doc) => { doc.layers = doc.layers.filter((x) => x.id !== l.id); }, { select: null });
  toast(`‘${l.name}’ 레이어를 삭제했습니다.`, 'info', { label: '되돌리기', run: undo });
}
function hasRoom() {
  if (state.doc.layers.length < LIMITS.layers) return true;
  toast(`레이어는 최대 ${LIMITS.layers}개까지 만들 수 있습니다. 쓰지 않는 레이어를 지워 주세요.`, 'error');
  return false;
}
export function addLayer(layer, at = state.doc.layers.length) {
  if (!hasRoom()) return false;
  change((doc) => { doc.layers.splice(at, 0, layer); }, { select: layer.id });
  return true;
}
export function duplicateSelected() {
  const l = selected();
  if (!l) return;
  const copy = { ...structuredClone(l), id: uuid(), x: l.x + 0.03, y: l.y + 0.03 };
  addLayer(copy, state.doc.layers.findIndex((x) => x.id === l.id) + 1);
}
export function nudge(dx, dy) {
  const l = selected();
  if (!l || l.locked || isFullImage(l)) return;
  patch({ x: l.x + dx / W, y: l.y + dy / heightNow() }, { key: 'nudge' });
}

/** 캔버스 안에 들어올 때까지 글자를 줄이고 안쪽으로 옮긴다. */
function fitText() {
  const H = heightNow();
  const m = 40;
  patch((l) => {
    const n = { ...l, w: Math.min(l.w, (W - m * 2) / W) };
    while (n.fontSize > RANGE.fontSize[0] && boundsOf(n, state.doc.ratio).h > H - m * 2) n.fontSize -= 1;
    const b = boundsOf(n, state.doc.ratio);
    n.x = (Math.min(W - m - b.w, Math.max(m, b.x)) + b.w / 2) / W;
    n.y = (Math.min(H - m - b.h, Math.max(m, b.y)) + b.h / 2) / H;
    return n;
  });
}

// ── 공용 묶음 ────────────────────────────────────────────
const layerActions = () => section(null, plain(h('div', { class: 'tool-row' },
  iconButton('up', '한 칸 앞으로', { onclick: () => reorder(state.selectedId, (i) => i + 1) }),
  iconButton('down', '한 칸 뒤로', { onclick: () => reorder(state.selectedId, (i) => i - 1) }),
  iconButton('copy', '복제', { onclick: duplicateSelected }),
  h('button', { type: 'button', class: 'btn danger-quiet', id: 'delete-layer', onclick: removeSelected }, icon('trash'), '삭제'))));

const place = (axis, at) => () => {
  const b = box();
  const [size, total] = axis === 'x' ? [b.w, W] : [b.h, heightNow()];
  const m = selected().type === 'text' ? 72 : 0;
  patch({ [axis]: (at === 0 ? m + size / 2 : at === 1 ? total - m - size / 2 : total / 2) / total });
};
// 왼쪽 위 모서리를 고정하고 크기만 바꾼다.
const sizeField = (label, key, opts = {}) => numberField({
  label, min: 8, max: 4000, unit: 'px', slider: false, ...opts,
  get: () => selected()[key] * W,
  set: (v) => patch((l) => {
    const grow = v / W - l[key];
    return key === 'w' ? { w: v / W, x: l.x + grow / 2 } : { h: v / W, y: l.y + (grow * W) / 2 / heightNow() };
  }, { key, keepTop: selected().type === 'text' }),
});
const positionGroup = (...extra) => section('위치와 크기',
  plain(h('div', { class: 'tool-row align-row' },
    iconButton('to-left', '캔버스 왼쪽에 맞춤', { onclick: place('x', 0) }),
    iconButton('to-center', '캔버스 가로 중앙', { onclick: place('x', 0.5) }),
    iconButton('to-right', '캔버스 오른쪽에 맞춤', { onclick: place('x', 1) }),
    iconButton('to-top', '캔버스 위에 맞춤', { onclick: place('y', 0) }),
    iconButton('to-middle', '캔버스 세로 중앙', { onclick: place('y', 0.5) }),
    iconButton('to-bottom', '캔버스 아래에 맞춤', { onclick: place('y', 1) }))),
  row(
    numberField({ label: 'X', min: -2000, max: 3000, unit: 'px', slider: false, get: () => box().x, set: (v) => patch((l) => ({ x: v / W + l.w / 2 }), { key: 'x' }) }),
    numberField({
      label: 'Y', min: -2000, max: 3000, unit: 'px', slider: false, get: () => box().y,
      set: (v) => patch((l) => ({ y: (v + boundsOf(l, state.doc.ratio).h / 2) / heightNow() }), { key: 'y' }),
    })),
  ...extra);

// ── 종류별 패널 ──────────────────────────────────────────
function textPanel() {
  const max = LIMITS.textLength;
  const area = h('textarea', {
    id: 'prop-text', rows: 4, placeholder: '여기에 문구를 입력하세요', spellcheck: 'false', 'aria-describedby': 'text-note',
    oninput: () => {
      const over = area.value.length > max;
      area.setAttribute('aria-invalid', String(over));
      if (!over) patch({ text: area.value }, { key: 'text', keepTop: true });
      note();
    },
  });
  const noteEl = h('p', { id: 'text-note', class: 'hint' });
  const note = () => {
    const n = area.value.length;
    noteEl.classList.toggle('error', n > max);
    noteEl.textContent = n > max
      ? `${max.toLocaleString()}자를 넘어 아직 반영하지 않았습니다. (${n.toLocaleString()}자)`
      : `${n.toLocaleString()} / ${max.toLocaleString()}자`;
  };
  const warn = h('div', { class: 'warn', id: 'overflow-warn', role: 'status' }, h('p', {}),
    h('div', { class: 'tool-row' },
      h('button', { type: 'button', class: 'btn small', id: 'fit-text', onclick: fitText }, '글자 크기 자동 맞춤'),
      h('button', { type: 'button', class: 'btn small', onclick: () => patch({ w: (W - 80) / W, x: 0.5 }, { keepTop: true }) }, '영역 넓히기')));
  const flagNote = h('p', { class: 'note', id: 'flag-note' }, '이 컴퓨터의 이모지 글꼴에는 국기 그림이 없어 KR 같은 글자로 나옵니다. 다운로드한 이미지에도 똑같이 들어갑니다.');
  const content = {
    el: h('div', { class: 'field' }, h('label', { for: 'prop-text', class: 'sr' }, '문구 내용'), area, noteEl, warn, flagNote),
    sync(force) {
      if (force || !typing(area)) { area.value = selected().text; area.setAttribute('aria-invalid', 'false'); }
      note();
      flagNote.hidden = !flagsShownAsLetters(selected().text);
      const sides = overflowOf(selected(), state.doc.ratio);
      warn.hidden = !sides.length;
      $('p', warn).textContent = sides.length ? `문구가 캔버스 ${sides.join('·')} 밖으로 나가 잘려 보입니다. 글자 크기를 줄이거나 영역을 넓혀 주세요.` : '';
    },
  };
  const keepTop = { keepTop: true };
  return [
    layerActions(),
    section('문구', content),
    section('글자',
      selectField({ label: '글꼴', options: Object.fromEntries(Object.entries(FONTS).map(([k, f]) => [k, f.label])), ...prop('font', keepTop) }),
      selectField({ label: '굵기', options: WEIGHTS, get: () => selected().weight, set: (v) => patch({ weight: +v }, keepTop) }),
      numberField({ label: '크기', min: RANGE.fontSize[0], max: 400, unit: 'px', ...prop('fontSize', keepTop) }),
      colorField({ label: '색상', ...prop('color') }),
      segField({ label: '정렬', options: [['left', '왼쪽 정렬', 'al'], ['center', '가운데 정렬', 'ac'], ['right', '오른쪽 정렬', 'ar']], ...prop('align') }),
      numberField({ label: '줄 간격', min: RANGE.lineHeight[0], max: RANGE.lineHeight[1], step: 0.05, unit: '배', ...prop('lineHeight', keepTop) }),
      numberField({ label: '자간', min: -10, max: 50, unit: '%', get: () => selected().letterSpacing * 100, set: (v) => patch({ letterSpacing: v / 100 }, { key: 'ls', keepTop: true }) }),
      numberField({ label: '불투명도', min: 0, max: 100, unit: '%', ...percent('opacity') })),
    positionGroup(sizeField('영역 너비', 'w', { slider: true, min: 40, max: 1600 })),
  ];
}

const shapePanel = () => [
  layerActions(),
  section('도형',
    selectField({ label: '모양', options: SHAPES, ...prop('kind') }),
    colorField({ label: '색상', ...prop('fill') }),
    numberField({ label: '불투명도', min: 0, max: 100, unit: '%', ...percent('opacity') }),
    when(() => selected().kind === 'rect', numberField({ label: '모서리', min: 0, max: 50, unit: '%', ...percent('radius') }))),
  positionGroup(row(sizeField('너비', 'w'), sizeField('높이', 'h'))),
];

function setFrame(v) {
  const a = state.assets.get(selected().assetId);
  const k = Math.min(0.7 / a.width, 0.7 / a.height);
  patch((l) => (v === l.frame ? {} : {
    frame: v, offX: 0, offY: 0, zoom: 1, x: 0.5, y: 0.5, ...(v === 'box' && { w: a.width * k, h: a.height * k }),
  }));
}

function imagePanel({ replaceImage }) {
  const free = () => !isFullImage(selected());
  const rights = (key) => ({
    get: () => selected().rights[key],
    set: (v) => patch((l) => ({ rights: { ...l.rights, [key]: v } }), { key: `rights-${key}` }),
  });
  return [
    layerActions(),
    section('이미지',
      plain(h('button', { type: 'button', class: 'btn wide', id: 'replace-image', onclick: replaceImage }, icon('replace'), '이미지 교체')),
      segField({ label: '배치', options: [['canvas', '캔버스에 꽉 차게'], ['box', '자유롭게 놓기']], get: () => selected().frame, set: setFrame }),
      segField({ label: '채우는 방식', options: [['cover', '채우기'], ['contain', '맞추기']], ...prop('fit') }),
      numberField({ label: '확대', min: 20, max: 500, unit: '%', ...percent('zoom') }),
      numberField({ label: '가로 위치', min: -100, max: 100, ...percent('offX') }),
      numberField({ label: '세로 위치', min: -100, max: 100, ...percent('offY') }),
      numberField({ label: '밝기', min: -90, max: 90, ...percent('brightness') }),
      numberField({ label: '불투명도', min: 0, max: 100, unit: '%', ...percent('opacity') }),
      when(free, numberField({ label: '모서리', min: 0, max: 50, unit: '%', ...percent('radius') }))),
    when(free, positionGroup(row(sizeField('너비', 'w'), sizeField('높이', 'h')))),
    section('사용 권한 기록',
      selectField({ label: '출처 구분', options: RIGHTS, ...rights('kind') }),
      textField({ label: '원본 주소', hint: 'https://', max: 500, check: (v) => v === '' || /^https?:\/\/\S+$/i.test(v), ...rights('source') }),
      textField({ label: '허가 근거·메모', hint: '예: 직접 촬영, CC0 라이선스', max: LIMITS.noteLength, ...rights('note') }),
      plain(h('p', { class: 'hint' }, '이 기록은 템플릿과 JSON에만 저장되고 완성 이미지에는 들어가지 않습니다.'))),
  ];
}

const KEYS = [
  ['방향키', '1px 이동'], ['Shift+방향키', '10px 이동'], ['Delete', '선택 레이어 삭제'], ['Ctrl+D', '복제'],
  ['Ctrl+Z', '실행 취소'], ['Ctrl+Y', '다시 실행'], ['Ctrl+S', '템플릿 저장'], ['Alt+드래그', '자석 정렬 끄기'],
];
const emptyPanel = () => [
  plain(h('div', { class: 'empty' }, icon('cursor'), h('strong', {}, '편집할 요소를 선택하세요'),
    h('p', {}, '캔버스나 레이어 목록에서 문구, 이미지, 도형을 누르면 여기에서 바꿀 수 있습니다.'))),
  section('단축키', plain(h('dl', { class: 'keys' }, KEYS.flatMap(([k, d]) => [h('dt', {}, k), h('dd', {}, d)])))),
];

// ── 조립 ─────────────────────────────────────────────────
const PANELS = { text: ['문구 편집', textPanel], shape: ['도형 편집', shapePanel], image: ['이미지 편집', imagePanel], none: ['속성', emptyPanel] };
let built = { key: null, parts: [] };

export function syncProps(actions, force = false) {
  const l = selected();
  const key = l?.id ?? 'none';
  const fresh = built.key !== key;
  if (fresh) {
    const [title, build] = PANELS[l?.type ?? 'none'];
    built = { key, parts: build(actions) };
    $('#props-title').textContent = title;
    $('#props-body').replaceChildren(...built.parts.map((p) => p.el));
    $('#props-body').scrollTop = 0;
  }
  built.parts.forEach((p) => p.sync(force || fresh));
}
