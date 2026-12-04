// 레이어 생성, 경계 계산, 선택 판정. 좌표 규칙은 CLAUDE.md 참고.
import { RATIOS, SHAPES } from './config.js';
import { layoutText } from './text.js';

export const uuid = () => crypto.randomUUID?.()
  ?? '10000000-1000-4000-8000-100000000000'.replace(/[018]/g, (c) =>
    (+c ^ (crypto.getRandomValues(new Uint8Array(1))[0] & (15 >> (+c / 4)))).toString(16));

const base = (type, name) => ({ id: uuid(), type, name, x: 0.5, y: 0.5, w: 0.5, opacity: 1, visible: true, locked: false });

export const makeText = (p = {}) => ({
  ...base('text', '문구'),
  w: 0.8, text: '문구를 입력하세요', font: 'sans', weight: 700, fontSize: 72,
  color: '#201D32', align: 'center', lineHeight: 1.3, letterSpacing: -0.02, ...p,
});

export const makeShape = (p = {}) => ({
  ...base('shape', SHAPES[p.kind ?? 'rect']),
  kind: 'rect', w: 0.3, h: 0.3, fill: '#7254E8', radius: 0, ...p,
});

export const makeImage = (p = {}) => ({
  ...base('image', '이미지'),
  assetId: '', frame: 'canvas', w: 1, h: 1, fit: 'cover', zoom: 1, offX: 0, offY: 0, brightness: 0, radius: 0,
  rights: { kind: 'unset', source: '', note: '' }, ...p,
});

export const isFullImage = (l) => l.type === 'image' && l.frame === 'canvas';

/** 레이어의 네모 영역 (논리 px, 왼쪽 위 기준) */
export function boundsOf(l, ratio) {
  const { w: W, h: H } = RATIOS[ratio];
  if (isFullImage(l)) return { x: 0, y: 0, w: W, h: H };
  const w = l.w * W;
  const h = l.type === 'text' ? layoutText(l, W).height : l.h * W;
  return { x: l.x * W - w / 2, y: l.y * H - h / 2, w, h };
}

/** 프레임 안에서 이미지가 실제로 그려지는 네모 */
export function imageRect(l, asset, frame) {
  const pick = l.fit === 'cover' ? Math.max : Math.min;
  const s = pick(frame.w / asset.width, frame.h / asset.height) * l.zoom;
  const w = asset.width * s;
  const h = asset.height * s;
  return {
    x: frame.x + (frame.w - w) / 2 + (l.offX * Math.abs(w - frame.w)) / 2,
    y: frame.y + (frame.h - h) / 2 + (l.offY * Math.abs(h - frame.h)) / 2,
    w, h,
  };
}

/** 문구가 캔버스 밖으로 나간 방향 목록. 비어 있으면 정상. */
export function overflowOf(l, ratio) {
  if (l.type !== 'text' || !l.visible || !l.text.trim()) return [];
  const { w: W, h: H } = RATIOS[ratio];
  const b = boundsOf(l, ratio);
  const lay = layoutText(l, W);
  const used = Math.max(...lay.lines.map((x) => x.width));
  const free = b.w - used;
  const left = b.x + (l.align === 'left' ? 0 : l.align === 'right' ? free : free / 2);
  const sides = [];
  if (left < -1) sides.push('왼쪽');
  if (left + used > W + 1) sides.push('오른쪽');
  if (b.y < -1) sides.push('위');
  if (b.y + b.h > H + 1) sides.push('아래');
  return sides;
}

/** 위에 있는 레이어부터 찾는다. 잠그거나 숨긴 레이어는 건너뛴다. */
export function hitTest(doc, px, py) {
  for (let i = doc.layers.length - 1; i >= 0; i--) {
    const l = doc.layers[i];
    if (!l.visible || l.locked) continue;
    const b = boundsOf(l, doc.ratio);
    if (px >= b.x && px <= b.x + b.w && py >= b.y && py <= b.y + b.h) return l;
  }
  return null;
}
