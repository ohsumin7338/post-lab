// IndexedDB 저장소. 모든 쓰기는 트랜잭션이 complete된 뒤에만 성공으로 본다.
import { UserError } from './image.js';

const DB = 'post-lab';
let opening = null;

function explain(err) {
  if (err instanceof UserError) return err;
  const why = {
    QuotaExceededError: '브라우저 저장 공간이 부족합니다. 쓰지 않는 템플릿을 지운 뒤 다시 시도해 주세요.',
    ConstraintError: '같은 ID의 템플릿이 이미 있습니다.',
    SecurityError: '이 브라우저 설정에서는 저장소를 쓸 수 없습니다. 쿠키·사이트 데이터 차단을 확인해 주세요.',
    InvalidStateError: '브라우저 저장소 연결이 끊겼습니다. 페이지를 새로고침해 주세요.',
  }[err?.name];
  return new UserError(why ?? `브라우저 저장소 오류입니다. (${err?.name ?? '알 수 없음'})`);
}

function open() {
  opening ??= new Promise((ok, no) => {
    const req = indexedDB.open(DB, 1);
    req.onupgradeneeded = () => {
      const db = req.result;
      db.createObjectStore('templates', { keyPath: 'id' });
      db.createObjectStore('draft');
      db.createObjectStore('draftAssets', { keyPath: 'id' });
    };
    req.onsuccess = () => {
      req.result.onversionchange = () => { req.result.close(); opening = null; };
      req.result.onclose = () => { opening = null; };
      ok(req.result);
    };
    req.onerror = () => no(req.error);
    req.onblocked = () => no(new UserError('다른 탭이 저장소를 쓰고 있습니다. 다른 POST LAB 탭을 닫아 주세요.'));
  }).catch((e) => { opening = null; throw e; });
  return opening;
}

/** fn 안의 요청이 하나라도 실패하면 전체가 취소된다(원자적). */
async function tx(stores, mode, fn) {
  try {
    const db = await open();
    return await new Promise((ok, no) => {
      const t = db.transaction(stores, mode);
      let result;
      t.oncomplete = () => ok(result?.result !== undefined ? result.result : undefined);
      t.onabort = () => no(t.reason ?? t.error ?? new Error('aborted'));
      t.onerror = () => {};
      try { result = fn(t); } catch (e) { t.abort(); no(e); }
    });
  } catch (e) { throw explain(e); }
}

export const store = {
  list: async () => (await tx('templates', 'readonly', (t) => t.objectStore('templates').getAll()))
    .sort((a, b) => b.createdAt.localeCompare(a.createdAt) || a.id.localeCompare(b.id)),
  get: (id) => tx('templates', 'readonly', (t) => t.objectStore('templates').get(id)),
  ids: () => tx('templates', 'readonly', (t) => t.objectStore('templates').getAllKeys()),
  /** 새 템플릿 추가. 같은 ID가 있으면 전부 취소된다. */
  add: (records) => tx('templates', 'readwrite', (t) => { records.forEach((r) => t.objectStore('templates').add(r)); }),
  /** 기존 템플릿 갱신. 그 사이 지워졌다면 되살리지 않고 실패한다. */
  update: (record) => tx('templates', 'readwrite', (t) => {
    const s = t.objectStore('templates');
    s.getKey(record.id).onsuccess = (e) => { 
      if (e.target.result !== undefined) { s.put(record); return; }
      t.reason = new UserError('이 템플릿은 이미 삭제되었습니다. 새 템플릿으로 저장해 주세요.');
      t.abort();
    };
  }),
  remove: (id) => tx('templates', 'readwrite', (t) => { t.objectStore('templates').delete(id); }),

  /** 편집 중인 작업의 자동 보관(새로고침 대비). 템플릿과 별도 저장소다. */
  saveDraft: (draft, assets) => tx(['draft', 'draftAssets'], 'readwrite', (t) => {
    t.objectStore('draft').put(draft, 'current');
    const s = t.objectStore('draftAssets');
    const keep = new Map(assets.map((a) => [a.id, a]));
    s.getAllKeys().onsuccess = (e) => {
      for (const k of e.target.result) if (!keep.delete(k)) s.delete(k);
      keep.forEach(({ id, mime, bytes }) => s.put({ id, mime, bytes }));
    };
  }),
  async loadDraft() {
    const draft = await tx('draft', 'readonly', (t) => t.objectStore('draft').get('current'));
    if (!draft) return null;
    return { ...draft, assets: await tx('draftAssets', 'readonly', (t) => t.objectStore('draftAssets').getAll()) };
  },
};
