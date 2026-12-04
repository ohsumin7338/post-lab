"""CARD 2 미리보기와 다운로드 파일의 일치 (T03-C11~C13)

화면 Canvas의 픽셀과, 실제로 내려받아 디스크에 저장된 PNG를 디코딩한 픽셀을 전부 비교한다.
"""
import numpy as np
from PIL import Image, ImageDraw

from harness import FIX, Editor

PROBE = "가장자리 검사 ABC 123\n줄바꿈이 같은 곳에서 일어나는지 보는 긴 문장입니다 preview와 download가 같아야 합니다"
EDGES = [("왼쪽위", 0, 0, "left"), ("오른쪽위", 1, 0, "right"), ("왼쪽아래", 0, 1, "left"), ("오른쪽아래", 1, 1, "right")]


def run(browser, url, rec):
    for crit, ratio, (w, h) in (("T03-C11", "1:1", (1080, 1080)), ("T03-C12", "4:5", (1080, 1350)), ("T03-C13", "9:16", (1080, 1920))):
        key = ratio.replace(":", "x")
        ed = Editor(browser, url)
        p = ed.page
        p.click("#start-blank")
        ed.settle()
        ed.ratio(ratio)
        ed.upload(FIX / "photo.jpg")
        ed.set_num("확대", 130)
        ed.set_num("가로 위치", 35)
        ed.set_num("세로 위치", -60)
        ed.set_num("밝기", -25)
        # 네 귀퉁이에 딱 붙인 문구: 가장자리가 한쪽만 잘리면 바로 드러난다
        ed.panel("texts")
        for text, ex, ey, align in EDGES:
            p.click("#add-sub")
            ed.type_text(text)
            p.get_by_role("button", name={"left": "왼쪽 정렬", "right": "오른쪽 정렬"}[align], exact=True).click()
            ed.set_num("영역 너비", 400)
            hh = ed.bounds()["h"]
            ed.set_num("X", 0 if ex == 0 else w - 400)
            ed.set_num("Y", 0 if ey == 0 else round(h - hh))
        p.click("#add-sub")
        ed.type_text(PROBE)
        ed.set_num("영역 너비", 760)
        ed.set_num("줄 간격", 1.45)
        ed.set_num("불투명도", 85)
        p.get_by_role("button", name="캔버스 가로 중앙").click()
        p.get_by_role("button", name="캔버스 세로 중앙").click()
        ed.settle()
        lines = [l["text"] for l in ed.lines()["lines"]]

        # 선택 테두리가 보이는 상태에서 그대로 내려받는다
        sel_visible = p.locator("#selection").is_visible()
        ed.shot(rec.dir / f"{key}-screen.png")
        ed.preview_png(rec.dir / f"{key}-preview.png")
        prev = np.frombuffer(ed.preview_pixels(), np.uint8).reshape(h, w, 4)
        name = ed.download(rec.dir / f"{key}-download.png")
        im = Image.open(rec.dir / f"{key}-download.png")
        size = im.size
        down = np.asarray(im.convert("RGBA"))
        same = down.shape == prev.shape
        diff = np.abs(down.astype(int) - prev.astype(int)) if same else None
        bad = int((diff.max(axis=2) > 0).sum()) if same else -1

        # 화면에 보이는 축소 이미지도 다운로드 파일과 같은 배치인지 본다
        box = p.locator("#canvas").bounding_box()
        p.evaluate("() => { document.querySelector('#overlay').style.visibility = 'hidden'; document.querySelector('#toasts').replaceChildren(); }")
        p.screenshot(path=str(rec.dir / f"{key}-canvas-on-screen.png"), clip=box)
        shown = np.asarray(Image.open(rec.dir / f"{key}-canvas-on-screen.png").convert("RGB"))
        small = np.asarray(im.convert("RGB").resize((shown.shape[1], shown.shape[0]), Image.LANCZOS))
        screen_gap = float(np.abs(shown.astype(int) - small.astype(int)).mean())

        # 나란히 비교한 그림: 미리보기 | 다운로드 | 차이(같으면 검정)
        th = 640
        tw = round(th * w / h)
        sheet = Image.new("RGB", (tw * 3 + 80, th + 40), "white")
        d = Image.fromarray(np.clip(diff[..., :3] * 8, 0, 255).astype(np.uint8)) if same else Image.new("RGB", (w, h), "red")
        for i, (label, pic) in enumerate((("PREVIEW", Image.fromarray(prev)), ("DOWNLOAD", im), ("DIFF x8", d))):
            sheet.paste(pic.convert("RGB").resize((tw, th), Image.LANCZOS), (20 + i * (tw + 20), 30))
            ImageDraw.Draw(sheet).text((20 + i * (tw + 20), 10), f"{label} {w}x{h}", fill="black")
        sheet.save(rec.dir / f"{key}-compare.png")

        rec.add(f"P-{key}", f"{ratio} 미리보기와 다운로드 일치", [crit],
                f"photo.jpg(확대 130%, 위치 35/-60, 밝기 -25) + 네 귀퉁이 문구 + 줄바꿈 검사 문구", "화면 Canvas 픽셀과 내려받은 PNG의 디코딩 픽셀을 전부 비교하고, 화면 스크린샷과도 대조",
                f"{w}×{h}px PNG이고 모든 픽셀이 같다. 선택 테두리는 파일에 없다",
                [("파일 크기", size == (w, h) and im.format == "PNG", f"{size[0]}×{size[1]} {im.format} ({name})"), ("다른 픽셀 0개", bad == 0, f"{bad} / {w * h:,}"),
                 ("검사 문구가 여러 줄로 자동 줄바꿈됨", len(lines) >= 4, lines), ("내려받을 때 선택 테두리가 화면에 있었음(파일에는 없음)", sel_visible and bad == 0),
                 ("화면 스크린샷과 배치 일치(평균 차이 3 미만)", screen_gap < 3, f"{screen_gap:.2f} / 255"), ("콘솔 오류 없음", not ed.console, ed.console)],
                [f"{key}-screen.png", f"{key}-preview.png", f"{key}-download.png", f"{key}-compare.png"])
        ed.close()

    # ── 화면비를 바꿨다 돌아오면 그대로인지 ──
    ed = Editor(browser, url)
    ed.upload(FIX / "photo.png")
    ed.set_num("가로 위치", 80)
    doc, px = ed.doc(), ed.preview_pixels()
    crops = {}
    for r in ("4:5", "9:16", "1:1"):
        ed.ratio(r)
        crops[r] = ed.selected()["offX"]
    rec.add("P-ratio", "화면비 왕복", [], "1:1 → 4:5 → 9:16 → 1:1", "문서와 픽셀을 처음과 비교", "이미지 초점이 유지되고 돌아오면 처음과 같다",
            [("초점(가로 위치 80%) 유지", set(crops.values()) == {0.8}, crops), ("문서 동일", ed.doc() == doc), ("픽셀 동일", ed.preview_pixels() == px)])
    ed.close()
