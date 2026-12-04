"""화면·버튼·키보드 점검: 보이는 버튼을 실제로 눌러 반응이 있는지 확인한다."""
from PIL import Image

from harness import Editor


def run(browser, url, rec):
    for size in ((1366, 768), (1920, 1080), (1024, 768)):
        ed = Editor(browser, url, size)
        over = ed.page.evaluate("() => [document.documentElement.scrollWidth > innerWidth, ...['#topbar', '#stage-bar', '#panel-body', '#props-body'].map(s => { const e = document.querySelector(s); return e.scrollWidth > e.clientWidth + 1; })]")
        b = ed.page.locator("#canvas").bounding_box()
        shots = []
        for panel in ("designs", "images", "texts", "shapes", "background", "templates", "layers"):
            ed.panel(panel)
            ed.page.wait_for_timeout(120)
            over.append(ed.page.evaluate("() => { const e = document.querySelector('#panel-body'); return e.scrollWidth > e.clientWidth + 1; }"))
            shots.append(f"{size[0]}-{panel}.png")
            ed.shot(rec.dir / shots[-1])
        rec.add(f"U-{size[0]}", f"{size[0]}×{size[1]} 화면 배치", ["T03-C03"] if size[0] == 1366 else [], "첫 화면과 패널 7개", "가로 넘침과 캔버스 위치 측정", "넘치는 영역이 없고 캔버스 전체가 보인다",
                [("가로 넘침 없음", not any(over), over), ("캔버스 전체가 창 안", b["y"] + b["height"] <= size[1] and b["height"] > 300, b)], shots)
        ed.close()

    # 눌러도 아무 일이 없는 버튼 찾기: 문서·화면(DOM)·파일 선택·다운로드 중 하나라도 바뀌어야 한다
    ed = Editor(browser, url)
    p = ed.page
    ed.save_new("버튼 점검")
    dead, tried = [], 0
    opened = []
    p.on("filechooser", lambda c: opened.append("file"))
    p.on("download", lambda d: opened.append("download"))

    def probe(scope, reset):
        nonlocal tried
        reset()
        count = p.locator(f"{scope} button:visible:enabled").count()
        for i in range(count):
            reset()
            b = p.locator(f"{scope} button:visible:enabled").nth(i)
            label = b.get_attribute("aria-label") or b.inner_text()
            pressed = b.get_attribute("aria-pressed") == "true"
            before = (p.evaluate("() => document.body.outerHTML"), ed.doc())
            opened.clear()
            b.click()
            p.wait_for_timeout(120)
            after = (p.evaluate("() => document.body.outerHTML"), ed.doc())
            tried += 1
            if before == after and not opened and not pressed:
                dead.append(f"{scope}: {label}")
            if p.locator("dialog[open]").count():
                p.keyboard.press("Escape")

    def fresh(panel=None, select="제목"):
        def go():
            p.evaluate("""async (name) => { const s = await import('/js/state.js'); const t = await import('/js/templates.js'); document.activeElement?.blur();
              const d = t.buildDesign('recruit'); const m = await import('/js/layers.js');
              const t0 = d.doc.layers.find(l => l.name === name); if (t0) { t0.x += 0.03; t0.y += 0.02; }
              s.openDocument({...d, selectedId: name ? d.doc.layers.find(l => l.name === name).id : null}); document.querySelector('#toasts').replaceChildren(); }""", select)
            ed.settle()
            if panel:
                ed.panel(panel)
                p.wait_for_timeout(120)
        return go

    probe("#topbar", lambda: (fresh()(), p.evaluate("async () => { const s = await import('/js/state.js'); s.changeLayer(s.state.selectedId, {x: 0.4}); s.endGesture(); s.changeLayer(s.state.selectedId, {x: 0.45}); s.undo(); }"), ed.settle()))
    probe("#stage-bar", fresh())
    for panel in ("designs", "images", "texts", "shapes", "background", "templates", "layers"):
        probe("#panel", fresh(panel))
    for name in ("제목", "분홍 사각형", None):
        probe("#props", fresh(select=name))
    rec.add("U-buttons", "모든 버튼 동작", [], f"보이는 버튼 {tried}개(상단·캔버스·패널 7개·속성)", "하나씩 눌러 문서·화면·파일 창·다운로드 변화를 확인", "눌러도 반응이 없는 버튼이 없다",
            [("반응 없는 버튼 0개", not dead, dead), ("콘솔 오류 없음", not ed.console, ed.console)])
    ed.close()

    # 키보드만으로 쓰기
    ed = Editor(browser, url)
    p = ed.page
    reach = []
    for _ in range(45):
        p.keyboard.press("Tab")
        reach.append(p.evaluate("() => document.activeElement.id || document.activeElement.dataset.panel || ''"))
    p.focus("#canvas")
    b0 = ed.bounds()
    p.keyboard.press("ArrowRight")
    p.keyboard.press("Shift+ArrowDown")
    ed.settle()
    b1 = ed.bounds()
    p.keyboard.press("Control+d")
    ed.settle()
    n1 = len(ed.doc()["layers"])
    p.keyboard.press("Delete")
    ed.settle()
    n2 = len(ed.doc()["layers"])
    p.keyboard.press("Control+s")
    dlg = p.locator("dialog[open]").count() == 1
    p.keyboard.press("Escape")
    closed = p.locator("dialog[open]").count() == 0
    p.locator("#props").get_by_label("크기", exact=True).count()
    # 입력칸에 커서를 둔 채 레이어가 사라져도 오류가 없어야 한다
    p.click("#undo")
    p.click("#quick-text")
    ed.settle()
    focused = p.evaluate("() => document.activeElement.id")
    p.keyboard.type("키보드로 입력")
    ed.settle()
    typed = ed.selected()["text"]
    ed.field("크기").focus()
    p.keyboard.press("Control+z")
    p.keyboard.press("Control+z")
    p.keyboard.press("Control+z")
    ed.settle()
    rec.add("U-keyboard", "키보드 사용", [], "Tab, 방향키, Ctrl+D/S/Z, Delete, Esc", "초점 이동과 결과 확인", "주요 메뉴·속성·캔버스를 키보드로 쓸 수 있다",
            [("Tab으로 주요 메뉴 도달", {"project-name", "save", "download", "designs", "layers", "quick-image", "canvas"} <= set(reach), sorted(set(reach))),
             ("방향키 1px·Shift 10px", abs(b1["x"] - b0["x"] - 1) < 0.01 and abs(b1["y"] - b0["y"] - 10) < 0.01, [b1["x"] - b0["x"], b1["y"] - b0["y"]]),
             ("복제와 삭제", n1 == 10 and n2 == 9, [n1, n2]), ("Ctrl+S 저장 창, Esc로 닫기", dlg and closed), ("문구 추가 뒤 바로 입력 가능", focused == "prop-text" and typed == "키보드로 입력", [focused, typed]),
             ("콘솔 오류 없음", not ed.console, ed.console)])
    ed.close()

    # 기본 디자인 6종을 실제로 열어 내려받는다
    ed = Editor(browser, url)
    checks, shots = [], []
    over = "async () => { const {state} = await import('/js/state.js'); const {overflowOf} = await import('/js/layers.js'); return state.doc.layers.filter(l => overflowOf(l, state.doc.ratio).length).map(l => l.name); }"
    for key in ("recruit", "event", "quote", "insight", "schedule", "story"):
        ed.design(key)
        f = f"design-{key}.png"
        ed.download(rec.dir / f)
        im = Image.open(rec.dir / f)
        cut = ed.page.evaluate(over)
        checks.append((f"{key} 열기·다운로드, 넘친 문구 없음", im.size[0] == 1080 and not cut, [im.size, cut]))
        shots.append(f)
    rec.add("U-designs", "기본 제공 디자인 6종", [], "왼쪽 목록에서 차례로 선택", "열고 PNG로 내려받아 확인", "6종 모두 열리고 편집 가능한 레이어로 구성된다", checks + [("콘솔 오류 없음", not ed.console, ed.console)], shots)
    ed.close()
