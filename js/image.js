// 이미지 불러오기: 용량 → 시그니처 → 구조·크기 → 디코딩 → 메타데이터 없는 재인코딩.
// 모든 단계가 끝난 뒤에만 asset을 돌려주므로, 실패하면 편집 상태는 그대로다.
import { LIMITS } from './config.js';
import { uuid } from './layers.js';

export class UserError extends Error {}

const mb = (n) => `${(n / 1024 / 1024).toFixed(1)}MB`;
const ascii = (b, at, n) => String.fromCharCode(...b.subarray(at, at + n));

/** 확장자나 MIME이 아니라 파일 내용으로 형식을 판단한다. */
export function sniff(b) {
  if (b.length > 8 && b[0] === 0x89 && ascii(b, 1, 3) === 'PNG' && b[4] === 13 && b[5] === 10 && b[6] === 26 && b[7] === 10) return 'PNG';
  if (b[0] === 0xff && b[1] === 0xd8 && b[2] === 0xff) return 'JPEG';
  if (ascii(b, 0, 4) === 'GIF8') return 'GIF';
  if (ascii(b, 0, 4) === 'RIFF' && ascii(b, 8, 4) === 'WEBP') return 'WEBP';
  if (ascii(b, 0, 5) === '%PDF-') return 'PDF';
  if (ascii(b, 0, 2) === 'BM') return 'BMP';
  if (ascii(b, 4, 4) === 'ftyp') return /avif|avis/.test(ascii(b, 8, 4)) ? 'AVIF' : /hei|mif|msf/.test(ascii(b, 8, 4)) ? 'HEIC' : 'MP4';
  if (/<svg[\s>]/i.test(ascii(b, 0, Math.min(1024, b.length)))) return 'SVG';
  return null;
}

const broken = (why) => new UserError(`파일이 손상되어 열 수 없습니다. (${why})`);

/** PNG 청크를 끝까지 따라가며 크기와 메타데이터 유무를 읽는다. */
function inspectPng(b) {
  const dv = new DataView(b.buffer, b.byteOffset, b.byteLength);
  let at = 8;
  let size = null;
  let metadata = false;
  let data = false;
  while (at + 12 <= b.length) {
    const len = dv.getUint32(at);
    const type = ascii(b, at + 4, 4);
    if (at + 12 + len > b.length) throw broken('PNG 데이터가 중간에 끊겼습니다');
    if (!size) {
      if (type !== 'IHDR' || len !== 13) throw broken('PNG 머리 정보가 올바르지 않습니다');
      size = { width: dv.getUint32(at + 8), height: dv.getUint32(at + 12) };
    }
    if (['eXIf', 'tEXt', 'iTXt', 'zTXt', 'tIME'].includes(type)) metadata = true;
    if (type === 'IDAT') data = true;
    if (type === 'IEND') {
      if (!data) throw broken('PNG에 그림 데이터가 없습니다');
      return { ...size, metadata: metadata || at + 12 < b.length };
    }
    at += 12 + len;
  }
  throw broken('PNG 데이터가 중간에 끊겼습니다');
}

/** JPEG 마커를 따라가며 크기와 메타데이터 유무를 읽는다. */
function inspectJpeg(b) {
  const dv = new DataView(b.buffer, b.byteOffset, b.byteLength);
  let at = 2;
  let size = null;
  let metadata = false;
  while (at + 4 <= b.length) {
    if (b[at] !== 0xff) throw broken('JPEG 구조가 올바르지 않습니다');
    const m = b[at + 1];
    if (m === 0xff) { at += 1; continue; }
    if (m === 0xd9) break;
    if ((m >= 0xd0 && m <= 0xd7) || m === 0x01) { at += 2; continue; }
    const len = dv.getUint16(at + 2);
    if (len < 2 || at + 2 + len > b.length) throw broken('JPEG 데이터가 중간에 끊겼습니다');
    if (m >= 0xc0 && m <= 0xcf && ![0xc4, 0xc8, 0xcc].includes(m)) {
      size = { height: dv.getUint16(at + 5), width: dv.getUint16(at + 7) };
    }
    if ((m >= 0xe1 && m <= 0xef && m !== 0xe2 && m !== 0xee) || m === 0xfe) metadata = true;
    if (m === 0xda) {
      if (!size) throw broken('JPEG 크기 정보가 없습니다');
      // 그림 데이터가 끝까지 있으면 EOI(FFD9) 마커가 있다.
      for (let i = b.length - 2; i > at; i--) if (b[i] === 0xff && b[i + 1] === 0xd9) return { ...size, metadata };
      throw broken('JPEG 데이터가 중간에 끊겼습니다');
    }
    at += 2 + len;
  }
  throw broken('JPEG 그림 데이터가 없습니다');
}

/** 디코딩하지 않고 할 수 있는 검사 전부. 실패하면 사용자에게 보여 줄 이유를 던진다. */
export function inspectImage(b) {
  if (!b.length) throw new UserError('빈 파일입니다. 다른 이미지를 선택해 주세요.');
  if (b.length > LIMITS.imageBytes) throw new UserError(`파일이 너무 큽니다. (${mb(b.length)}) 최대 ${mb(LIMITS.imageBytes)}까지 불러올 수 있습니다.`);
  const kind = sniff(b);
  if (kind !== 'PNG' && kind !== 'JPEG') {
    throw new UserError(`${kind ? `${kind} 파일은` : '이 파일은 이미지로 확인되지 않아'} 불러올 수 없습니다. PNG 또는 JPEG 파일을 선택해 주세요.`);
  }
  const info = kind === 'PNG' ? inspectPng(b) : inspectJpeg(b);
  const { width, height } = info;
  if (!width || !height) throw broken('이미지 크기가 0입니다');
  if (Math.max(width, height) > LIMITS.imageSide) {
    throw new UserError(`이미지가 너무 큽니다. (${width}×${height}px) 한 변은 최대 ${LIMITS.imageSide}px입니다.`);
  }
  if (width * height > LIMITS.imagePixels) {
    throw new UserError(`이미지 픽셀 수가 너무 많습니다. (${(width * height / 1e6).toFixed(1)}백만) 최대 ${LIMITS.imagePixels / 1e6}백만 픽셀입니다.`);
  }
  return { ...info, mime: kind === 'PNG' ? 'image/png' : 'image/jpeg' };
}

async function decode(blob, why = '그림 데이터를 해석할 수 없습니다') {
  try {
    return await createImageBitmap(blob, { imageOrientation: 'from-image' });
  } catch {
    throw broken(why);
  }
}

export const toBlob = (canvas, type, q) => new Promise((ok, no) => {
  canvas.toBlob((b) => (b ? ok(b) : no(new UserError('이미지를 파일로 만들지 못했습니다. 메모리가 부족할 수 있습니다.'))), type, q);
});

/** 검사를 통과한 바이트에서 asset을 만든다. 저장된 데이터를 되살릴 때도 쓴다. */
export async function assetFromClean({ id, mime, bytes }) {
  const bitmap = await decode(new Blob([bytes], { type: mime }));
  return { id, mime, bytes, width: bitmap.width, height: bitmap.height, bitmap };
}

/** 픽셀만 새 Canvas에 옮겨 다시 인코딩한다. EXIF·GPS·설명문은 따라오지 않는다. */
export async function reencode(bytes, mime, { id = uuid() } = {}) {
  const src = await decode(new Blob([bytes], { type: mime }));
  const k = Math.min(1, LIMITS.workShortSide / Math.min(src.width, src.height));
  const c = document.createElement('canvas');
  c.width = Math.max(1, Math.round(src.width * k));
  c.height = Math.max(1, Math.round(src.height * k));
  const x = c.getContext('2d');
  x.imageSmoothingQuality = 'high';
  x.drawImage(src, 0, 0, c.width, c.height);
  src.close();
  const out = await toBlob(c, mime, 0.92);
  return assetFromClean({ id, mime, bytes: new Uint8Array(await out.arrayBuffer()) });
}

/** 사용자가 고른 파일 → asset */
export async function loadImageFile(file) {
  if (file.size > LIMITS.imageBytes) {
    throw new UserError(`파일이 너무 큽니다. (${mb(file.size)}) 최대 ${mb(LIMITS.imageBytes)}까지 불러올 수 있습니다.`);
  }
  let bytes;
  try { bytes = new Uint8Array(await file.arrayBuffer()); } catch { throw new UserError('파일을 읽지 못했습니다. 파일이 옮겨졌거나 열 수 없는 상태입니다.'); }
  const { mime } = inspectImage(bytes);
  return reencode(bytes, mime);
}
