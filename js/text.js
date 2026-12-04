// 글꼴 로딩과 줄바꿈. 화면·다운로드·경계 계산이 모두 layoutText 하나를 쓴다.
import { FONTS } from './config.js';

const measureCtx = document.createElement('canvas').getContext('2d');
const graphemes = typeof Intl !== 'undefined' && Intl.Segmenter
  ? new Intl.Segmenter('ko', { granularity: 'grapheme' })
  : null;

/** 사용자가 한 글자로 느끼는 단위로 나눈다. 👨‍👩‍👧‍👦 같은 복합 이모지가 쪼개지지 않는다. */
export function splitGraphemes(s) {
  return graphemes ? Array.from(graphemes.segment(s), (g) => g.segment) : Array.from(s);
}

export const fontString = (l) => `${l.weight} ${l.fontSize}px ${FONTS[l.font].stack}`;

/** 문서에 쓰인 글자를 실제로 그릴 글꼴 조각까지 모두 내려받는다. */
export async function ensureFonts(layers) {
  const jobs = layers
    .filter((l) => l.type === 'text' && l.text)
    .map((l) => document.fonts.load(`${l.weight} 40px ${FONTS[l.font].stack}`, l.text));
  await Promise.all(jobs);
}

/** 지금 바로 정확한 너비를 잴 수 있는지 */
export function fontsReady(layers) {
  return layers.every((l) => l.type !== 'text' || !l.text
    || document.fonts.check(`${l.weight} 40px ${FONTS[l.font].stack}`, l.text));
}

export function applyTextStyle(ctx, l) {
  ctx.font = fontString(l);
  if ('letterSpacing' in ctx) ctx.letterSpacing = `${(l.letterSpacing * l.fontSize).toFixed(3)}px`;
  ctx.textBaseline = 'alphabetic';
  ctx.textAlign = 'left';
  ctx.direction = 'ltr';
}

// 이어 붙여야 자연스러운 글자들
const WORDISH = /^[\p{Script=Latin}\p{Script=Cyrillic}\p{Script=Greek}\p{N}\p{M}'’_@#&%$+\-/.:]+$/u;
const CLOSING = /^[.,!?:;…·)\]}>»”’」』】〉》、。，！？%~]+$/u;
const OPENING = /^[([{<«“‘「『【〈《]+$/u;

/**
 * 띄어쓰기 없는 덩어리를 '잘려도 되는 조각'으로 나눈다.
 * 영문 단어와 숫자는 한 조각, 한글은 글자마다 한 조각이다.
 * 닫는 문장부호는 앞 조각에, 여는 괄호는 뒤 조각에 붙인다.
 */
function breakable(token) {
  const out = [];
  let prev = '';
  for (const g of splitGraphemes(token)) {
    const glue = prev && ((WORDISH.test(prev) && WORDISH.test(g)) || CLOSING.test(g) || OPENING.test(prev));
    if (glue) out[out.length - 1] += g; else out.push(g);
    prev = g;
  }
  return out;
}

/**
 * 한 문단(줄바꿈 문자 없음)을 폭에 맞춰 나눈다.
 * 1순위: 띄어쓰기에서 나눈다 → 영문 단어가 중간에 잘리지 않는다.
 * 2순위: 덩어리 하나가 폭보다 길면 breakable 조각에서 나눈다 → 공백 없는 긴 한글.
 * 3순위: 조각 하나도 폭보다 길면 글자 단위로 나눈다 → 아주 긴 영문 주소.
 */
function wrapParagraph(par, maxW, width) {
  if (!par) return [''];
  const lines = [];
  let line = '';
  for (const tok of par.match(/\s+|\S+/g)) {
    if (/^\s/.test(tok)) { line += tok; continue; }
    if (width(line + tok) <= maxW) { line += tok; continue; }
    if (line.trim()) { lines.push(line.trimEnd()); line = ''; }
    if (width(line + tok) <= maxW) { line += tok; continue; }
    for (const part of breakable(tok)) {
      for (const g of width(part) > maxW ? splitGraphemes(part) : [part]) {
        if (line && width(line + g) > maxW) { lines.push(line); line = g; } else line += g;
      }
    }
  }
  lines.push(line);
  return lines;
}

/** 이 컴퓨터의 이모지 글꼴에 국기 그림이 없으면(Windows 기본 글꼴) true */
let noFlags = null;
export function flagsShownAsLetters(text) {
  if (!/\p{Regional_Indicator}{2}/u.test(text)) return false;
  if (noFlags === null) {
    const c = document.createElement('canvas');
    c.width = c.height = 40;
    const x = c.getContext('2d', { willReadFrequently: true });
    x.font = `30px ${FONTS.sans.stack}`;
    x.fillText('🇰🇷', 0, 30);
    const d = x.getImageData(0, 0, 40, 40).data;
    noFlags = true;
    for (let i = 0; i < d.length; i += 4) if (d[i + 3] > 200 && Math.abs(d[i] - d[i + 2]) > 60) noFlags = false;
  }
  return noFlags;
}

const cache = new Map();

/** @returns {{lines:{text:string,width:number}[], lineH:number, height:number, boxW:number}} 논리 px */
export function layoutText(l, canvasW) {
  const boxW = l.w * canvasW;
  const font = fontString(l);
  const ready = document.fonts.check(`${l.weight} 40px ${FONTS[l.font].stack}`, l.text || 'A');
  const key = JSON.stringify([ready, font, boxW, l.lineHeight, l.letterSpacing, l.text]);
  const hit = cache.get(key);
  if (hit) return hit;

  applyTextStyle(measureCtx, l);
  const ls = 'letterSpacing' in measureCtx ? l.letterSpacing * l.fontSize : 0;
  const width = (s) => (s ? Math.max(0, measureCtx.measureText(s.trimEnd()).width - ls) : 0);
  const lines = l.text.replace(/\r\n?/g, '\n').split('\n')
    .flatMap((p) => wrapParagraph(p, boxW + 0.01, width))
    .map((text) => ({ text, width: width(text) }));
  const lineH = l.fontSize * l.lineHeight;
  const out = { lines, lineH, height: lines.length * lineH, boxW };

  if (cache.size > 300) cache.clear();
  if (ready) cache.set(key, out);
  return out;
}
