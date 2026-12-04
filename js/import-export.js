// PNG 내보내기, 템플릿 JSON 내보내기·가져오기
import { JSON_FORMAT, LIMITS, RATIOS, SCHEMA_VERSION } from './config.js';
import { UserError, assetFromClean, inspectImage, reencode, toBlob } from './image.js';
import { uuid } from './layers.js';
import { renderFull, renderThumb } from './renderer.js';
import { docOf, rejectDangerous, validateTemplate } from './schema.js';
import { ensureFonts } from './text.js';

// ── 파일로 내려받기 ───────────────────────────────────────
export function download(blob, filename) {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = filename;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 60_000);
}
export const safeName = (s) => s.replace(/[\\/:*?"<>|\u0000-\u001f]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 60) || 'post-lab';

/** 글꼴까지 준비된 뒤 출력 크기로 새로 그려 PNG로 만들고, 만든 파일의 크기를 다시 확인한다. */
export async function buildPng(doc, assets) {
  await ensureFonts(doc.layers);
  const canvas = renderFull(doc, assets);
  const blob = await toBlob(canvas, 'image/png');
  const { w, h } = RATIOS[doc.ratio];
  const info = inspectImage(new Uint8Array(await blob.arrayBuffer()));
  if (info.width !== w || info.height !== h) throw new UserError('만들어진 파일의 크기가 예상과 달라 저장을 멈췄습니다.');
  return { blob, width: w, height: h };
}

const fromBase64 = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0));

// ── 템플릿 레코드 ─────────────────────────────────────────
export async function makeThumbnail(doc, assets) {
  await ensureFonts(doc.layers);
  // toBlob은 브라우저가 한가해질 때까지 미뤄져 저장이 몇 초씩 늦어질 수 있다. 작은 썸네일은 바로 인코딩한다.
  return fromBase64(renderThumb(doc, assets).toDataURL('image/jpeg', 0.85).split(',')[1]);
}

export async function makeRecord({ id = uuid(), name, createdAt, doc, assets }) {
  const now = new Date().toISOString();
  const used = new Set(doc.layers.filter((l) => l.type === 'image').map((l) => l.assetId));
  return {
    id, name, createdAt: createdAt ?? now, updatedAt: now, schemaVersion: SCHEMA_VERSION,
    ...structuredClone(doc),
    assets: [...used].map((a) => { const { id: aid, mime, bytes } = assets.get(a); return { id: aid, mime, bytes }; }),
    thumbnail: await makeThumbnail(doc, assets),
  };
}

const bytesField = (v, p) => { if (!(v instanceof Uint8Array)) throw new UserError(`${p}: 이미지 데이터가 없습니다.`); return v; };

/** 저장된 레코드를 편집할 수 있는 문서로 되돌린다. 모두 성공해야 결과가 나온다. */
export async function openRecord({ thumbnail, ...record }) {
  const t = validateTemplate(record, '템플릿', { bytes: bytesField });
  const assets = await Promise.all(t.assets.map(assetFromClean));
  return { doc: docOf(t), assets, name: t.name, templateId: t.id };
}

// ── JSON 내보내기 ────────────────────────────────────────
function toBase64(bytes) {
  let s = '';
  for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  return btoa(s);
}

export function templatesToJson(records) {
  const blob = new Blob([JSON.stringify({
    format: JSON_FORMAT,
    schemaVersion: SCHEMA_VERSION,
    exportedAt: new Date().toISOString(),
    templates: records.map(({ thumbnail, assets, ...t }) => ({
      ...t, assets: assets.map(({ id, mime, bytes }) => ({ id, mime, data: `data:${mime};base64,${toBase64(bytes)}` })),
    })),
  }, null, 1)], { type: 'application/json' });
  if (blob.size > LIMITS.jsonBytes) {
    throw new UserError(`파일이 ${Math.round(blob.size / 1048576)}MB로 너무 커서 다시 가져올 수 없습니다. 템플릿을 하나씩 내보내 주세요.`);
  }
  return blob;
}

// ── JSON 가져오기 ────────────────────────────────────────
const dataField = (v, p) => {
  const m = typeof v === 'string' && /^data:(image\/(?:png|jpeg));base64,([A-Za-z0-9+/]+={0,2})$/.exec(v);
  if (!m) throw new UserError(`${p}: 파일 안에 담긴 PNG·JPEG 데이터만 허용합니다. 외부 이미지 주소는 쓸 수 없습니다.`);
  return { mime: m[1], base64: m[2] };
};

function syntaxHint(text, err) {
  const at = /position (\d+)/.exec(err.message)?.[1];
  if (at === undefined) return '파일 끝부분이 잘렸거나 괄호·쉼표가 맞지 않습니다.';
  return `${text.slice(0, +at).split('\n').length}번째 줄 근처의 괄호·쉼표·따옴표를 확인해 주세요.`;
}

/**
 * 파일을 끝까지 검증해 저장할 레코드를 만든다. 이 함수는 저장소를 건드리지 않는다.
 * 순서: 용량 → JSON 구문 → 스키마 → 필수 항목·값 범위 → 이미지 → (호출한 쪽에서) 한 번에 저장
 */
export async function readTemplatesJson(file) {
  if (file.size > LIMITS.jsonBytes) throw new UserError(`JSON 파일이 너무 큽니다. 최대 ${LIMITS.jsonBytes / 1048576}MB입니다.`);
  let text;
  try { text = new TextDecoder('utf-8', { fatal: true }).decode(await file.arrayBuffer()); } catch { throw new UserError('텍스트로 읽을 수 없는 파일입니다. POST LAB에서 내보낸 JSON 파일인지 확인해 주세요.'); }
  if (!text.trim()) throw new UserError('빈 파일입니다.');

  let raw;
  try { raw = JSON.parse(text); } catch (e) { throw new UserError(`JSON 문법 오류입니다. ${syntaxHint(text, e)}`); }

  rejectDangerous(raw);
  if (raw === null || typeof raw !== 'object' || raw.format !== JSON_FORMAT) throw new UserError('POST LAB 템플릿 파일이 아닙니다. (format 항목이 없거나 다릅니다)');
  if (raw.schemaVersion !== SCHEMA_VERSION) throw new UserError(`지원하지 않는 스키마 버전입니다. (파일: ${String(raw.schemaVersion).slice(0, 20)}, 지원: ${SCHEMA_VERSION})`);
  const extra = Object.keys(raw).find((k) => !['format', 'schemaVersion', 'exportedAt', 'templates'].includes(k));
  if (extra) throw new UserError(`파일.${extra.slice(0, 40)}: 알 수 없는 항목입니다.`);
  if (!Array.isArray(raw.templates)) throw new UserError("필수 항목 'templates'가 빠졌습니다.");
  if (!raw.templates.length) throw new UserError('파일에 템플릿이 하나도 없습니다.');
  if (raw.templates.length > LIMITS.jsonTemplates) throw new UserError(`한 번에 최대 ${LIMITS.jsonTemplates}개까지 가져올 수 있습니다.`);

  const checked = raw.templates.map((t, i) => validateTemplate(t, `templates[${i}]`, { data: dataField }));
  const seen = new Set();
  for (const t of checked) {
    if (seen.has(t.id)) throw new UserError(`파일 안에 같은 ID의 템플릿이 두 개 있습니다. (${t.name})`);
    seen.add(t.id);
  }

  const records = [];
  for (const [i, t] of checked.entries()) {
    const assets = new Map();
    for (const [j, a] of t.assets.entries()) {
      const p = `templates[${i}].assets[${j}]`;
      try {
        const bytes = fromBase64(a.data.base64);
        const info = inspectImage(bytes);
        if (info.mime !== a.mime || a.data.mime !== a.mime) throw new UserError('적힌 형식과 실제 이미지 형식이 다릅니다.');
        // 위치 정보 같은 메타데이터가 있으면 픽셀만 남겨 다시 만든다.
        assets.set(a.id, info.metadata ? await reencode(bytes, a.mime, { id: a.id }) : await assetFromClean({ id: a.id, mime: a.mime, bytes }));
      } catch (e) {
        throw new UserError(`${p}: ${e instanceof UserError ? e.message : '이미지 데이터를 읽을 수 없습니다.'}`);
      }
    }
    const doc = docOf(t);
    const record = await makeRecord({ id: t.id, name: t.name, createdAt: t.createdAt, doc, assets });
    records.push({ ...record, updatedAt: t.updatedAt });
    assets.forEach((a) => a.bitmap.close());
  }
  return records;
}

export const asCopies = (records, ids) => records.map((r) => (ids.has(r.id) ? { ...r, id: uuid() } : r));
