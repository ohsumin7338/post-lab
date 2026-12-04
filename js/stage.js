// 가운데 편집 화면: 미리보기 Canvas, 선택 표시(DOM), 드래그·크기 조절, 확대
import { RANGE, RATIOS } from './config.js';
import { boundsOf, hitTest, imageRect, isFullImage } from './layers.js';
import { renderDoc } from './renderer.js';
import { beginGesture, cancelGesture, changeLayer, endGesture, select, selected, state } from './state.js';
import { $, h } from './ui.js';

const canvas = $('#canvas');
const ctx = canvas.getContext('2d');
const board = $('#board');
const stage = $('#stage');
const overlay = $('#overlay');

const clamp = (v, [lo, hi]) => Math.min(hi, Math.max(lo, v));
let zoom = 'fit';
let scale = 1; // 논리 px 1개가 화면에서 차지하는 CSS px

// ── 그리기 ───────────────────────────────────────────────
export function drawPreview() {
  const { w, h: H } = RATIOS[state.doc.ratio];
  if (canvas.width !== w || canvas.height !== H) {
    canvas.width = w;
    canvas.height = H;
    layoutStage();
  }
  renderDoc(ctx, state.doc, state.assets);
}

export function layoutStage() {
  const { w, h: H } = RATIOS[state.doc.ratio];
  const pad = 56;
  scale = zoom === 'fit'
    ? Math.max(0.1, Math.min((stage.clientWidth - pad) / w, (stage.clientHeight - pad) / H, 1))
    : zoom;
  board.style.width = `${w * scale}px`;
  board.style.height = `${H * scale}px`;
  $('#zoom-label').textContent = `${Math.round(scale * 100)}%`;
  $('#zoom-fit').setAttribute('aria-pressed', String(zoom === 'fit'));
  drawOverlay();
}
export function setZoom(next) {
  zoom = next === 'fit' ? 'fit' : Math.min(2, Math.max(0.1, next));
  layoutStage();
}
export const stepZoom = (dir) => setZoom(Math.round((scale + dir * 0.1) * 10) / 10);

// ── 선택 표시 ────────────────────────────────────────────
const ALL = ['nw', 'n', 'ne', 'e', 'se', 's', 'sw', 'w'];
const HANDLES = { text: ['nw', 'ne', 'se', 'sw', 'e', 'w'], shape: ALL, image: ALL };

export function drawOverlay() {
  const l = selected();
  const box = $('#selection');
  box.hidden = !l || !l.visible;
  if (box.hidden) return;
  const kind = isFullImage(l) || l.locked ? 'none' : l.type;
  if (box.dataset.kind !== kind) {
    box.dataset.kind = kind;
    box.replaceChildren(...(HANDLES[kind] ?? []).map((d) => h('span', { class: `handle h-${d}`, 'data-dir': d })));
  }
  box.classList.toggle('locked', l.locked);
  const b = boundsOf(l, state.doc.ratio);
  Object.assign(box.style, { left: `${b.x * scale}px`, top: `${b.y * scale}px`, width: `${b.w * scale}px`, height: `${b.h * scale}px` });
}

// ── 좌표 변환 ────────────────────────────────────────────
/** 화면 좌표 → 논리 좌표. 실제 표시 크기를 기준으로 바꾸므로 확대·축소와 무관하다. */
function toLogical(e) {
  const r = canvas.getBoundingClientRect();
  return { x: ((e.clientX - r.left) * canvas.width) / r.width, y: ((e.clientY - r.top) * canvas.height) / r.height };
}

// ── 드래그 ───────────────────────────────────────────────
let drag = null;

function showGuides(x, y) {
  const [gx, gy] = overlay.querySelectorAll('.guide');
  gx.hidden = x === null;
  gy.hidden = y === null;
  if (x !== null) gx.style.left = `${x * scale}px`;
  if (y !== null) gy.style.top = `${y * scale}px`;
}

/** 중앙·안쪽 여백(72px)·가장자리에 가까우면 붙인다. Alt를 누르면 끈다. */
function snap(start, size, total, off) {
  if (off) return [start, null];
  const near = 8 / scale;
  const spots = [[total / 2 - size / 2, total / 2], [72, 72], [total - 72 - size, total - 72], [0, 0], [total - size, total]];
  return spots.find(([at]) => Math.abs(start - at) < near) ?? [start, null];
}

function moveLayer(l, o, dx, dy, e) {
  const { w: W, h: H } = RATIOS[state.doc.ratio];
  if (isFullImage(l)) {
    // 꽉 찬 이미지는 틀이 고정이므로 잘리는 위치를 옮긴다.
    const r = imageRect(o.layer, state.assets.get(l.assetId), o.box);
    const spareX = Math.abs(r.w - W) / 2;
    const spareY = Math.abs(r.h - H) / 2;
    changeLayer(l.id, {
      offX: spareX < 0.5 ? l.offX : clamp(o.layer.offX + dx / spareX, RANGE.off),
      offY: spareY < 0.5 ? l.offY : clamp(o.layer.offY + dy / spareY, RANGE.off),
    });
    return;
  }
  const b = o.box;
  let [mx, my] = [dx, dy];
  if (e.shiftKey) { if (Math.abs(dx) > Math.abs(dy)) my = 0; else mx = 0; }
  const [x, gx] = snap(b.x + mx, b.w, W, e.altKey);
  const [y, gy] = snap(b.y + my, b.h, H, e.altKey);
  showGuides(gx, gy);
  // 최소한 일부는 화면에 남겨 잃어버리지 않게 한다.
  const keep = 24;
  const nx = Math.min(W - keep, Math.max(keep - b.w, x));
  const ny = Math.min(H - keep, Math.max(keep - b.h, y));
  changeLayer(l.id, { x: (nx + b.w / 2) / W, y: (ny + b.h / 2) / H });
}

function resizeLayer(l, o, dx, dy, e) {
  const { w: W, h: H } = RATIOS[state.doc.ratio];
  const b = o.box;
  const sx = drag.dir.includes('e') ? 1 : drag.dir.includes('w') ? -1 : 0;
  const sy = drag.dir.includes('s') ? 1 : drag.dir.includes('n') ? -1 : 0;
  const max = RANGE.size[1] * W;
  let w = sx ? Math.max(16, b.w + sx * dx) : b.w;
  let hh = sy ? Math.max(16, b.h + sy * dy) : b.h;
  let fontSize = l.fontSize;
  if (sx && sy && (l.type !== 'shape' || e.shiftKey)) {
    let k = Math.max(w / b.w, hh / b.h); // 모서리: 비율 유지
    if (l.type === 'text') {
      fontSize = Math.round(clamp(o.layer.fontSize * k, RANGE.fontSize));
      k = fontSize / o.layer.fontSize;
    }
    w = b.w * k;
    hh = b.h * k;
  }
  w = Math.min(w, max);
  hh = Math.min(hh, max);
  // 반대쪽 변을 고정한다.
  const x = (sx > 0 ? b.x + w / 2 : sx < 0 ? b.x + b.w - w / 2 : b.x + b.w / 2) / W;
  if (l.type === 'text') {
    changeLayer(l.id, (cur) => {
      const next = { ...cur, w: w / W, x, fontSize };
      const height = boundsOf(next, state.doc.ratio).h;
      const top = sy < 0 ? b.y + b.h - height : b.y;
      return { ...next, y: (top + height / 2) / H };
    });
  } else {
    const y = (sy > 0 ? b.y + hh / 2 : sy < 0 ? b.y + b.h - hh / 2 : b.y + b.h / 2) / H;
    changeLayer(l.id, { w: w / W, h: hh / W, x, y });
  }
}

overlay.addEventListener('pointerdown', (e) => {
  if (e.button !== 0 || drag) return;
  e.preventDefault();
  canvas.focus({ preventScroll: true });
  const p = toLogical(e);
  const dir = e.target.dataset?.dir;
  const l = dir ? selected() : hitTest(state.doc, p.x, p.y);
  select(l?.id ?? null);
  if (!l) return;
  overlay.setPointerCapture(e.pointerId);
  drag = { dir, from: p, moved: false, origin: { layer: structuredClone(l), box: boundsOf(l, state.doc.ratio) } };
});

overlay.addEventListener('pointermove', (e) => {
  const p = toLogical(e);
  if (!drag) {
    overlay.style.cursor = hitTest(state.doc, p.x, p.y) ? 'move' : 'default';
    return;
  }
  const dx = p.x - drag.from.x;
  const dy = p.y - drag.from.y;
  if (!drag.moved) {
    if (Math.hypot(dx, dy) * scale < 3) return; // 클릭할 때의 떨림은 이동으로 보지 않는다
    drag.moved = true;
    beginGesture();
  }
  (drag.dir ? resizeLayer : moveLayer)(selected(), drag.origin, dx, dy, e);
});

function finish(cancel) {
  if (!drag) return;
  const { moved } = drag;
  drag = null;
  showGuides(null, null);
  if (moved) (cancel ? cancelGesture : endGesture)();
}
overlay.addEventListener('pointerup', () => finish(false));
overlay.addEventListener('pointercancel', () => finish(true));
overlay.addEventListener('lostpointercapture', () => finish(false));
export const isDragging = () => Boolean(drag);
export const cancelDrag = () => finish(true);

overlay.addEventListener('dblclick', () => {
  const box = $('#prop-text');
  if (selected()?.type === 'text' && box) { box.focus(); box.select(); }
});
stage.addEventListener('pointerdown', (e) => { if (e.target === stage) select(null); });
stage.addEventListener('wheel', (e) => {
  if (!e.ctrlKey) return;
  e.preventDefault();
  stepZoom(e.deltaY < 0 ? 1 : -1);
}, { passive: false });
new ResizeObserver(() => { if (state.doc) layoutStage(); }).observe(stage);
