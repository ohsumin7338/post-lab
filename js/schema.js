// 템플릿 데이터 검증. JSON 가져오기와 저장된 데이터 열기가 같은 규칙을 쓴다.
// 허용 목록에 없는 키·형식은 모두 거부한다.
import { FONTS, LIMITS, PATTERNS, RANGE, RATIOS, RIGHTS, SCHEMA_VERSION, SHAPES, WEIGHTS } from './config.js';
import { UserError } from './image.js';

const fail = (path, why) => { throw new UserError(`${path}: ${why}`); };
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
const DANGEROUS = new Set(['__proto__', 'constructor', 'prototype']);

/** 어느 깊이에든 위험한 키가 있거나 구조가 지나치게 깊으면 거부한다. */
export function rejectDangerous(v, path = '파일', depth = 0) {
  if (v === null || typeof v !== 'object') return;
  if (depth > 12) fail(path, '구조가 지나치게 깊습니다.');
  for (const k of Object.keys(v)) {
    if (DANGEROUS.has(k)) fail(path, `허용하지 않는 항목 이름입니다 (${k}).`);
    rejectDangerous(v[k], `${path}.${k}`, depth + 1);
  }
}

// ── 값 검사기: (값, 경로) → 검사된 값 ──────────────────────
const num = ([lo, hi]) => (v, p) => (typeof v === 'number' && Number.isFinite(v) && v >= lo && v <= hi
  ? v : fail(p, `${lo}~${hi} 사이의 숫자여야 합니다.`));
const str = (max, min = 0) => (v, p) => {
  if (typeof v !== 'string') fail(p, '글자(문자열)여야 합니다.');
  if (v.length > max) fail(p, `최대 ${max}자까지 쓸 수 있습니다.`);
  if (v.trim().length < min) fail(p, '비어 있습니다.');
  return v;
};
const bool = (v, p) => (typeof v === 'boolean' ? v : fail(p, 'true 또는 false여야 합니다.'));
const oneOf = (list) => (v, p) => (list.includes(v) ? v : fail(p, `다음 중 하나여야 합니다: ${list.join(', ')}`));
const color = (v, p) => (typeof v === 'string' && /^#[0-9a-f]{6}$/i.test(v) ? v.toUpperCase() : fail(p, '#RRGGBB 형식의 색상이어야 합니다.'));
const id = (v, p) => (typeof v === 'string' && UUID.test(v) ? v.toLowerCase() : fail(p, '고유 ID(UUID) 형식이 아닙니다.'));
const date = (v, p) => (typeof v === 'string' && v.length < 40 && !Number.isNaN(Date.parse(v)) ? new Date(v).toISOString() : fail(p, '날짜 형식이 아닙니다.'));
const link = (v, p) => (str(500)(v, p) === '' || /^https?:\/\/\S+$/i.test(v) ? v : fail(p, 'http:// 또는 https:// 로 시작하는 주소여야 합니다.'));

function object(spec) {
  return (v, p) => {
    if (v === null || typeof v !== 'object' || Array.isArray(v)) fail(p, '항목 묶음(객체)이어야 합니다.');
    for (const k of Object.keys(v)) if (!Object.hasOwn(spec, k)) fail(`${p}.${k}`, '알 수 없는 항목입니다.');
    const out = {};
    for (const k of Object.keys(spec)) {
      if (!Object.hasOwn(v, k)) fail(p, `필수 항목 '${k}'이(가) 빠졌습니다.`);
      out[k] = spec[k](v[k], `${p}.${k}`);
    }
    return out;
  };
}
const list = (item, max, min = 0) => (v, p) => {
  if (!Array.isArray(v)) fail(p, '목록(배열)이어야 합니다.');
  if (v.length < min) fail(p, '비어 있습니다.');
  if (v.length > max) fail(p, `최대 ${max}개까지 담을 수 있습니다.`);
  return v.map((x, i) => item(x, `${p}[${i}]`));
};

// ── 데이터 구조 ──────────────────────────────────────────
const common = {
  id, name: str(LIMITS.layerNameLength), x: num(RANGE.pos), y: num(RANGE.pos), w: num(RANGE.size),
  opacity: num(RANGE.opacity), visible: bool, locked: bool,
};
const LAYER = {
  text: object({
    ...common, type: oneOf(['text']), text: str(LIMITS.textLength), font: oneOf(Object.keys(FONTS)),
    weight: oneOf(Object.keys(WEIGHTS).map(Number)), fontSize: num(RANGE.fontSize), color,
    align: oneOf(['left', 'center', 'right']), lineHeight: num(RANGE.lineHeight), letterSpacing: num(RANGE.letterSpacing),
  }),
  shape: object({
    ...common, type: oneOf(['shape']), kind: oneOf(Object.keys(SHAPES)), h: num(RANGE.size), fill: color, radius: num(RANGE.radius),
  }),
  image: object({
    ...common, type: oneOf(['image']), assetId: id, frame: oneOf(['canvas', 'box']), h: num(RANGE.size),
    fit: oneOf(['cover', 'contain']), zoom: num(RANGE.zoom), offX: num(RANGE.off), offY: num(RANGE.off),
    brightness: num(RANGE.brightness), radius: num(RANGE.radius),
    rights: object({ kind: oneOf(Object.keys(RIGHTS)), source: link, note: str(LIMITS.noteLength) }),
  }),
};
const layer = (v, p) => {
  if (v === null || typeof v !== 'object' || !Object.hasOwn(v, 'type')) fail(p, "필수 항목 'type'이(가) 빠졌습니다.");
  return (Object.hasOwn(LAYER, v.type) ? LAYER[v.type] : fail(`${p}.type`, '알 수 없는 레이어 종류입니다.'))(v, p);
};
const background = object({
  type: oneOf(['solid', 'gradient']), color, color2: color, angle: num(RANGE.angle),
  pattern: oneOf(Object.keys(PATTERNS)), patternColor: color, patternOpacity: num(RANGE.opacity),
});
const docSpec = { ratio: oneOf(Object.keys(RATIOS)), background, layers: list(layer, LIMITS.layers) };

const unique = (items, p) => {
  const seen = new Set();
  for (const x of items) { if (seen.has(x.id)) fail(p, `같은 ID가 두 번 나옵니다 (${x.id}).`); seen.add(x.id); }
};

export function validateDoc(v, p = '문서') {
  const d = object(docSpec)(v, p);
  unique(d.layers, `${p}.layers`);
  return d;
}

/** asset 하나의 이미지 데이터 부분은 호출하는 쪽이 검사한다(JSON은 base64, DB는 바이트). */
export function validateTemplate(v, p, imageField) {
  const t = object({
    id, name: str(LIMITS.nameLength, 1), createdAt: date, updatedAt: date,
    schemaVersion: oneOf([SCHEMA_VERSION]), ...docSpec,
    assets: list(object({ id, mime: oneOf(['image/png', 'image/jpeg']), ...imageField }), LIMITS.layers),
  })(v, p);
  unique(t.layers, `${p}.layers`);
  unique(t.assets, `${p}.assets`);
  const have = new Set(t.assets.map((a) => a.id));
  t.layers.forEach((l, i) => {
    if (l.type === 'image' && !have.has(l.assetId)) fail(`${p}.layers[${i}].assetId`, '연결된 이미지 데이터가 파일에 없습니다.');
  });
  return t;
}

export const docOf = ({ ratio, background: bg, layers }) => structuredClone({ ratio, background: bg, layers });
