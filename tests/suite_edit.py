"""CARD 1 편집과 미리보기 (T03-C01 로컬 부분, C03~C08) + 편집 안전성"""
import json
import pathlib
import tempfile

from PIL import Image

import make_fixtures
from harness import FIX, Editor


def run(browser, url, rec):
    tmp = pathlib.Path(tempfile.mkdtemp())
    make_fixtures.build_heavy(tmp)
    ed = Editor(browser, url)
    p = ed.page

    ext = [u for u in ed.requests if not u.startswith((url, "blob:", "data:"))]
    inputs = p.evaluate("() => [...document.querySelectorAll('input')].map(i => i.type)")
    ed.shot(rec.dir / "01-first-screen.png")
    in_view = lambda sel: p.evaluate("""s => { const r = document.querySelector(s)?.getBoundingClientRect();
      return !!r && r.width > 0 && r.top >= 0 && r.left >= 0 && r.bottom <= innerHeight && r.right <= innerWidth }""", sel)
    rec.add("E01", "새 브라우저에서 바로 편집기가 열림", ["T03-C01"], url.replace(url.split(":")[-1], "…/"), "쿠키·저장소가 없는 새 브라우저 컨텍스트로 접속",
            "로그인·인증 화면 없이 편집기가 보이고 외부 서버 요청이 없다",
            [("편집 캔버스가 보임", in_view("#canvas")), ("비밀번호 입력칸 없음", "password" not in inputs), ("외부 요청 0건", not ext, ext)], ["01-first-screen.png"])
    checks = [(f"{n} 첫 화면 안에 있음", in_view(s)) for n, s in
              [("이미지 불러오기 버튼", "#quick-image"), ("왼쪽 이미지 도구", '[data-panel="images"]'), ("문구 추가 버튼", "#quick-text"),
               ("왼쪽 텍스트 도구", '[data-panel="texts"]'), ("문구 입력칸", "#prop-text"), ("PNG 다운로드", "#download")]]
    for label in ("크기", "색상"):
        box = ed.field(label).bounding_box()
        checks.append((f"문구 {label} 입력이 첫 화면 안에 있음", bool(box) and box["y"] + box["height"] <= 768))
    rec.add("E02", "이미지·문구 도구가 첫 화면에 보임", ["T03-C03"], "1366×768 화면", "첫 화면에서 요소 위치가 창 안에 있는지 확인", "스크롤하지 않고 두 도구가 모두 보인다", checks, ["01-first-screen.png"])

    for n, f, c, orient in (("E03", "photo.png", "T03-C04", None), ("E04", "photo.jpg", "T03-C05", None)):
        e2 = Editor(browser, url)
        msg = e2.upload(FIX / f)
        px = e2.pixel(5, 1075)
        l = e2.selected()
        e2.shot(rec.dir / f"{n}.png")
        rec.add(n, f"{f.split('.')[-1].upper()} 불러오기", [c], f"fixtures/{f} (1200×900px)", "파일 선택으로 불러온 뒤 미리보기 픽셀 확인",
                "이미지가 캔버스에 나타나고 기존 문구가 그 위에 남는다",
                [("불러오기 성공 알림", "불러왔습니다" in msg, msg), ("왼쪽 아래 귀퉁이에 이미지(파랑)가 보임", px[2] > 200 and px[0] < 60, px),
                 ("이미지가 맨 아래 레이어", e2.doc()["layers"][0]["id"] == l["id"]), ("기존 문구 유지", any(x.get("text") == "새로운 도전,\n함께 시작해요." for x in e2.doc()["layers"])),
                 ("콘솔 오류 없음", not e2.console, e2.console)], [f"{n}.png"])
        e2.close()

    # ── 문구 위치·크기·색상: 조작한 다음 프레임에 미리보기 픽셀이 바뀌는지 ──
    def changed(act):
        a = ed.preview_pixels()
        act()
        p.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
        return a != ed.preview_pixels()

    def drag(dx, dy, src=None):
        b, r = ed.bounds(), p.locator("#canvas").bounding_box()
        k = r["width"] / 1080
        x, y = src or (r["x"] + (b["x"] + 60) * k, r["y"] + (b["y"] + 60) * k)
        p.mouse.move(x, y)
        p.mouse.down()
        p.keyboard.down("Alt")
        p.mouse.move(x + dx * k / 2, y + dy * k / 2, steps=4)
        mid = ed.bounds()
        p.mouse.move(x + dx * k, y + dy * k, steps=4)
        p.mouse.up()
        p.keyboard.up("Alt")
        ed.settle()
        return b, mid, ed.bounds()

    ed.shot(rec.dir / "05-before.png")
    ok_x = changed(lambda: ed.field("X").fill("140"))
    x1 = ed.bounds()["x"]
    ok_y = changed(lambda: ed.field("Y").fill("500"))
    y1 = ed.bounds()["y"]
    b, mid, a = drag(60, -120)
    ed.shot(rec.dir / "05-after.png")
    rec.add("E05", "문구 위치 변경이 즉시 반영", ["T03-C06"], "X 140, Y 500 입력 → 마우스로 (+60, -120)px 드래그", "숫자 입력과 드래그 직후 위치·픽셀 비교",
            "입력·드래그하는 동안 미리보기가 바로 움직인다",
            [("X 입력 반영", ok_x and abs(x1 - 140) < 0.01, x1), ("Y 입력 반영", ok_y and abs(y1 - 500) < 0.01, y1),
             ("드래그 도중에도 움직임", abs(mid["x"] - b["x"]) > 10 and abs(mid["y"] - b["y"]) > 10, mid), ("드래그 거리가 논리 좌표와 일치", abs(a["x"] - b["x"] - 60) < 2 and abs(a["y"] - b["y"] + 120) < 2, a)],
            ["05-before.png", "05-after.png"])
    ok = changed(lambda: ed.field("크기").fill("80"))
    size_in = ed.selected()["fontSize"]
    ok2 = changed(lambda: p.get_by_label("크기 조절").press("ArrowRight"))
    ed.shot(rec.dir / "06-size.png")
    rec.add("E06", "문구 크기 변경이 즉시 반영", ["T03-C07"], "80px 입력 → 슬라이더 한 칸 오른쪽", "입력 직후 픽셀 비교", "미리보기 글자 크기가 바로 바뀐다",
            [("숫자 입력 반영", ok and size_in == 80, size_in), ("슬라이더 반영", ok2 and ed.selected()["fontSize"] == 81, ed.selected()["fontSize"])], ["06-size.png"])
    ok = changed(lambda: p.locator("#props").get_by_role("button", name="색상 #FFC928").click())
    c1 = ed.selected()["color"]
    ok2 = changed(lambda: ed.field("색상").fill("#00ff88"))
    ed.shot(rec.dir / "07-color.png")
    rec.add("E07", "문구 색상 변경이 즉시 반영", ["T03-C08"], "견본 #FFC928 클릭 → #00ff88 직접 입력", "변경 직후 픽셀 비교", "미리보기 글자 색이 바로 바뀐다",
            [("견본 클릭 반영", ok and c1 == "#FFC928", c1), ("직접 입력 반영", ok2 and ed.selected()["color"] == "#00FF88", ed.selected()["color"])], ["07-color.png"])

    # ── 나머지 문구 속성 ──
    checks = []
    for label, act, key, want in [
        ("굵기", lambda: ed.field("굵기").select_option("300"), "weight", 300), ("글꼴", lambda: ed.field("글꼴").select_option("serif"), "font", "serif"),
        ("오른쪽 정렬", lambda: p.get_by_role("button", name="오른쪽 정렬", exact=True).click(), "align", "right"),
        ("줄 간격", lambda: ed.field("줄 간격").fill("1.8"), "lineHeight", 1.8), ("불투명도", lambda: ed.field("불투명도").fill("50"), "opacity", 0.5),
        ("영역 너비", lambda: ed.field("영역 너비").fill("400"), "w", 400 / 1080)]:
        c = changed(lambda: (act(), ed.settle()))
        v = ed.selected()[key]
        checks.append((label, c and v == want, v))
    rec.add("E08", "글꼴·굵기·정렬·줄 간격·불투명도·영역 너비", [], "각 속성을 한 번씩 변경", "변경 직후 픽셀과 상태 비교", "모두 미리보기에 반영된다", checks)

    # ── 실행 취소 ──
    depth = lambda: p.evaluate("async () => (await import('/js/history.js')).history.depth")
    d0, before = depth(), ed.doc()
    drag(-40, 80)
    moved = ed.doc()
    d1 = depth()
    p.keyboard.press("Control+z")
    ed.settle()
    undone = ed.doc() == before
    p.keyboard.press("Control+y")
    ed.settle()
    redone = ed.doc() == moved
    for i in range(70):
        p.evaluate("async i => { const s = await import('/js/state.js'); s.changeLayer(s.state.selectedId, {x: 0.3 + i / 500}); }", i)
    rec.add("E09", "실행 취소와 다시 실행", [], "드래그 1회, Ctrl+Z, Ctrl+Y, 변경 70회", "이력 개수와 문서 비교", "드래그는 이력 1개로 묶이고 이력은 50개를 넘지 않는다",
            [("드래그 1회 = 이력 1개", d1 - d0 == 1, d1 - d0), ("실행 취소로 드래그 전과 같아짐", undone), ("다시 실행", redone), ("이력 최대 50개", depth() == 50, depth())])

    # ── 레이어 ──
    e = Editor(browser, url)
    e.panel("layers")
    n0 = len(e.doc()["layers"])
    e.page.click("#quick-text")
    e.settle()
    added = e.selected()
    e.page.get_by_role("button", name="한 칸 뒤로").click()
    down = [l["id"] for l in e.doc()["layers"]].index(added["id"])
    e.page.locator(f'.layer[data-id="{added["id"]}"]').get_by_role("button", name="숨기기").click()
    hidden = not e.selected()["visible"]
    e.page.locator(f'.layer[data-id="{added["id"]}"]').get_by_role("button", name="보이기").click()
    e.page.locator(f'.layer[data-id="{added["id"]}"]').get_by_role("button", name="잠그기").click()
    locked = e.selected()["locked"]
    first = e.doc()["layers"][0]["id"]
    e.page.locator(f'.layer[data-id="{first}"]').drag_to(e.page.locator(".layer").first)
    e.settle()
    top = e.doc()["layers"][-1]["id"] == first
    e.page.get_by_role("button", name="복제", exact=True).click()
    e.settle()
    n2 = len(e.doc()["layers"])
    e.page.click("#delete-layer")
    e.settle()
    rec.add("E10", "레이어 추가·순서·숨김·잠금·복제·삭제", [], "버튼과 끌어 놓기", "조작 뒤 레이어 목록 비교", "각 조작이 해당 레이어에만 적용된다",
            [("추가", n2 - 1 == n0 + 1), ("한 칸 뒤로", down == n0 - 1, down), ("숨김", hidden), ("잠금", locked), ("끌어서 맨 앞으로", top), ("복제 뒤 삭제", len(e.doc()["layers"]) == n2 - 1)])
    e.close()

    # ── EXIF 방향과 GPS: 검사용 GPS 파일은 임시 폴더에만 만든다 ──
    e = Editor(browser, url)
    e.page.click("#start-blank")
    e.settle()
    e.upload(tmp / "gps-rotated.jpg")
    l = e.selected()
    size = e.page.evaluate("async id => { const a = (await import('/js/state.js')).state.assets.get(id); return [a.width, a.height]; }", l["assetId"])
    e.page.locator("#props").get_by_role("button", name="맞추기").click()
    e.settle()
    tl = e.pixel(150, 10)  # 시계 방향 90도로 돌리면 원본 왼쪽 아래(파랑)가 왼쪽 위로 온다
    e.save_new("GPS 검사")
    with e.page.expect_download() as d:
        e.page.locator(".tpl").get_by_role("button", name="JSON으로 내보내기").click()
    d.value.save_as(tmp / "gps.json")
    import base64
    raw = base64.b64decode(json.loads((tmp / "gps.json").read_text(encoding="utf-8"))["templates"][0]["assets"][0]["data"].split(",")[1])
    e.download(tmp / "gps.png")
    (tmp / "a.jpg").write_bytes(raw)
    src, kept, out = Image.open(tmp / "gps-rotated.jpg").getexif(), Image.open(tmp / "a.jpg").getexif(), Image.open(tmp / "gps.png")
    e.shot(rec.dir / "11-exif.png")
    rec.add("E11", "EXIF 방향 적용, 위치 정보 제거", ["T03-C28"], "방향 태그 6과 가짜 GPS를 넣은 1200×900 JPEG", "편집 화면·JSON 속 이미지·다운로드 PNG를 각각 열어 EXIF 확인",
            "세로로 바르게 보이고, 저장물 어디에도 EXIF·GPS가 없다",
            [("입력 파일에는 GPS가 있음", 0x8825 in src), ("900×1200으로 회전", size == [900, 1200], size), ("왼쪽 위가 파랑", tl[2] > 200 and tl[0] < 60, tl),
             ("JSON 속 이미지 EXIF 0개", len(kept) == 0 and b"SECRET" not in raw, dict(kept)), ("PNG EXIF·설명 0개", len(out.getexif()) == 0 and not out.info.get("exif") and b"SECRET" not in (tmp / "gps.png").read_bytes(), str(out.info))],
            ["11-exif.png"])
    e.close()

    # ── 잘못된 입력 ──
    e = Editor(browser, url)
    doc = e.doc()
    e.field("크기").fill("9999")
    e.field("크기").blur()
    same1, msg1 = e.doc() == doc, e.toast()
    e.page.fill("#prop-text", "가" * 2001)
    e.settle()
    same2, note = e.doc() == doc, e.page.inner_text("#text-note")
    e.page.fill("#prop-text", "<img src=x onerror=alert(1)>")
    e.settle()
    e.panel("layers")
    imgs = e.page.locator("#layer-list img").count()
    rec.add("E12", "범위를 벗어난 입력과 HTML 문구", ["T03-C16"], "크기 9999, 문구 2001자, <img onerror> 문구", "입력 뒤 문서와 안내 확인", "잘못된 값은 반영되지 않고 이유가 보인다. HTML은 글자로만 다뤄진다",
            [("크기는 이전 값 유지", same1 and "이전 값" in msg1, msg1), ("2001자는 반영하지 않고 안내", same2 and "반영하지 않았습니다" in note, note), ("HTML이 요소로 만들어지지 않음", imgs == 0 and not e.console, e.console)])

    # ── 저장 안 한 작업 교체 확인, 새로고침 복원 ──
    e.type_text("저장하지 않은 문구")
    doc = e.doc()
    e.panel("designs")
    e.page.click('[data-design="quote"]')
    title = e.page.inner_text("dialog h2")
    e.shot(rec.dir / "13-confirm.png")
    e.page.get_by_role("button", name="취소", exact=True).click()
    kept = e.doc() == doc
    e.page.click('[data-design="quote"]')
    e.page.get_by_role("button", name="저장하지 않고 열기").click()
    e.settle()
    swapped = e.doc() != doc
    e.page.click("#undo")
    e.settle()
    back = e.doc() == doc
    e.page.wait_for_timeout(900)
    e.reload()
    rec.add("E13", "저장하지 않은 작업 보호", ["T03-C16"], "문구를 바꾼 뒤 다른 디자인 선택, 새로고침", "확인 창·취소·실행 취소·새로고침 뒤 문서 비교", "확인 없이 작업이 사라지지 않는다",
            [("확인 창이 뜸", "저장하지 않은" in title, title), ("취소하면 그대로", kept), ("열기를 고르면 교체", swapped), ("실행 취소로 되돌아옴", back), ("새로고침 뒤에도 작업 유지", e.doc() == doc)], ["13-confirm.png"])
    e.close()

    # ── 핸들로 크기 조절, 꽉 찬 이미지 끌기, 파일 끌어다 놓기 ──
    e = Editor(browser, url)
    p = e.page

    def pull(sel, dx, dy, at=0.5):
        b = p.locator(sel).bounding_box()
        x, y = b["x"] + b["width"] * at, b["y"] + b["height"] / 2
        p.mouse.move(x, y)
        p.mouse.down()
        p.mouse.move(x + dx / 2, y + dy / 2, steps=3)
        p.mouse.move(x + dx, y + dy, steps=3)
        p.mouse.up()
        e.settle()
    a0, s0 = e.bounds(), e.selected()["fontSize"]
    pull(".h-e", -80, 0)
    a1, s1 = e.bounds(), e.selected()["fontSize"]
    pull(".h-se", -60, -60)
    a2, s2 = e.bounds(), e.selected()["fontSize"]
    p.evaluate("""async () => { const r = new Uint8Array(await (await new Promise(ok => { const c = document.createElement('canvas'); c.width = 900; c.height = 300;
        const x = c.getContext('2d'); x.fillStyle = '#f00'; x.fillRect(0, 0, 450, 300); x.fillStyle = '#00f'; x.fillRect(450, 0, 450, 300); c.toBlob(ok, 'image/png'); })).arrayBuffer());
        const dt = new DataTransfer(); dt.items.add(new File([r], 'dropped.png', {type: 'image/png'}));
        document.body.dispatchEvent(new DragEvent('drop', {dataTransfer: dt, bubbles: true, cancelable: true})); }""")
    p.wait_for_selector("#toasts .toast-success")
    e.settle()
    dropped = e.selected()
    pull("#canvas", 100, 0, at=0.03)  # 다른 레이어가 없는 왼쪽 빈 곳
    rec.add("E14", "핸들 크기 조절·이미지 끌기·끌어다 놓기", [], "오른쪽 핸들 -80px, 오른쪽 아래 핸들 (-60,-60), 900×300 PNG 놓기, 이미지 오른쪽으로 끌기", "조작 전후 영역과 속성 비교",
            "옆 핸들은 폭만, 모서리 핸들은 글자 크기까지 바꾸고 반대쪽 변은 고정된다. 놓은 파일이 추가되고 끌면 잘리는 위치가 바뀐다",
            [("옆 핸들: 폭만 줄고 왼쪽 고정", a1["w"] < a0["w"] - 100 and abs(a1["x"] - a0["x"]) < 0.5 and s1 == s0, [a0, a1]), ("모서리 핸들: 글자 크기도 줄고 왼쪽 위 고정", s2 < s1 and abs(a2["x"] - a1["x"]) < 0.5 and abs(a2["y"] - a1["y"]) < 0.5, [s1, s2, a2]),
             ("끌어다 놓은 이미지 추가", dropped["type"] == "image" and dropped["name"] == "dropped", dropped["name"]), ("이미지를 끌면 잘리는 위치 변경", e.selected()["offX"] > 0.1, e.selected()["offX"]), ("콘솔 오류 없음", not e.console, e.console)])

    # ── 이름을 쓰고 Enter로 저장 ──
    e.clear_toasts()
    p.keyboard.press("Control+s")
    p.fill("#tpl-name", "엔터로 저장")
    p.keyboard.press("Enter")
    p.wait_for_timeout(700)  # 저장은 바로 끝나야 한다
    got = [t["name"] for t in e.templates()]
    rec.add("E15", "저장 창에서 Enter로 저장", [], "Ctrl+S → 이름 입력 → Enter", "저장소 확인", "저장 버튼을 누른 것과 같이 저장된다", [("저장됨", got == ["엔터로 저장"], got)])
    e.close()

    # ── 편집하지 않고 새로고침했을 때의 저장 표시 ──
    e = Editor(browser, url)
    label = lambda: e.page.inner_text("#save-state")
    e.page.wait_for_timeout(900)
    e.reload()
    fresh = label()
    e.save_new("새로고침 표시")
    e.page.wait_for_timeout(900)
    e.reload()
    saved = label()
    e.page.click("#quick-text")
    e.page.wait_for_timeout(900)
    e.reload()
    rec.add("E16", "새로고침 뒤 저장 표시", [], "편집 없이 새로고침 / 저장 후 새로고침 / 편집 후 새로고침", "상단 저장 표시 확인", "바꾼 것이 없으면 변경 표시가 없고, 바꿨을 때만 나온다",
            [("편집 없음: 표시 없음", fresh == "", fresh), ("저장 직후: 저장됨", saved == "템플릿에 저장됨", saved), ("편집함: 변경 있음", "변경 있음" in label(), label())])
    e.close()

    # ── 앱 파일 하나를 못 받았을 때 ──
    e = Editor(browser, url)
    e.page.route("**/js/text.js", lambda r: r.abort())
    e.page.reload()
    e.page.wait_for_timeout(1200)
    box = e.page.locator(".boot-message")
    said = box.inner_text() if box.count() else "빈 화면"
    e.shot(rec.dir / "17-load-failed.png")
    e.page.unroute("**/js/text.js")
    if box.count():
        box.get_by_role("button", name="새로고침").click()
    e.page.wait_for_selector("html[data-ready]", state="attached", timeout=10000)
    rec.add("E17", "앱 파일을 받지 못했을 때 안내", [], "js/text.js 요청을 끊고 접속 → 연결 복구 후 새로고침 버튼", "화면 문구와 재시도 결과 확인", "빈 화면 대신 이유와 새로고침 버튼이 나오고, 누르면 앱이 열린다",
            [("이유 안내", "받지 못했습니다" in said, said), ("새로고침 버튼으로 복구", True)], ["17-load-failed.png"])
    e.close()
    ed.close()
