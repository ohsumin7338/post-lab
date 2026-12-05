"""과제 5 고정 검사 전용 도구 (서버, 브라우저, 편집기 조작).

이 파일은 고정 검사의 일부다. 해시가 t05/FIXED_TESTS.sha256에 기록되어 있으므로 실험 중에 고치지 않는다.
기존 회귀 검사(tests/harness.py)나 tools/serve.py가 바뀌어도 결과가 달라지지 않도록 어느 쪽도 가져오지 않는다.
"""
import base64
import contextlib
import functools
import http.server
import pathlib
import threading
import time

from playwright.sync_api import TimeoutError as PlaywrightTimeout
from playwright.sync_api import sync_playwright

T05 = pathlib.Path(__file__).resolve().parent.parent
ROOT = T05.parent  # 프로젝트 루트 (index.html이 있는 곳)
VIEWPORT = {"width": 1366, "height": 768}
WAIT_MS = 3000  # 기능 요소를 기다리는 최대 시간. 없으면 그 검사는 FAIL이다.


class _Handler(http.server.SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 30
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                      ".js": "text/javascript", ".mjs": "text/javascript", ".woff2": "font/woff2", ".svg": "image/svg+xml"}

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *args):
        pass


class _Server(http.server.ThreadingHTTPServer):
    request_queue_size = 128
    daemon_threads = True


def _make_server():
    for left in range(4, -1, -1):
        try:
            return _Server(("127.0.0.1", 0), functools.partial(_Handler, directory=str(ROOT)))
        except OSError as e:  # 일부 Windows에서 소켓이 가끔 10014를 낸다
            if getattr(e, "winerror", None) != 10014 or not left:
                raise
            time.sleep(0.3)


@contextlib.contextmanager
def app(browser_name="msedge"):
    """프로젝트 루트를 임의 포트로 서비스하고, 저장 공간이 빈 새 브라우저를 띄운다.
    사용자의 실제 브라우저 프로필과 저장된 템플릿은 건드리지 않는다."""
    srv = _make_server()
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        if browser_name == "chromium":
            browser = p.chromium.launch()
        else:
            browser = p.chromium.launch(channel=browser_name)
        try:
            yield browser, f"http://127.0.0.1:{srv.server_port}/"
        finally:
            browser.close()
    srv.shutdown()


class Missing(Exception):
    """개선 기능의 화면 요소가 없거나 보이지 않음"""


# 문구의 렌더링 경계: renderer.js의 drawText와 같은 계산으로 각 줄이 그려지는 위치를 구한다.
_EXTENTS_JS = """async () => {
  const {state} = await import('/js/state.js');
  const {boundsOf} = await import('/js/layers.js');
  const {layoutText, ensureFonts} = await import('/js/text.js');
  const {RATIOS} = await import('/js/config.js');
  await ensureFonts(state.doc.layers);
  const W = RATIOS[state.doc.ratio].w;
  return state.doc.layers.filter(l => l.type === 'text').map(l => {
    const b = boundsOf(l, state.doc.ratio);
    const lay = layoutText(l, W);
    const xs = lay.lines.map(line => {
      const free = b.w - line.width;
      const dx = l.align === 'left' ? 0 : l.align === 'right' ? free : free / 2;
      return [b.x + dx, b.x + dx + line.width];
    });
    return {id: l.id, text: l.text, lines: lay.lines.length, widest: Math.max(...lay.lines.map(x => x.width)),
            left: Math.min(...xs.map(x => x[0])), right: Math.max(...xs.map(x => x[1])), top: b.y, bottom: b.y + lay.height};
  });
}"""


class Editor:
    """새 브라우저 컨텍스트(빈 저장 공간) 하나에서 연 편집기"""

    def __init__(self, browser, url):
        self.ctx = browser.new_context(viewport=VIEWPORT, accept_downloads=True, locale="ko-KR", device_scale_factor=1)
        self.page = self.ctx.new_page()
        self.console = []
        self.page.on("console", lambda m: m.type == "error" and self.console.append(m.text))
        self.page.on("pageerror", lambda e: self.console.append(str(e)))
        for _ in range(3):  # 로컬 연결이 끊겨 파일 하나를 못 받는 경우에만 다시 연다
            self.page.goto(url)
            try:
                self.page.wait_for_selector("html[data-ready]", state="attached", timeout=15000)
                break
            except PlaywrightTimeout:
                self.page.reload()
        else:
            raise RuntimeError("편집기를 열지 못함")
        self.settle()

    # ── 기다리기와 읽기 ──
    def settle(self):
        self.page.evaluate("""async () => {
          const [{state}, {ensureFonts}] = await Promise.all([import('/js/state.js'), import('/js/text.js')]);
          await ensureFonts(state.doc.layers);
          for (let i = 0; i < 3; i++) await new Promise(requestAnimationFrame);
        }""")

    def doc(self):
        return self.page.evaluate("async () => structuredClone((await import('/js/state.js')).state.doc)")

    def extents(self):
        return self.page.evaluate(_EXTENTS_JS)

    def extent_of(self, text):
        e = next((e for e in self.extents() if e["text"] == text), None)
        if e is None:
            raise LookupError(f"문구 레이어가 없음: {text}")
        return e

    def layer_of(self, text):
        layer = next((l for l in self.doc()["layers"] if l.get("type") == "text" and l.get("text") == text), None)
        if layer is None:
            raise LookupError(f"문구 레이어가 없음: {text}")
        return layer

    def canvas_pixels(self):
        return base64.b64decode(self.page.evaluate("""() => { const c = document.querySelector('#canvas');
          const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let s = '';
          for (let i = 0; i < d.length; i += 32768) s += String.fromCharCode(...d.subarray(i, i + 32768)); return btoa(s); }"""))

    def visible(self, selector):
        loc = self.page.locator(selector)
        return loc.count() > 0 and loc.first.is_visible()

    def need(self, selector, what):
        """개선 기능 요소가 보일 때까지 기다린다. 없으면 Missing."""
        try:
            self.page.wait_for_selector(selector, state="visible", timeout=WAIT_MS)
        except PlaywrightTimeout:
            raise Missing(f"{what}({selector})가 화면에 없음") from None
        return self.page.locator(selector).first

    def visible_text(self, selector):
        loc = self.page.locator(selector)
        return " ".join(loc.nth(i).inner_text() for i in range(loc.count()) if loc.nth(i).is_visible())

    # ── 기존 기능 조작 (과제 3에 있던 화면) ──
    def start_blank(self, ratio):
        self.page.click('#rail [data-panel="designs"]')
        self.page.click("#start-blank")
        self.settle()
        self.page.click(f'[data-ratio="{ratio}"]')
        self.settle()

    def upload(self, path):
        with self.page.expect_file_chooser() as fc:
            self.page.click("#quick-image")
        fc.value.set_files(str(path))
        self.page.wait_for_selector("#toasts .toast", timeout=30000)
        self.settle()

    def field(self, label):
        return self.page.locator("#props").get_by_label(label, exact=True)

    def set_num(self, label, value):
        self.field(label).fill(str(value))
        self.settle()

    def add_text(self, spec):
        """FIXED_TESTS.json의 문구 하나를 속성 패널로 입력한다. x, y는 문구 상자의 왼쪽 위(출력 px)."""
        p = self.page
        p.click("#quick-text")
        self.settle()
        p.fill("#prop-text", spec["text"])
        self.settle()
        self.field("글꼴").select_option(spec["font"])
        self.field("굵기").select_option(str(spec["weight"]))
        self.set_num("크기", spec["fontSize"])
        self.set_num("줄 간격", spec["lineHeight"])
        self.set_num("자간", spec["letterSpacingPercent"])
        p.locator("#props").get_by_role("button", name={"left": "왼쪽 정렬", "center": "가운데 정렬", "right": "오른쪽 정렬"}[spec["align"]], exact=True).click()
        self.field("색상").fill(spec["color"])
        self.set_num("영역 너비", spec["boxWidth"])
        self.set_num("X", spec["x"])
        self.set_num("Y", spec["y"])
        self.settle()

    def select_text(self, text):
        """왼쪽 레이어 패널에서 그 문구의 이름 버튼을 눌러 선택한다."""
        self.page.click('#rail [data-panel="layers"]')
        lid = self.layer_of(text)["id"]
        self.page.click(f'#layer-list li[data-id="{lid}"] .layer-name')
        self.settle()

    def download(self, path):
        """PNG 다운로드. 확인 창이 뜨면 기본(주) 버튼으로 그대로 받는다."""
        with self.page.expect_download(timeout=30000) as d:
            self.page.click("#download")
            self.page.wait_for_timeout(200)
            if self.page.locator("dialog[open]").count():
                self.page.click("dialog[open] .btn.primary")
        d.value.save_as(str(path))
        return d.value.suggested_filename

    def shot(self, path):
        self.page.screenshot(path=str(path))

    def close(self):
        self.ctx.close()
