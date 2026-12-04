// 미리보기·다운로드·썸네일이 모두 이 파일의 renderDoc 하나로 그려진다.
import { RATIOS } from './config.js';
import { applyTextStyle, layoutText } from './text.js';
import { boundsOf, imageRect } from './layers.js';

function drawBackground(ctx, bg, W, H) {
  if (bg.type === 'gradient') {
    const a = ((bg.angle - 90) * Math.PI) / 180;
    const r = (Math.abs(W * Math.cos(a)) + Math.abs(H * Math.sin(a))) / 2;
    const dx = Math.cos(a) * r;
    const dy = Math.sin(a) * r;
    const g = ctx.createLinearGradient(W / 2 - dx, H / 2 - dy, W / 2 + dx, H / 2 + dy);
    g.addColorStop(0, bg.color);
    g.addColorStop(1, bg.color2);
    ctx.fillStyle = g;
  } else ctx.fillStyle = bg.color;
  ctx.fillRect(0, 0, W, H);

  if (bg.pattern === 'none' || bg.patternOpacity === 0) return;
  ctx.save();
  ctx.globalAlpha = bg.patternOpacity;
  ctx.fillStyle = ctx.strokeStyle = bg.patternColor;
  ctx.lineWidth = 2;
  ctx.beginPath();
  if (bg.pattern === 'dots') {
    for (let y = 27; y < H; y += 54) for (let x = 27; x < W; x += 54) { ctx.moveTo(x + 4, y); ctx.arc(x, y, 4, 0, 7); }
    ctx.fill();
  } else if (bg.pattern === 'grid') {
    for (let x = 90; x < W; x += 90) { ctx.moveTo(x, 0); ctx.lineTo(x, H); }
    for (let y = 90; y < H; y += 90) { ctx.moveTo(0, y); ctx.lineTo(W, y); }
    ctx.stroke();
  } else {
    for (let x = -H; x < W; x += 36) { ctx.moveTo(x, H); ctx.lineTo(x + H, 0); }
    ctx.stroke();
  }
  ctx.restore();
}

function shapePath(l, b) {
  const p = new Path2D();
  const cx = b.x + b.w / 2;
  const cy = b.y + b.h / 2;
  switch (l.kind) {
    case 'ellipse': p.ellipse(cx, cy, b.w / 2, b.h / 2, 0, 0, Math.PI * 2); break;
    case 'ring':
      p.ellipse(cx, cy, b.w / 2, b.h / 2, 0, 0, Math.PI * 2);
      p.closePath();
      p.ellipse(cx, cy, b.w * 0.34, b.h * 0.34, 0, 0, Math.PI * 2);
      break;
    case 'half': p.ellipse(cx, b.y + b.h, b.w / 2, b.h, 0, Math.PI, Math.PI * 2); p.closePath(); break;
    case 'quarter': p.moveTo(b.x, b.y + b.h); p.ellipse(b.x, b.y + b.h, b.w, b.h, 0, -Math.PI / 2, 0); p.closePath(); break;
    case 'triangle': p.moveTo(cx, b.y); p.lineTo(b.x + b.w, b.y + b.h); p.lineTo(b.x, b.y + b.h); p.closePath(); break;
    case 'burst':
      for (let i = 0; i < 24; i++) {
        const r = i % 2 ? 0.39 : 0.5;
        const a = (i / 24) * Math.PI * 2 - Math.PI / 2;
        p[i ? 'lineTo' : 'moveTo'](cx + Math.cos(a) * b.w * r, cy + Math.sin(a) * b.h * r);
      }
      p.closePath();
      break;
    default: p.roundRect(b.x, b.y, b.w, b.h, l.radius * Math.min(b.w, b.h));
  }
  return p;
}

function drawShape(ctx, l, b) {
  ctx.fillStyle = l.fill;
  ctx.fill(shapePath(l, b), 'evenodd');
}

/** 밝기는 이미지의 불투명한 픽셀에만 입힌다(투명 PNG의 빈 곳은 그대로 둔다). */
function brightened(asset, brightness) {
  const c = document.createElement('canvas');
  c.width = asset.width;
  c.height = asset.height;
  const x = c.getContext('2d');
  x.drawImage(asset.bitmap, 0, 0);
  x.globalCompositeOperation = 'source-atop';
  x.globalAlpha = Math.abs(brightness);
  x.fillStyle = brightness < 0 ? '#000' : '#fff';
  x.fillRect(0, 0, c.width, c.height);
  return c;
}
const brightCache = new WeakMap();
function sourceFor(asset, brightness) {
  if (!brightness) return asset.bitmap;
  const hit = brightCache.get(asset);
  if (hit?.brightness === brightness) return hit.canvas;
  const canvas = brightened(asset, brightness);
  brightCache.set(asset, { brightness, canvas });
  return canvas;
}

function drawImageLayer(ctx, l, b, assets) {
  const asset = assets.get(l.assetId);
  if (!asset) throw new Error(`이미지 데이터를 찾을 수 없습니다: ${l.name}`);
  const r = imageRect(l, asset, b);
  const clip = new Path2D();
  clip.roundRect(b.x, b.y, b.w, b.h, l.frame === 'canvas' ? 0 : l.radius * Math.min(b.w, b.h));
  ctx.clip(clip);
  ctx.imageSmoothingEnabled = true;
  ctx.imageSmoothingQuality = 'high';
  ctx.drawImage(sourceFor(asset, l.brightness), r.x, r.y, r.w, r.h);
}

function drawText(ctx, l, b, W) {
  const lay = layoutText(l, W);
  applyTextStyle(ctx, l);
  ctx.fillStyle = l.color;
  const baseline = lay.lineH / 2 + l.fontSize * 0.36;
  lay.lines.forEach((line, i) => {
    const free = b.w - line.width;
    const dx = l.align === 'left' ? 0 : l.align === 'right' ? free : free / 2;
    ctx.fillText(line.text, b.x + dx, b.y + i * lay.lineH + baseline);
  });
}

/** 문서를 논리 좌표로 그린다. 선택 표시 같은 편집 UI는 여기서 그리지 않는다. */
export function renderDoc(ctx, doc, assets) {
  const { w: W, h: H } = RATIOS[doc.ratio];
  ctx.clearRect(0, 0, W, H);
  drawBackground(ctx, doc.background, W, H);
  for (const l of doc.layers) {
    if (!l.visible || l.opacity === 0) continue;
    const b = boundsOf(l, doc.ratio);
    ctx.save();
    ctx.globalAlpha = l.opacity;
    if (l.type === 'text') drawText(ctx, l, b, W);
    else if (l.type === 'shape') drawShape(ctx, l, b);
    else drawImageLayer(ctx, l, b, assets);
    ctx.restore();
  }
}

/** 출력 크기 그대로의 새 Canvas */
export function renderFull(doc, assets) {
  const c = document.createElement('canvas');
  c.width = RATIOS[doc.ratio].w;
  c.height = RATIOS[doc.ratio].h;
  renderDoc(c.getContext('2d'), doc, assets);
  return c;
}

export function renderThumb(doc, assets, width = 320) {
  const full = renderFull(doc, assets);
  const c = document.createElement('canvas');
  c.width = width;
  c.height = Math.round((width * full.height) / full.width);
  const x = c.getContext('2d');
  x.imageSmoothingQuality = 'high';
  x.drawImage(full, 0, 0, c.width, c.height);
  return c;
}
