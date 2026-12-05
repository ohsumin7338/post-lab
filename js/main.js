// 조립: 상태 변경 → 화면 갱신, 상단 메뉴, 파일 입력, 단축키, 자동 보관
import { LIMITS, RATIOS } from './config.js';
import { history } from './history.js';
import { asCopies, buildPng, download, makeRecord, openRecord, readTemplatesJson, safeName, templatesToJson } from './import-export.js';
import { UserError, assetFromClean, loadImageFile } from './image.js';
import { isFullImage, makeImage, overflowOf } from './layers.js';
import { addTitle, openPanel, renderTemplateList, syncLeft } from './panels.js';
import { addLayer, duplicateSelected, nudge, removeSelected, syncProps } from './properties.js';
import { validateDoc } from './schema.js';
import { cancelDrag, drawOverlay, drawPreview, isDragging, layoutStage, setZoom, stepZoom } from './stage.js';
import { change, changeLayer, forgetTemplate, isDirty, markSaved, openDocument, redo, rename, select, selected, sigOf, state, subscribe, undo } from './state.js';
import { syncSafeZone } from './safezone.js';
import { store } from './storage.js';
import { blankDoc, buildDesign } from './templates.js';
import { ensureFonts, fontsReady } from './text.js';
import { $, CANCEL, dialog, h, toast, working } from './ui.js';

const explain = (e) => {
  if (e instanceof UserError) return e.message;
  console.error(e);
  return '예상하지 못한 오류가 생겼습니다. 작업 내용은 그대로 남아 있습니다.';
};
/** 같은 작업이 겹쳐 실행되지 않게 막는다(저장·다운로드 연타 방지). */
const busy = new Set();
const once = (key, fn) => async (...args) => {
  if (busy.has(key)) return;
  busy.add(key);
  try { await fn(...args); } catch (e) { toast(explain(e), 'error'); } finally { busy.delete(key); }
};

// ── 화면 갱신 ────────────────────────────────────────────
let frame = 0;
let force = false;
function paint() {
  frame = 0;
  drawPreview();
  drawOverlay();
  syncProps(actions, force);
  syncLeft(force);
  syncTop();
  syncSafeZone();
  force = false;
}
function refresh(why) {
  force ||= why === 'restore';
  frame ||= requestAnimationFrame(paint);
  if (why !== 'select') {
    if (!fontsReady(state.doc.layers)) ensureFonts(state.doc.layers).then(() => { frame ||= requestAnimationFrame(paint); }, () => {});
    keepDraft();
  }
}

function syncTop() {
  const name = $('#project-name');
  if (document.activeElement !== name) name.value = state.session.name;
  const dirty = isDirty();
  const label = $('#save-state');
  const text = dirty ? '저장 안 된 변경 있음' : state.session.templateId ? '템플릿에 저장됨' : '';
  if (label.textContent !== text) label.textContent = text;
  label.classList.toggle('dirty', dirty);
  $('#undo').disabled = !history.canUndo;
  $('#redo').disabled = !history.canRedo;
  document.querySelectorAll('#ratios button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.ratio === state.doc.ratio)));
  const { w, h: H } = RATIOS[state.doc.ratio];
  $('#size-label').textContent = `출력 크기 ${w}×${H}px`;
}

// ── 편집 중인 작업 자동 보관 ──────────────────────────────
let draftTimer = 0;
let draftPending = false;
let draftBroken = false;
function keepDraft() {
  draftPending = true;
  clearTimeout(draftTimer);
  draftTimer = setTimeout(saveDraft, 500);
}
async function saveDraft() {
  const { doc, session } = state;
  const used = new Set(doc.layers.map((l) => l.assetId));
  try {
    await store.saveDraft({ doc, session }, [...state.assets.values()].filter((a) => used.has(a.id)));
    if (doc === state.doc) draftPending = false;
    draftBroken = false;
  } catch (e) {
    if (!draftBroken) toast(`편집 중인 작업을 자동 보관하지 못했습니다. ${explain(e)} 페이지를 닫기 전에 PNG나 JSON으로 저장해 주세요.`, 'error');
    draftBroken = true;
  }
}
addEventListener('beforeunload', (e) => { if (draftPending && isDirty()) e.preventDefault(); });
document.addEventListener('visibilitychange', () => { if (document.hidden && draftPending) { clearTimeout(draftTimer); saveDraft(); } });

// ── 작업 교체 확인 ───────────────────────────────────────
async function mayReplace(what) {
  if (!isDirty()) return true;
  return (await dialog({
    title: '저장하지 않은 변경이 있습니다',
    body: `‘${state.session.name}’의 변경 내용이 템플릿에 저장되지 않았습니다. ${what} 열면 지금 화면이 바뀝니다. 실행 취소로 되돌릴 수는 있습니다.`,
    actions: [CANCEL, { label: '저장하지 않고 열기', value: 'go', kind: 'danger' }],
  })) === 'go';
}

// ── 이미지 ───────────────────────────────────────────────
function showInlineError(id, message) {
  const el = $(id);
  if (!el) return;
  el.hidden = !message;
  el.textContent = message ?? '';
}
async function addImage(file) {
  try {
    const asset = await working('이미지를 불러오는 중입니다', loadImageFile(file));
    const hasFull = state.doc.layers.some(isFullImage);
    const k = Math.min(0.6 / asset.width, 0.6 / asset.height);
    const layer = makeImage({
      name: file.name.replace(/\.[^.]*$/, '').slice(0, LIMITS.layerNameLength) || '이미지', assetId: asset.id,
      ...(hasFull && { frame: 'box', w: asset.width * k, h: asset.height * k }),
    });
    state.assets.set(asset.id, asset);
    // 첫 이미지는 맨 아래에 꽉 차게 깔고, 그다음부터는 맨 앞에 놓는다.
    if (!addLayer(layer, hasFull ? undefined : 0)) { state.assets.delete(asset.id); return; }
    showInlineError('#image-error', null);
    toast(`이미지를 불러왔습니다. (${asset.width}×${asset.height}px)`, 'success');
  } catch (e) { imageRejected(file, e); }
}
function imageRejected(file, e) {
  const message = `‘${file.name}’을(를) 불러오지 못했습니다. ${explain(e)}`;
  openPanel('images', actions);
  showInlineError('#image-error', `${message} 작업 중인 내용은 그대로입니다.`);
  toast(message, 'error');
}
async function swapImage(id, file) {
  try {
    const asset = await working('이미지를 불러오는 중입니다', loadImageFile(file));
    if (!state.doc.layers.some((l) => l.id === id)) return;
    state.assets.set(asset.id, asset);
    changeLayer(id, (l) => ({
      assetId: asset.id, zoom: 1, offX: 0, offY: 0, rights: { kind: 'unset', source: '', note: '' },
      ...(l.frame === 'box' && { h: (l.w * asset.height) / asset.width }),
    }));
    toast('이미지를 교체했습니다. 사용 권한 기록은 새로 적어 주세요.', 'success');
  } catch (e) { imageRejected(file, e); }
}
let replaceId = null;
function pickImage() { replaceId = null; $('#file-image').click(); }
function replaceImage() { replaceId = state.selectedId; $('#file-image').click(); }
$('#file-image').addEventListener('change', async (e) => {
  const [file] = e.target.files;
  const target = replaceId;
  e.target.value = '';
  if (file) await (target ? swapImage(target, file) : addImage(file));
});

// ── 템플릿 ───────────────────────────────────────────────
async function refreshTemplates() {
  try { renderTemplateList(await store.list(), actions); } catch (e) { toast(`템플릿 목록을 읽지 못했습니다. ${explain(e)}`, 'error'); }
}
const cleanName = (s) => s.trim().slice(0, LIMITS.nameLength);

async function createTemplate(name) {
  const { doc, assets } = state;
  const record = await makeRecord({ name, doc, assets });
  await store.add([record]);
  rename(name);
  finishSave(record.id, doc, name);
  toast(`새 템플릿 ‘${name}’을(를) 저장했습니다.`, 'success');
  openPanel('templates', actions);
  await refreshTemplates();
}
async function updateTemplate(id) {
  const { doc, assets } = state;
  const old = await store.get(id);
  if (!old) { forgetTemplate(id); throw new UserError('이 템플릿은 이미 삭제되었습니다. ‘새 템플릿으로 저장’을 사용해 주세요.'); }
  const name = cleanName(state.session.name) || old.name;
  await store.update(await makeRecord({ id, name, createdAt: old.createdAt, doc, assets }));
  rename(name);
  finishSave(id, doc, name);
  toast(`기존 템플릿 ‘${name}’을(를) 업데이트했습니다.`, 'success');
  await refreshTemplates();
}
/** 저장하는 사이에 더 편집했다면 '저장됨'으로 표시하지 않는다. */
const finishSave = (id, doc, name) => markSaved(id, sigOf(name, doc));

async function askNewName() {
  const input = h('input', { id: 'tpl-name', type: 'text', maxlength: LIMITS.nameLength, autocomplete: 'off', value: cleanName(state.session.name) });
  const err = h('p', { class: 'hint error', role: 'alert' });
  const ok = await dialog({
    title: '새 템플릿으로 저장', focus: '#tpl-name',
    body: h('div', { class: 'field' }, h('label', { for: 'tpl-name' }, '템플릿 이름'), input, err),
    actions: [CANCEL, { label: '새로 저장', value: 'ok', kind: 'primary' }],
    validate: () => { err.textContent = input.value.trim() ? '' : '이름을 입력해 주세요.'; return Boolean(input.value.trim()); },
  });
  return ok ? cleanName(input.value) : null;
}
const saveAsNew = once('save', async () => { const name = await askNewName(); if (name) await createTemplate(name); });
const saveTemplate = once('save', async () => {
  const id = state.session.templateId;
  if (!id) { const name = await askNewName(); if (name) await createTemplate(name); return; }
  const how = await dialog({
    title: '어떻게 저장할까요?',
    body: `지금 작업은 저장된 템플릿 ‘${state.session.name}’에서 이어진 것입니다.`,
    actions: [CANCEL, { label: '새 템플릿으로 저장', value: 'new' }, { label: '기존 템플릿 업데이트', value: 'update', kind: 'primary' }],
  });
  if (how === 'update') await updateTemplate(id);
  if (how === 'new') { const name = await askNewName(); if (name) await createTemplate(name); }
});

const openTemplate = once('open', async (id) => {
  const record = await store.get(id);
  if (!record) { await refreshTemplates(); throw new UserError('이 템플릿은 이미 삭제되었습니다.'); }
  if (!await mayReplace(`‘${record.name}’을(를)`)) return;
  openDocument(await openRecord(record));
  toast(`‘${record.name}’을(를) 불러왔습니다.`, 'success');
  await refreshTemplates();
});
const deleteTemplate = once('delete', async (id) => {
  const record = await store.get(id);
  if (!record) { await refreshTemplates(); return; }
  const ok = await dialog({
    title: '템플릿을 삭제할까요?',
    body: `‘${record.name}’을(를) 삭제합니다. 삭제한 템플릿은 되돌릴 수 없습니다.${state.session.templateId === id ? ' 지금 화면의 작업은 그대로 남습니다.' : ''}`,
    actions: [CANCEL, { label: '삭제', value: 'ok', kind: 'danger' }],
  });
  if (!ok) return;
  await store.remove(id);
  forgetTemplate(id);
  toast(`‘${record.name}’을(를) 삭제했습니다.`, 'success');
  await refreshTemplates();
});

// ── 내보내기와 가져오기 ───────────────────────────────────
const exportPng = once('png', async () => {
  const cut = state.doc.layers.filter((l) => overflowOf(l, state.doc.ratio).length);
  if (cut.length) {
    const go = await dialog({
      title: '캔버스 밖으로 나간 문구가 있습니다',
      body: `문구 ${cut.length}개의 일부가 잘린 채로 저장됩니다. 미리보기에 보이는 그대로 다운로드할까요?`,
      actions: [{ label: '돌아가서 고치기', value: '' }, { label: '그대로 다운로드', value: 'go', kind: 'primary' }],
    });
    if (!go) { select(cut[0].id); return; }
  }
  try {
    const { blob, width, height } = await working('PNG를 만드는 중입니다', buildPng(state.doc, state.assets));
    download(blob, `${safeName(state.session.name)}_${width}x${height}.png`);
    toast(`PNG 다운로드를 시작했습니다. (${width}×${height}px, ${(blob.size / 1024).toFixed(0)}KB)`, 'success');
  } catch (e) { toast(`PNG를 만들지 못했습니다. ${explain(e)} 작업 내용은 그대로입니다.`, 'error'); }
});
const exportOne = once('json', async (id) => {
  const r = await store.get(id);
  if (!r) throw new UserError('이 템플릿은 이미 삭제되었습니다.');
  download(templatesToJson([r]), `${safeName(r.name)}.postlab.json`);
  toast(`‘${r.name}’을(를) JSON으로 내보냈습니다.`, 'success');
});
const exportAll = once('json', async () => {
  const all = await store.list();
  if (!all.length) throw new UserError('내보낼 템플릿이 없습니다. 먼저 템플릿을 저장해 주세요.');
  if (all.length > LIMITS.jsonTemplates) throw new UserError(`한 파일에는 최대 ${LIMITS.jsonTemplates}개까지 담을 수 있습니다. 하나씩 내보내 주세요.`);
  download(templatesToJson(all), 'post-lab-templates.postlab.json');
  toast(`템플릿 ${all.length}개를 JSON으로 내보냈습니다.`, 'success');
});

const importJson = once('import', async (file) => {
  openPanel('templates', actions);
  showInlineError('#json-error', null);
  try {
    let records = await working('JSON 파일을 검사하는 중입니다', readTemplatesJson(file));
    const existing = new Set(await store.ids());
    const clash = records.filter((r) => existing.has(r.id));
    if (clash.length) {
      const how = await dialog({
        title: '이미 있는 템플릿입니다',
        body: h('div', {}, h('p', {}, `파일의 템플릿 ${clash.length}개가 저장된 템플릿과 같은 ID를 씁니다. 기존 템플릿은 덮어쓰지 않습니다.`),
          h('ul', { class: 'clash' }, clash.slice(0, 5).map((r) => h('li', {}, r.name)))),
        actions: [{ label: '가져오기 취소', value: '' }, { label: '사본으로 추가', value: 'copy', kind: 'primary' }],
      });
      if (!how) { toast('가져오기를 취소했습니다. 저장된 템플릿은 바뀌지 않았습니다.', 'info'); return; }
      records = asCopies(records, existing);
    }
    await store.add(records);
    await refreshTemplates();
    toast(`템플릿 ${records.length}개를 가져왔습니다.`, 'success', { label: '열기', run: () => openTemplate(records[0].id) });
  } catch (e) {
    const message = `가져오지 않았습니다. ${explain(e)}`;
    showInlineError('#json-error', `${message} 저장된 템플릿은 바뀌지 않았습니다.`);
    toast(message, 'error');
  }
});
$('#file-json').addEventListener('change', (e) => {
  const [file] = e.target.files;
  e.target.value = '';
  if (file) importJson(file);
});

// ── 디자인 교체 ──────────────────────────────────────────
const applyDesign = once('open', async (key) => {
  const next = buildDesign(key);
  if (await mayReplace(`‘${next.name}’ 디자인을`)) openDocument(next);
});
const startBlank = once('open', async () => {
  if (await mayReplace('빈 캔버스를')) openDocument({ doc: blankDoc(state.doc.ratio), name: '새 디자인' });
});

const actions = {
  applyDesign, startBlank, pickImage, replaceImage, saveAsNew, refreshTemplates, openTemplate, deleteTemplate,
  exportOne, exportAll, pickJson: () => $('#file-json').click(),
};

// ── 상단·캔버스 메뉴 ─────────────────────────────────────
const on = (id, fn) => $(id).addEventListener('click', () => fn());
on('#undo', undo);
on('#redo', redo);
on('#save', saveTemplate);
on('#download', exportPng);
on('#quick-image', pickImage);
on('#quick-text', addTitle);
on('#zoom-in', () => stepZoom(1));
on('#zoom-out', () => stepZoom(-1));
on('#zoom-fit', () => setZoom('fit'));
$('#project-name').addEventListener('input', (e) => rename(e.target.value));
$('#project-name').addEventListener('blur', (e) => {
  rename(cleanName(e.target.value) || '새 디자인');
  e.target.value = state.session.name;
});
$('#project-name').addEventListener('keydown', (e) => { if (e.key === 'Enter' && !e.isComposing) e.target.blur(); });
$('#ratios').append(...Object.entries(RATIOS).map(([ratio, r]) =>
  h('button', { type: 'button', 'data-ratio': ratio, title: `${r.label} ${r.w}×${r.h}px`, onclick: () => change((d) => { d.ratio = ratio; }) }, ratio)));
document.querySelectorAll('#rail button').forEach((b) => b.addEventListener('click', () => openPanel(b.dataset.panel, actions)));

// ── 끌어다 놓기·붙여넣기 ──────────────────────────────────
async function takeFiles(files) {
  for (const f of files) {
    if (/\.json$/i.test(f.name) || f.type === 'application/json') await importJson(f);
    else await addImage(f);
  }
}
const hasFiles = (e) => e.dataTransfer?.types.includes('Files');
const veil = $('#drop-veil');
addEventListener('dragover', (e) => { if (hasFiles(e)) { e.preventDefault(); veil.hidden = false; } });
addEventListener('dragleave', (e) => { if (!e.relatedTarget) veil.hidden = true; });
addEventListener('drop', (e) => {
  if (!hasFiles(e)) return;
  e.preventDefault();
  veil.hidden = true;
  if (!$('dialog[open]')) takeFiles([...e.dataTransfer.files]);
});
addEventListener('paste', (e) => {
  const files = [...(e.clipboardData?.files ?? [])];
  if (files.length && !$('dialog[open]')) { e.preventDefault(); takeFiles(files); }
});

// ── 단축키 ───────────────────────────────────────────────
addEventListener('keydown', (e) => {
  if ($('dialog[open]') || e.isComposing) return;
  const mod = e.ctrlKey || e.metaKey;
  const key = e.key.toLowerCase();
  if (e.key === 'Escape') { if (isDragging()) cancelDrag(); else if (document.activeElement?.id === 'canvas') select(null); return; }
  if (mod && key === 'z') { e.preventDefault(); (e.shiftKey ? redo : undo)(); return; }
  if (mod && key === 'y') { e.preventDefault(); redo(); return; }
  if (mod && key === 's') { e.preventDefault(); saveTemplate(); return; }
  // 아래 단축키는 입력칸에서는 글자 편집에 양보한다.
  if (e.target.closest('input, textarea, select')) return;
  if (mod && key === 'd') { e.preventDefault(); duplicateSelected(); return; }
  if (mod || !selected()) return;
  if (e.key === 'Delete' || e.key === 'Backspace') { e.preventDefault(); removeSelected(); return; }
  const step = e.shiftKey ? 10 : 1;
  const move = { ArrowLeft: [-step, 0], ArrowRight: [step, 0], ArrowUp: [0, -step], ArrowDown: [0, step] }[e.key];
  if (move && document.activeElement?.id === 'canvas') { e.preventDefault(); nudge(...move); }
});

// ── 시작 ─────────────────────────────────────────────────
async function restoreDraft() {
  const draft = await store.loadDraft();
  if (!draft) return null;
  const doc = validateDoc(draft.doc);
  const assets = await Promise.all(draft.assets.map(assetFromClean));
  const have = new Set(assets.map((a) => a.id));
  if (doc.layers.some((l) => l.type === 'image' && !have.has(l.assetId))) throw new UserError('보관된 이미지 일부가 없습니다.');
  const { templateId, name, baseline } = draft.session;
  return { doc, assets, name, templateId, baseline };
}
async function start() {
  let first = null;
  try { first = await restoreDraft(); } catch (e) { toast(`지난 작업을 되살리지 못해 새로 시작합니다. ${explain(e)}`, 'error'); }
  first ??= buildDesign('recruit');
  await Promise.race([ensureFonts(first.doc.layers).catch(() => {}), new Promise((r) => { setTimeout(r, 4000); })]);
  subscribe(refresh);
  openDocument(first, { first: true });
  layoutStage();
  openPanel('designs', actions);
  document.documentElement.dataset.ready = 'true';
}
start();
