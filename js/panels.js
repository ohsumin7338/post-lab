// 왼쪽 도구 패널: 디자인, 이미지, 텍스트, 도형, 배경, 내 템플릿, 레이어
import { LIMITS, PATTERNS, SHAPES } from './config.js';
import { colorField, numberField, plain, section, segField, when } from './fields.js';
import { isFullImage, makeShape, makeText } from './layers.js';
import { addLayer, reorder } from './properties.js';
import { renderThumb } from './renderer.js';
import { change, changeLayer, select, state } from './state.js';
import { DESIGNS, buildDesign } from './templates.js';
import { ensureFonts } from './text.js';
import { $, h, icon, iconButton } from './ui.js';

function designsPanel({ applyDesign, startBlank }) {
  const card = (d) => {
    const shot = h('span', { class: 'shot' });
    const { doc } = buildDesign(d.key);
    ensureFonts(doc.layers).then(() => shot.append(renderThumb(doc, new Map(), 240)));
    return h('button', { type: 'button', class: 'design', 'data-design': d.key, onclick: () => applyDesign(d.key) },
      shot, h('strong', {}, d.name), h('span', { class: 'sub' }, d.ratio));
  };
  return section(null,
    plain(h('p', { class: 'lead' }, '고르면 바로 편집할 수 있습니다. 글자, 색, 도형을 모두 바꿔 보세요.')),
    plain(h('div', { class: 'design-grid' }, DESIGNS.map(card))),
    plain(h('button', { type: 'button', class: 'btn wide', id: 'start-blank', onclick: startBlank }, icon('plus'), '빈 캔버스로 시작')));
}

const imagesPanel = ({ pickImage }) => section(null,
  plain(h('button', { type: 'button', class: 'drop', id: 'drop', onclick: pickImage },
    icon('image'), h('strong', {}, '이미지 불러오기'), h('span', {}, '누르거나 파일을 화면에 끌어다 놓으세요'))),
  plain(h('div', { class: 'inline-error', id: 'image-error', hidden: true })),
  plain(h('dl', { class: 'specs' },
    h('dt', {}, '형식'), h('dd', {}, 'PNG, JPEG(JPG)'),
    h('dt', {}, '용량'), h('dd', {}, `최대 ${LIMITS.imageBytes / 1048576}MB`),
    h('dt', {}, '크기'), h('dd', {}, `한 변 ${LIMITS.imageSide}px, 총 ${LIMITS.imagePixels / 1e4}만 픽셀까지`))),
  plain(h('p', { class: 'hint' }, '이미지는 이 브라우저 안에서만 처리되며 서버로 보내지 않습니다. 촬영 위치 같은 메타데이터는 불러올 때 지워집니다.')));

const brightnessOf = (c) => [1, 3, 5].reduce((s, i, k) => s + parseInt(c.slice(i, i + 2), 16) * [0.3, 0.59, 0.11][k], 0);
export function addText(name, options) {
  const dark = state.doc.layers.some((l) => isFullImage(l) && l.visible) || brightnessOf(state.doc.background.color) < 140;
  if (!addLayer(makeText({ name, color: dark ? '#FFFFFF' : '#201D32', ...options }))) return;
  // 속성 패널은 다음 프레임에 새로 그려지므로 그 뒤에 입력칸으로 옮긴다.
  requestAnimationFrame(() => { $('#prop-text')?.focus(); $('#prop-text')?.select(); });
}
const PRESETS = [
  ['title', '제목', { text: '제목을 입력하세요', weight: 900, fontSize: 104, lineHeight: 1.2 }],
  ['sub', '부제목', { text: '부제목을 입력하세요', weight: 700, fontSize: 60 }],
  ['body', '본문', { text: '본문을 입력하세요', weight: 500, fontSize: 36, lineHeight: 1.5 }],
  ['serif', '명조 문장', { text: '마음에 남는 한 문장', font: 'serif', weight: 700, fontSize: 80, lineHeight: 1.4 }],
];
export const addTitle = () => addText(...PRESETS[0].slice(1));
const textsPanel = () => section(null,
  plain(h('div', { class: 'text-presets' }, PRESETS.map(([key, name, o]) =>
    h('button', { type: 'button', class: `preset p-${key}`, id: `add-${key}`, onclick: () => addText(name, o) }, `${name} 추가`)))),
  plain(h('p', { class: 'hint' }, '추가한 문구는 캔버스에서 끌어 옮기고 오른쪽 패널에서 바꿉니다. 캔버스의 문구를 두 번 누르면 입력칸으로 이동합니다.')));

const SHAPE_FILL = { rect: '#7254E8', ellipse: '#FF5A2B', ring: '#2444E0', half: '#FFC928', quarter: '#0B6E5B', triangle: '#F5B8CB', burst: '#FF5A2B' };
const shapesPanel = () => section(null,
  plain(h('div', { class: 'shape-grid' }, Object.entries(SHAPES).map(([kind, name]) =>
    h('button', {
      type: 'button', class: 'shape', 'data-shape': kind,
      onclick: () => addLayer(makeShape({ kind, name, fill: SHAPE_FILL[kind], ...(kind === 'half' && { h: 0.15 }) })),
    }, icon(`s-${kind}`), name)))),
  plain(h('p', { class: 'hint' }, '사각형을 문구 아래에 깔고 불투명도를 낮추면 사진 위 글자가 또렷해집니다.')));

function backgroundPanel() {
  const bg = (key) => ({ get: () => state.doc.background[key], set: (v) => change((d) => { d.background[key] = v; }, { key: `bg-${key}` }) });
  const isGradient = () => state.doc.background.type === 'gradient';
  const hasPattern = () => state.doc.background.pattern !== 'none';
  const covered = () => state.doc.layers.some((l) => isFullImage(l) && l.visible && l.fit === 'cover' && l.opacity === 1);
  return section(null,
    when(covered, plain(h('p', { class: 'note' }, '꽉 찬 이미지가 배경을 덮고 있습니다. 이미지의 불투명도를 낮추거나 ‘맞추기’로 바꾸면 배경이 보입니다.'))),
    segField({ label: '종류', options: [['solid', '단색'], ['gradient', '그라데이션']], ...bg('type') }),
    colorField({ label: '배경색', ...bg('color') }),
    when(isGradient, colorField({ label: '끝 색', ...bg('color2') })),
    when(isGradient, numberField({ label: '방향', min: 0, max: 360, step: 5, unit: '°', ...bg('angle') })),
    segField({ label: '무늬', options: Object.entries(PATTERNS), ...bg('pattern') }),
    when(hasPattern, colorField({ label: '무늬 색', ...bg('patternColor') })),
    when(hasPattern, numberField({
      label: '진하기', min: 0, max: 100, unit: '%', get: () => state.doc.background.patternOpacity * 100,
      set: (v) => change((d) => { d.background.patternOpacity = v / 100; }, { key: 'bg-po' }),
    })));
}

const templatesPanel = (a) => plain(h('div', { class: 'group' },
  h('button', { type: 'button', class: 'btn primary wide', id: 'tpl-save-new', onclick: a.saveAsNew }, icon('plus'), '새 템플릿으로 저장'),
  h('div', { class: 'tpl-list', id: 'tpl-list' }),
  h('div', { class: 'json-box' }, h('h3', {}, 'JSON 파일'),
    h('div', { class: 'tool-row' },
      h('button', { type: 'button', class: 'btn', id: 'json-import', onclick: a.pickJson }, icon('upload'), '가져오기'),
      h('button', { type: 'button', class: 'btn', id: 'json-export-all', onclick: a.exportAll }, icon('download'), '모두 내보내기')),
    h('div', { class: 'inline-error', id: 'json-error', hidden: true }),
    h('p', { class: 'hint' }, '이미지까지 모두 담긴 파일입니다. 다른 컴퓨터에서 가져오면 그대로 이어서 편집할 수 있습니다.'))));

const thumbUrls = [];
const dateText = new Intl.DateTimeFormat('ko', { month: 'long', day: 'numeric', hour: '2-digit', minute: '2-digit', hour12: false });
/** 저장소에서 읽은 레코드만으로 목록을 다시 그린다. */
export function renderTemplateList(records, a) {
  const list = $('#tpl-list');
  if (!list) return;
  thumbUrls.splice(0).forEach((u) => URL.revokeObjectURL(u));
  if (!records.length) {
    list.replaceChildren(h('div', { class: 'empty' }, icon('folder'), h('strong', {}, '저장한 템플릿이 없습니다'),
      h('p', {}, '지금 작업을 저장하면 다음에 접속해도 여기에서 다시 열 수 있습니다.')));
    return;
  }
  list.replaceChildren(...records.map((r) => {
    const url = URL.createObjectURL(new Blob([r.thumbnail], { type: 'image/jpeg' }));
    thumbUrls.push(url);
    const active = state.session.templateId === r.id;
    return h('article', { class: `tpl${active ? ' active' : ''}`, 'data-id': r.id },
      h('button', { type: 'button', class: 'tpl-open', 'aria-label': `${r.name} 불러오기`, onclick: () => a.openTemplate(r.id) },
        h('span', { class: 'shot' }, h('img', { src: url, alt: '' })),
        h('span', { class: 'tpl-info' }, h('strong', {}, r.name), h('span', { class: 'sub', title: '마지막으로 저장한 시각' }, `${r.ratio}, ${dateText.format(new Date(r.updatedAt))}`),
          active && h('span', { class: 'badge' }, '편집 중'))),
      h('div', { class: 'tpl-actions' },
        iconButton('download', `${r.name} JSON으로 내보내기`, { onclick: () => a.exportOne(r.id) }),
        iconButton('trash', `${r.name} 삭제`, { onclick: () => a.deleteTemplate(r.id) })));
  }));
}

function layersPanel() {
  const list = h('ol', { class: 'layer-list', id: 'layer-list' });
  let dragId = null;
  let drawn = '';
  const label = (l) => (l.type === 'text' ? l.text.trim().replace(/\s+/g, ' ').slice(0, 40) || '(빈 문구)' : l.name);
  const item = (l) => {
    const toggle = (k) => () => changeLayer(l.id, { [k]: !l[k] });
    const active = l.id === state.selectedId;
    return h('li', {
      class: `layer${active ? ' active' : ''}${l.visible ? '' : ' off'}`, draggable: 'true', 'data-id': l.id,
      ondragstart: (e) => { dragId = l.id; e.dataTransfer.effectAllowed = 'move'; e.dataTransfer.setData('text/plain', l.name); },
      ondragover: (e) => { if (dragId) { e.preventDefault(); e.currentTarget.classList.add('over'); } },
      ondragleave: (e) => e.currentTarget.classList.remove('over'),
      ondragend: () => { dragId = null; },
      ondrop: (e) => {
        if (!dragId) return;
        e.preventDefault();
        e.currentTarget.classList.remove('over');
        if (dragId !== l.id) reorder(dragId, () => state.doc.layers.findIndex((x) => x.id === l.id));
        dragId = null;
      },
    },
    h('button', { type: 'button', class: 'layer-name', 'data-key': `${l.id}-n`, 'aria-pressed': String(active), onclick: () => select(l.id) },
      icon(l.type), h('span', {}, label(l))),
    iconButton(l.visible ? 'eye' : 'eye-off', l.visible ? '숨기기' : '보이기', { 'data-key': `${l.id}-v`, onclick: toggle('visible') }),
    iconButton(l.locked ? 'lock' : 'unlock', l.locked ? '잠금 풀기' : '잠그기', { 'data-key': `${l.id}-l`, onclick: toggle('locked') }));
  };
  return {
    el: h('div', { class: 'group' }, h('p', { class: 'lead' }, '위에 있을수록 앞에 보입니다. 끌어서 순서를 바꾸세요.'), list),
    sync() {
      const now = JSON.stringify([state.selectedId, state.doc.layers.map((l) => [l.id, label(l), l.visible, l.locked])]);
      if (now === drawn) return;
      drawn = now;
      const focused = document.activeElement?.dataset?.key;
      list.replaceChildren(...(state.doc.layers.length
        ? state.doc.layers.map(item).reverse()
        : [h('li', { class: 'empty' }, icon('layers'), h('strong', {}, '레이어가 없습니다'), h('p', {}, '문구나 이미지를 추가하면 여기에 쌓입니다.'))]));
      if (focused) list.querySelector(`[data-key="${focused}"]`)?.focus();
    },
  };
}

const PANELS = {
  designs: ['기본 제공 디자인', designsPanel], images: ['이미지', imagesPanel], texts: ['텍스트', textsPanel], shapes: ['도형', shapesPanel],
  background: ['배경', backgroundPanel], templates: ['내 템플릿', templatesPanel], layers: ['레이어', layersPanel],
};
let left = null;
export function openPanel(key, actions) {
  if (left?.key === key) return;
  const [title, build] = PANELS[key];
  left = { key, part: build(actions) };
  $('#panel-title').textContent = title;
  $('#panel-body').replaceChildren(left.part.el);
  $('#panel-body').scrollTop = 0;
  document.querySelectorAll('#rail button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.panel === key)));
  left.part.sync(true);
  if (key === 'templates') actions.refreshTemplates();
}
export const syncLeft = (force = false) => left?.part.sync(force);
