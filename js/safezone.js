// SNS 안전영역(과제 5): 좌표 계산, 문구의 렌더링 경계, 이탈 판정, 편집 화면 표시.
// 가이드·경고는 DOM에만 있다. 출력 Canvas(renderer.js)에는 아무것도 그리지 않는다.
// 표시 ON/OFF는 화면 상태일 뿐 문서·템플릿·JSON·실행 취소 이력에 들어가지 않는다.
import { RATIOS, SAFE_MARGIN, SAFE_TOLERANCE } from './config.js';
import { boundsOf } from './layers.js';
import { change, changeLayer, selected, state } from './state.js';
import { layoutText } from './text.js';
import { $, toast } from './ui.js';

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

const EPS = 1e-6;

/**
 * 문구 1개의 최소 이동 보정량(출력 px) 또는 보정 불가 사유를 계산한다.
 * 정상이면 null, 불가면 { reason: 'locked' | 'tooLarge', ... }, 가능하면 { dx, dy }.
 */
export function planSafeFix(l, ratio) {
  const sides = safeSidesOf(l, ratio);
  if (!sides.length) return null;
  if (l.locked) return { reason: 'locked' };
  const z = safeZoneOf(ratio);
  const e = textExtentOf(l, ratio);
  const zoneW = z.right - z.left;
  const zoneH = z.bottom - z.top;
  if (e.right - e.left > zoneW + EPS || e.bottom - e.top > zoneH + EPS) {
    return { reason: 'tooLarge', zoneW, zoneH };
  }
  const dx = sides.includes('left') ? z.left - e.left : sides.includes('right') ? z.right - e.right : 0;
  const dy = sides.includes('top') ? z.top - e.top : sides.includes('bottom') ? z.bottom - e.bottom : 0;
  return { dx, dy };
}

/** 선택한 문구만 위치(x, y)를 최소 이동해 안전영역 안으로 넣는다. */
export function fixSelected() {
  const l = selected();
  if (!l || !state.doc) return;
  const plan = planSafeFix(l, state.doc.ratio);
  if (!plan) return;
  if (plan.reason === 'locked') {
    toast('잠긴 문구는 위치를 옮길 수 없습니다. 잠금을 해제한 뒤 보정해 주세요.', 'info');
    return;
  }
  if (plan.reason === 'tooLarge') {
    toast(`문구가 안전영역(${plan.zoneW}×${plan.zoneH}px)보다 커서 위치 이동만으로 들어갈 수 없습니다. 글자 크기나 영역 너비를 줄여 주세요.`, 'info');
    return;
  }
  const { w: W, h: H } = RATIOS[state.doc.ratio];
  changeLayer(l.id, {
    ...(plan.dx && { x: l.x + plan.dx / W }),
    ...(plan.dy && { y: l.y + plan.dy / H }),
  });
  toast('선택한 문구를 안전영역 안으로 옮겼습니다.', 'success');
}

/** 보정 가능한 위험 문구를 한 번의 실행 취소 단위로 일괄 보정한다. */
export function fixAll() {
  if (!state.doc) return;
  const { ratio } = state.doc;
  const { w: W, h: H } = RATIOS[ratio];
  const fixes = [];
  let lockedCount = 0;
  let tooLargeCount = 0;
  for (const l of state.doc.layers) {
    const plan = planSafeFix(l, ratio);
    if (!plan) continue;
    if (plan.reason === 'locked') lockedCount += 1;
    else if (plan.reason === 'tooLarge') tooLargeCount += 1;
    else fixes.push([l.id, plan.dx, plan.dy]);
  }
  if (fixes.length) {
    change((doc) => {
      for (const [id, dx, dy] of fixes) {
        const l = doc.layers.find((x) => x.id === id);
        if (!l) continue;
        if (dx) l.x += dx / W;
        if (dy) l.y += dy / H;
      }
    });
  }
  const unfixable = lockedCount + tooLargeCount;
  if (!fixes.length && !unfixable) {
    toast('모든 문구가 이미 안전영역 안에 있습니다.', 'info');
    return;
  }
  const reasons = [];
  if (tooLargeCount) reasons.push(`크기 초과 ${tooLargeCount}개(위치 이동만으로 불가, 글자 크기·영역 너비 축소 필요)`);
  if (lockedCount) reasons.push(`잠김 ${lockedCount}개`);
  if (!fixes.length) {
    toast(`보정할 수 없는 문구 ${unfixable}개만 있어 위치를 옮기지 않았습니다: ${reasons.join(', ')}`, 'info');
    return;
  }
  if (unfixable) {
    toast(`문구 ${fixes.length}개를 보정했습니다. 보정할 수 없는 문구 ${unfixable}개(${reasons.join(', ')})는 그대로 두었습니다.`, 'info');
    return;
  }
  toast(`위험 문구 ${fixes.length}개를 안전영역 안으로 옮겼습니다.`, 'success');
}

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
  const fixAllBtn = $('#safe-fix-all');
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
  fixAllBtn.disabled = risky.length === 0;
  const text = risky.length
    ? `안전영역을 벗어난 문구 ${risky.length}개`
    : '모든 문구가 안전영역 안에 있습니다';
  if (status.textContent !== text) status.textContent = text;

  const l = selected();
  const sides = l ? safeSidesOf(l, ratio) : [];
  warn.hidden = !sides.length;
  let msg = '';
  if (sides.length) {
    const plan = planSafeFix(l, ratio);
    const dirText = sides.map((s) => SIDE_WORDS[s]).join('·');
    if (plan?.reason === 'locked') {
      msg = `선택한 문구가 안전영역 ${dirText} 밖으로 나갔습니다. 잠겨 있어 위치를 옮길 수 없습니다.`;
    } else if (plan?.reason === 'tooLarge') {
      msg = `선택한 문구가 안전영역 ${dirText} 밖으로 나갔습니다. 크기가 안전영역(${plan.zoneW}×${plan.zoneH}px)보다 커서 위치 이동만으로 들어갈 수 없습니다. 글자 크기나 영역 너비를 줄여 주세요.`;
    } else {
      msg = `선택한 문구가 안전영역 ${dirText} 밖으로 나갔습니다. SNS 화면에서 가려질 수 있습니다.`;
    }
  }
  const p = $('p', warn);
  if (p.textContent !== msg) p.textContent = msg;
}

$('#safe-zone-toggle').addEventListener('click', () => setSafeZone(!shown));
$('#safe-fix').addEventListener('click', fixSelected);
$('#safe-fix-all').addEventListener('click', fixAll);
