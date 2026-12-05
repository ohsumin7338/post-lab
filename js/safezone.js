// SNS 안전영역(과제 5): 좌표 계산, 문구의 렌더링 경계, 이탈 판정, 편집 화면 표시.
// 가이드·경고는 DOM에만 있다. 출력 Canvas(renderer.js)에는 아무것도 그리지 않는다.
// 표시 ON/OFF는 화면 상태일 뿐 문서·템플릿·JSON·실행 취소 이력에 들어가지 않는다.
import { RATIOS, SAFE_MARGIN, SAFE_TOLERANCE } from './config.js';
import { boundsOf } from './layers.js';
import { selected, state } from './state.js';
import { layoutText } from './text.js';
import { $ } from './ui.js';

/** 비율별 안전영역(출력 px 정수) */
export function safeZoneOf(ratio) {
  const { w: W, h: H } = RATIOS[ratio];
  const m = SAFE_MARGIN[ratio];
  const mx = Math.round(W * m.x);
  const my = Math.round(H * m.y);
  return { left: mx, top: my, right: W - mx, bottom: H - my };
}

/** 검사 대상: 보이는 문구 중 내용이 공백뿐이 아닌 것 */
export const isChecked = (l) => l.type === 'text' && l.visible && Boolean(l.text.trim());

/** 문구가 실제로 그려지는 줄 배치 경계(출력 px). renderer.js drawText와 같은 계산이다. */
export function textExtentOf(l, ratio) {
  const { w: W } = RATIOS[ratio];
  const b = boundsOf(l, ratio);
  const lay = layoutText(l, W);
  let left = Infinity;
  let right = -Infinity;
  for (const line of lay.lines) {
    const free = b.w - line.width;
    const dx = l.align === 'left' ? 0 : l.align === 'right' ? free : free / 2;
    left = Math.min(left, b.x + dx);
    right = Math.max(right, b.x + dx + line.width);
  }
  if (!lay.lines.length) { left = b.x; right = b.x; }
  return { left, top: b.y, right, bottom: b.y + lay.height };
}

/** 안전영역을 벗어난 방향 키 목록(top·bottom·left·right). 비어 있으면 정상. */
export function safeSidesOf(l, ratio) {
  if (!isChecked(l)) return [];
  const z = safeZoneOf(ratio);
  const e = textExtentOf(l, ratio);
  const t = SAFE_TOLERANCE;
  const sides = [];
  if (e.top < z.top - t) sides.push('top');
  if (e.bottom > z.bottom + t) sides.push('bottom');
  if (e.left < z.left - t) sides.push('left');
  if (e.right > z.right + t) sides.push('right');
  return sides;
}

export const SIDE_WORDS = { top: '상단', bottom: '하단', left: '좌측', right: '우측' };

export const riskyLayers = (doc) => doc.layers.filter((l) => safeSidesOf(l, doc.ratio).length);

// ── 화면 표시 ────────────────────────────────────────────
let shown = false; // 처음은 OFF
export const isSafeZoneOn = () => shown;

export function setSafeZone(on) {
  shown = Boolean(on);
  syncSafeZone();
}

/** 문서·선택·비율이 바뀔 때마다 호출한다(main.js paint). */
export function syncSafeZone() {
  const toggle = $('#safe-zone-toggle');
  const guide = $('#safe-zone');
  const bar = $('#safe-bar');
  const status = $('#safe-zone-status');
  const warn = $('#safe-zone-warn');
  toggle.setAttribute('aria-pressed', String(shown));
  guide.hidden = !shown;
  bar.hidden = !shown;
  if (!shown || !state.doc) { warn.hidden = true; return; }

  const { ratio } = state.doc;
  const { w: W, h: H } = RATIOS[ratio];
  const z = safeZoneOf(ratio);
  for (const k of ['left', 'top', 'right', 'bottom']) guide.dataset[k] = String(z[k]);
  // 퍼센트로 두면 확대·축소와 무관하게 #canvas 표시 영역에 비례한다.
  Object.assign(guide.style, {
    left: `${(z.left / W) * 100}%`, top: `${(z.top / H) * 100}%`,
    width: `${((z.right - z.left) / W) * 100}%`, height: `${((z.bottom - z.top) / H) * 100}%`,
  });

  const risky = riskyLayers(state.doc);
  status.dataset.risky = String(risky.length);
  status.classList.toggle('bad', risky.length > 0);
  const text = risky.length
    ? `안전영역을 벗어난 문구 ${risky.length}개`
    : '모든 문구가 안전영역 안에 있습니다';
  if (status.textContent !== text) status.textContent = text;

  const l = selected();
  const sides = l ? safeSidesOf(l, ratio) : [];
  warn.hidden = !sides.length;
  const msg = sides.length
    ? `선택한 문구가 안전영역 ${sides.map((s) => SIDE_WORDS[s]).join('·')} 밖으로 나갔습니다. SNS 화면에서 가려질 수 있습니다.`
    : '';
  const p = $('p', warn);
  if (p.textContent !== msg) p.textContent = msg;
}

$('#safe-zone-toggle').addEventListener('click', () => setSafeZone(!shown));
