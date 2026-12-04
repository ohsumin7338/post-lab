"""검사 공용 도구: 로컬 서버, 실제 Edge(Chromium) 실행, 결과 기록"""
import contextlib
import datetime
import json
import pathlib
import sys
import threading

from playwright.sync_api import TimeoutError as PlaywrightTimeout
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
FIX = ROOT / "tests" / "fixtures"
EVID = ROOT / "tests" / "evidence"
sys.path.insert(0, str(ROOT / "tools"))
import serve  # noqa: E402

PASS, FAIL = "PASS", "FAIL"
RETRIES = []  # 로컬 연결 문제로 다시 접속한 기록


class Recorder:
    def __init__(self, suite, label, env):
        self.suite, self.label, self.env, self.rows = suite, label, env, []
        self.dir = EVID / suite / label
        self.dir.mkdir(parents=True, exist_ok=True)

    def add(self, id, name, criteria, input, method, expected, checks, evidence=()):
        """checks: [(설명, 참/거짓, 관찰값)] — 하나라도 거짓이면 FAIL"""
        ok = all(c[1] for c in checks)
        self.rows.append({
            "id": id, "name": name, "criteria": criteria, "input": input, "method": method, "expected": expected,
            "observed": [{"check": c[0], "ok": bool(c[1]), "value": c[2] if len(c) > 2 else None} for c in checks],
            "status": PASS if ok else FAIL, "evidence": [f"{self.suite}/{self.label}/{e}" for e in evidence],
        })
        print(f"  [{PASS if ok else FAIL}] {id}. {name}")
        for c in checks:
            if not c[1]:
                print(f"         ✗ {c[0]} → {c[2] if len(c) > 2 else ''}")

    def save(self):
        out = {"suite": self.suite, "label": self.label, "ranAt": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
               "environment": self.env, "connectionRetries": len(RETRIES), "results": self.rows}
        (self.dir / "result.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
        return sum(r["status"] == FAIL for r in self.rows)


@contextlib.contextmanager
def app():
    """매번 새 임시 프로필의 브라우저를 띄운다. 사용자의 실제 템플릿과 섞이지 않는다."""
    srv = serve.make_server(0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge")
        yield browser, f"http://127.0.0.1:{srv.server_port}/"
        browser.close()
    srv.shutdown()


class Editor:
    """편집기 화면 하나. 조작은 실제 UI로 하고, 상태 확인만 앱 모듈을 읽는다."""

    def __init__(self, browser, url, size=(1366, 768)):
        self.ctx = browser.new_context(viewport={"width": size[0], "height": size[1]}, accept_downloads=True, locale="ko-KR")
        self.page = self.ctx.new_page()
        self.console = []  # willReadFrequently는 검사 도구가 픽셀을 읽어서 생기는 안내라 제외한다
        self.requests = []
        self.page.on("console", lambda m: m.type in ("error", "warning") and "willReadFrequently" not in m.text and self.console.append(m.text))
        self.page.on("pageerror", lambda e: self.console.append(str(e)))
        self.page.on("request", lambda r: self.requests.append(r.url))
        self.page.on("requestfailed", self._failed)
        self.url = url
        self.open()

    def _failed(self, r):
        if r.failure == "net::ERR_CONNECTION_FAILED":
            self.dropped += 1

    def open(self):
        self._start(lambda: self.page.goto(self.url))

    def reload(self):
        self._start(self.page.reload)

    def _start(self, go):
        """앱이 뜰 때까지 기다린다. 이 컴퓨터의 로컬 연결이 끊겨 파일을 못 받은 경우에만 다시 접속하고 횟수를 남긴다."""
        for _ in range(4):
            self.dropped = 0
            go()
            try:
                self.page.wait_for_selector("html[data-ready]", state="attached", timeout=10000)
                break
            except PlaywrightTimeout:
                if not self.dropped:
                    raise
                RETRIES.append(self.url)
                self.console.clear()
                go = self.page.reload
        else:
            raise RuntimeError("연결이 계속 끊겨 앱을 열지 못함")
        self.settle()

    def settle(self):
        """글꼴 로딩과 다음 두 프레임까지 기다린다."""
        self.page.evaluate("""async () => {
          const [{state}, {ensureFonts}] = await Promise.all([import('/js/state.js'), import('/js/text.js')]);
          await ensureFonts(state.doc.layers);
          for (let i = 0; i < 3; i++) await new Promise(requestAnimationFrame);
        }""")

    # ── 읽기 ──
    def doc(self):
        return self.page.evaluate("async () => (await import('/js/state.js')).state.doc")

    def selected(self):
        return self.page.evaluate("async () => (await import('/js/state.js')).selected()")

    def lines(self):
        return self.page.evaluate("""async () => {
          const {selected} = await import('/js/state.js'); const {layoutText} = await import('/js/text.js');
          const l = layoutText(selected(), 1080); return {boxW: l.boxW, height: l.height, lines: l.lines};
        }""")

    def bounds(self):
        return self.page.evaluate("""async () => { const s = await import('/js/state.js');
          return (await import('/js/layers.js')).boundsOf(s.selected(), s.state.doc.ratio); }""")

    def templates(self):
        """저장소의 실제 내용. 이미지 바이트는 SHA-256으로 비교한다."""
        return self.page.evaluate("""async () => {
          const {store} = await import('/js/storage.js'); const all = await store.list();
          const hash = async (b) => Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', b)), x => x.toString(16).padStart(2, '0')).join('');
          return Promise.all(all.map(async ({thumbnail, assets, ...t}) => ({...t, thumb: await hash(thumbnail),
            assets: await Promise.all(assets.map(async a => ({id: a.id, mime: a.mime, sha256: await hash(a.bytes)})))})));
        }""")

    def preview_pixels(self):
        """화면 Canvas의 픽셀 (RGBA 바이트)"""
        import base64
        return base64.b64decode(self.page.evaluate("""() => { const c = document.querySelector('#canvas');
          const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let s = '';
          for (let i = 0; i < d.length; i += 32768) s += String.fromCharCode(...d.subarray(i, i + 32768)); return btoa(s); }"""))

    def preview_png(self, path):
        import base64
        path.write_bytes(base64.b64decode(self.page.evaluate("() => document.querySelector('#canvas').toDataURL('image/png')").split(",")[1]))

    def pixel(self, x, y):
        return self.page.evaluate("([x, y]) => Array.from(document.querySelector('#canvas').getContext('2d').getImageData(x, y, 1, 1).data)", [x, y])

    def toast(self):
        t = self.page.locator("#toasts .toast p")
        return t.last.inner_text() if t.count() else ""

    def clear_toasts(self):
        self.page.evaluate("() => document.querySelector('#toasts').replaceChildren()")

    # ── 조작 ──
    def type_text(self, text):
        self.page.fill("#prop-text", text)
        self.settle()

    def panel(self, name):
        self.page.click(f'#rail [data-panel="{name}"]')

    def design(self, key):
        self.panel("designs")
        self.page.click(f'[data-design="{key}"]')
        self.settle()

    def ratio(self, r):
        self.page.click(f'[data-ratio="{r}"]')
        self.settle()

    def field(self, label):
        return self.page.locator("#props").get_by_label(label, exact=True)

    def set_num(self, label, value):
        self.field(label).fill(str(value))
        self.settle()

    def upload(self, path, button="#quick-image"):
        """파일 선택 버튼을 실제로 눌러 파일을 고르고, 결과 알림이 뜰 때까지 기다린다."""
        self.clear_toasts()
        with self.page.expect_file_chooser() as fc:
            self.page.click(button)
        fc.value.set_files(str(path))
        self.page.wait_for_selector("#toasts .toast", timeout=30000)
        self.settle()
        return self.toast()

    def import_json(self, path):
        self.panel("templates")
        self.clear_toasts()
        with self.page.expect_file_chooser() as fc:
            self.page.click("#json-import")
        fc.value.set_files(str(path))
        self.page.wait_for_selector("#toasts .toast, dialog[open]", timeout=30000)
        return self.toast()

    def save_new(self, name):
        self.panel("templates")
        self.clear_toasts()
        self.page.click("#tpl-save-new")
        self.page.fill("#tpl-name", name)
        self.page.click("dialog .btn.primary")
        self.page.wait_for_selector("#toasts .toast")
        return self.toast()

    def download(self, path):
        with self.page.expect_download() as d:
            self.page.click("#download")
            self.page.wait_for_timeout(150)
            if self.page.locator("dialog[open]").count():
                self.page.click("dialog .btn.primary")
        d.value.save_as(str(path))
        return d.value.suggested_filename

    def shot(self, path):
        self.page.screenshot(path=str(path))

    def close(self):
        self.ctx.close()
