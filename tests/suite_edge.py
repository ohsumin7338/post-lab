"""극단 입력 12건 (T03-C09, C10, C14, C16). 예상 결과는 cases/edge-cases.json에 먼저 적어 두었다."""
import json
import pathlib
import tempfile

from PIL import Image

import make_fixtures
from harness import FIX, ROOT, Editor

CASES = {c["id"]: c for c in json.loads((ROOT / "tests/cases/edge-cases.json").read_text(encoding="utf-8"))["cases"]}
SENTENCE = "작은 아이디어를 기록하고 친구들과 나누면 내일의 우리가 조금 더 멀리 갈 수 있습니다 "
HANGUL500 = (SENTENCE * 20)[:500]
NOSPACE = ("오늘의기록이내일의성장을만든다함께시작하는새로운도전" * 6)[:120]
MIXED = "POST LAB 2027 봄학기 Creative Studio에서 3월 15일 18:30 OPEN! portfolio 100% 완성"
# 1차 검사 뒤에 더한 입력: 같은 2번·3번·5번 사례를 더 까다롭게 본다
NOSPACE_PUNCT = ("오늘의기록이내일의성장을만든다.함께시작하는새로운도전!준비됐나요?" * 4)[:120]
MIXED_NOSPACE = "POSTLAB봄학기에시작하는Creative워크숍과portfolio전시회그리고Startup발표회를2027년3월에"
MULTI = "첫째 줄\n\n셋째 줄입니다\n   들여쓴 넷째 줄\n다섯째 줄"
EMOJI = ["👨‍👩‍👧‍👦", "🇰🇷", "👍🏽", "1️⃣", "❤️‍🔥", "🏳️‍🌈"]


def strip(s):
    return "".join(s.split())


def others(doc, sel):
    return [l for l in doc["layers"] if l["id"] != sel["id"]]


def run(browser, url, rec):
    tmp = pathlib.Path(tempfile.mkdtemp())
    make_fixtures.build_heavy(tmp)

    def add(n, checks, method, ev):
        c = CASES[n]
        crit = ["T03-C14"] + (["T03-C16"] if n in (1, 6) else ["T03-C09", "T03-C10", "T03-C16"] if n >= 10 else [])
        rec.add(n, c["name"], crit, c["input"], method, c["expected"], checks, ev)

    # ── 문구 6건 ──
    def text_case(n, text, check, method="문구 입력칸에 입력한 뒤 줄바꿈 결과·레이어·미리보기를 확인"):
        ed = Editor(browser, url)
        before = ed.doc()
        sel = ed.selected()
        ed.type_text(text)
        ev = [f"case{n:02}.png"]
        ed.shot(rec.dir / ev[0])
        checks = [("입력한 문구가 그대로 저장됨", ed.selected()["text"] == text, f"{len(ed.selected()['text'])}자"),
                  ("다른 레이어가 바뀌지 않음", others(ed.doc(), sel) == others(before, sel), f"{len(ed.doc()['layers'])}개 레이어")]
        checks += check(ed, sel, ev)
        checks.append(("콘솔 오류 없음", not ed.console, ed.console))
        add(n, checks, method, ev)
        ed.close()

    def wrapped(ed, text):
        lay = ed.lines()
        wide = max(l["width"] for l in lay["lines"])
        return [("빠진 글자 없음", strip("".join(l["text"] for l in lay["lines"])) == strip(text), f"{len(lay['lines'])}줄"),
                ("모든 줄이 문구 영역 너비 안", wide <= lay["boxW"] + 0.5, f"가장 긴 줄 {wide:.0f}px / 영역 {lay['boxW']:.0f}px")]

    def c1(ed, sel, ev):
        out = wrapped(ed, HANGUL500)
        warn = ed.page.locator("#overflow-warn")
        out.append(("넘침 경고가 보임", warn.is_visible(), warn.inner_text() if warn.is_visible() else "없음"))
        if warn.is_visible():
            ed.page.click("#fit-text")
            ed.settle()
            b = ed.bounds()
            out.append(("자동 맞춤 뒤 캔버스 안에 들어옴", b["x"] >= 0 and b["y"] >= 0 and b["x"] + b["w"] <= 1080 and b["y"] + b["h"] <= 1080,
                        f"글자 크기 {ed.selected()['fontSize']}px, 세로 {b['y']:.0f}~{b['y'] + b['h']:.0f}px"))
            out.append(("자동 맞춤 뒤에도 500자 유지", ed.selected()["text"] == HANGUL500, ""))
            out.append(("자동 맞춤 뒤 경고가 사라짐", not warn.is_visible(), ""))
            ev.append("case01-fit.png")
            ed.shot(rec.dir / ev[-1])
        return out

    def c3(ed, sel, ev):
        ls = [l["text"] for l in ed.lines()["lines"]]
        cut = [w for w in MIXED.split() if not any(w in l for l in ls)]
        out = wrapped(ed, MIXED) + [("단어가 줄 사이에서 잘리지 않음", not cut, cut or ls)]
        ed.type_text(MIXED_NOSPACE)
        ev.append("case03-nospace.png")
        ed.shot(rec.dir / ev[-1])
        ls = [l["text"] for l in ed.lines()["lines"]]
        cut = [w for w in ("POSTLAB", "Creative", "portfolio", "Startup", "2027") if not any(w in l for l in ls)]
        return out + wrapped(ed, MIXED_NOSPACE) + [("한글과 붙여 쓴 영문 단어·숫자도 잘리지 않음", not cut, f"잘린 단어 {cut}, 줄 {ls}")]

    def c4(ed, sel, ev):
        ls = [l["text"] for l in ed.lines()["lines"]]
        return [("직접 넣은 줄바꿈 그대로 5줄", ls == MULTI.split("\n"), ls)]

    def c5(ed, sel, ev):
        ls = [l["text"] for l in ed.lines()["lines"]]
        rest = "".join(ls)
        for e in sorted(EMOJI, key=len, reverse=True):
            rest = rest.replace(e, "")
        whole = []
        for line in ls:
            for e in sorted(EMOJI, key=len, reverse=True):
                line = line.replace(e, "")
            whole.append(line == "")
        return wrapped(ed, "".join(EMOJI) * 4) + [("여러 줄로 나뉨", len(ls) > 1, f"{len(ls)}줄"), ("줄 끝에서 쪼개진 이모지 없음", all(whole), ls),
                                                  ("국기 이모지가 그림으로 그려짐(글자 KR이 아님)", flag_in_color(ed), "흰 글자로만 그려지면 실패")]

    def flag_in_color(ed):
        return ed.page.evaluate("""async () => { const {FONTS} = await import('/js/config.js');
          const c = document.createElement('canvas'); c.width = c.height = 80; const x = c.getContext('2d');
          x.font = `60px ${FONTS.sans.stack}`; x.fillText('🇰🇷', 2, 60); const d = x.getImageData(0, 0, 80, 80).data;
          for (let i = 0; i < d.length; i += 4) if (d[i + 3] > 200 && Math.abs(d[i] - d[i + 2]) > 60) return true; return false; }""")

    def c6(ed, sel, ev):
        ed.panel("layers")
        out = [("레이어 목록에 (빈 문구)로 남음", ed.page.locator("#layer-list").get_by_text("(빈 문구)").count() == 1, "")]
        ed.shot(rec.dir / ev[0])
        name = ed.download(rec.dir / "case06-download.png")
        ev.append("case06-download.png")
        out.append(("빈 문구 상태로 다운로드됨", Image.open(rec.dir / "case06-download.png").size == (1080, 1080), name))
        ed.type_text("다시 입력")
        out.append(("다시 입력할 수 있음", ed.selected()["text"] == "다시 입력", ""))
        return out

    def c2(ed, sel, ev):
        out = wrapped(ed, NOSPACE)
        ed.type_text(NOSPACE_PUNCT)
        ev.append("case02-punctuation.png")
        ed.shot(rec.dir / ev[-1])
        ls = [l["text"] for l in ed.lines()["lines"]]
        return out + wrapped(ed, NOSPACE_PUNCT) + [("문장부호가 줄 첫머리로 밀리지 않음", not any(l[0] in ".!?" for l in ls), ls)]

    text_case(1, HANGUL500, c1)
    text_case(2, NOSPACE, c2)
    text_case(3, MIXED, c3)
    text_case(4, MULTI, c4)
    text_case(5, "".join(EMOJI) * 4, c5)
    text_case(6, "", c6)

    # ── 이미지 3건: 눈금 이미지의 귀퉁이 색과 원 모양으로 잘림·찌그러짐을 확인 ──
    def image_case(n, file, check):
        ed = Editor(browser, url)
        ed.panel("designs")
        ed.page.click("#start-blank")
        ed.settle()
        msg = ed.upload(FIX / file)
        ev = [f"case{n:02}.png"]
        ed.shot(rec.dir / ev[0])
        l = ed.selected()
        checks = [("이미지 레이어가 추가됨", bool(l) and l["type"] == "image", msg)] + check(ed, ev)
        checks.append(("콘솔 오류 없음", not ed.console, ed.console))
        add(n, checks, "빈 캔버스에 실제 파일 선택으로 불러온 뒤 미리보기 픽셀을 확인", ev)
        ed.close()

    def opaque(ed):
        px = ed.preview_pixels()
        white = sum(px[i:i + 3] == b"\xff\xff\xff" for i in range(0, len(px), 4 * 997))
        return white == 0

    near = lambda p, c, t=24: all(abs(a - b) <= t for a, b in zip(p, c))

    def round_check(ed, x0, x1):
        """가운데 주황 원의 가로·세로 길이가 같으면 찌그러지지 않은 것"""
        im = Image.frombytes("RGBA", (1080, 1080), ed.preview_pixels()).convert("RGB")
        hor = sum(near(im.getpixel((x, 540)), (255, 90, 43)) for x in range(1080))
        ver = sum(near(im.getpixel((540, y)), (255, 90, 43)) for y in range(1080))
        return hor, ver

    def c7(ed, ev):
        h, v = round_check(ed, 0, 0)
        out = [("빈틈 없이 채움", opaque(ed), ""), ("가로세로 비율 유지", abs(h - v) <= 6, f"원 가로 {h}px, 세로 {v}px")]
        mid = ed.pixel(20, 20)
        ed.set_num("가로 위치", 100)
        left = ed.pixel(20, 20)
        out.append(("가로 위치를 끝까지 옮기면 왼쪽 끝(빨강)이 보임", near(left, (255, 0, 0)), f"{mid} → {left}"))
        out.append(("옮긴 뒤에도 빈틈 없음", opaque(ed), ""))
        ev.append("case07-moved.png")
        ed.shot(rec.dir / ev[-1])
        return out

    def c8(ed, ev):
        h, v = round_check(ed, 0, 0)
        out = [("빈틈 없이 채움", opaque(ed), ""), ("가로세로 비율 유지", abs(h - v) <= 6, f"원 가로 {h}px, 세로 {v}px")]
        ed.page.locator("#props").get_by_role("button", name="맞추기").click()
        ed.settle()
        corners = [ed.pixel(x, y) for x, y in [(480, 5), (600, 5), (480, 1074), (600, 1074)]]
        want = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0)]
        out.append(("맞추기: 네 귀퉁이가 모두 보임", all(near(a, b) for a, b in zip(corners, want)), corners))
        out.append(("맞추기: 남는 곳은 배경색", ed.pixel(100, 540)[:3] == [255, 255, 255], ed.pixel(100, 540)))
        ev.append("case08-contain.png")
        ed.shot(rec.dir / ev[-1])
        return out

    def c9(ed, ev):
        ed.panel("background")
        ed.page.locator("#panel").get_by_role("button", name="배경색 #FFC928").click()
        ed.settle()
        bg = [255, 201, 40, 255]
        out = [("투명한 곳에 배경색이 보임", ed.pixel(60, 60) == bg, ed.pixel(60, 60)), ("가운데 그림이 보임", near(ed.pixel(540, 540), (255, 90, 43)), ed.pixel(540, 540))]
        ed.set_num("밝기", -60)
        out += [("어둡게 해도 투명한 곳은 그대로", ed.pixel(60, 60) == bg, ed.pixel(60, 60)), ("그림은 어두워짐", sum(ed.pixel(540, 540)[:3]) < 200, ed.pixel(540, 540))]
        ev.append("case09-dark.png")
        ed.shot(rec.dir / ev[-1])
        return out

    image_case(7, "wide-4000x500.jpg", c7)
    image_case(8, "tall-500x4000.png", c8)
    image_case(9, "transparent.png", c9)

    # ── 거부해야 하는 파일 3건: 작업과 저장된 템플릿이 그대로인지 내용까지 비교 ──
    def reject_case(n, files, want):
        ed = Editor(browser, url)
        ed.upload(FIX / "photo.png")
        ed.save_new("보존 확인용")
        ed.type_text("거부 검사 전에 쓰던 문구") if ed.page.locator("#prop-text").count() else ed.panel("images")
        doc, tpl = ed.doc(), ed.templates()
        checks, ev = [], []
        for i, (path, word) in enumerate(files):
            msg = ed.upload(path)
            inline = ed.page.locator("#image-error")
            checks.append((f"{path.name} 거부와 이유 표시", "불러오지 못했습니다" in msg and word in msg, msg))
            if i == 0:
                checks.append(("패널에도 이유가 남음", inline.is_visible() and word in inline.inner_text(), ""))
            ev.append(f"case{n:02}-{path.name.replace('.', '-')}.png")
            ed.shot(rec.dir / ev[-1])
            same = ed.doc() == doc
            checks.append((f"{path.name} 이후 작업 내용 그대로", same, f"레이어 {len(ed.doc()['layers'])}개"))
            if not same:  # 다음 파일을 같은 조건에서 검사하기 위해 되돌린다
                ed.page.click("#undo")
                ed.settle()
        checks += [("저장된 템플릿의 ID·내용 그대로", ed.templates() == tpl, f"{len(tpl)}개"), ("콘솔 오류 없음", not ed.console, ed.console)]
        add(n, checks, want, ev)
        ed.close()

    how = "이미지를 넣고 템플릿을 저장한 상태에서 파일을 하나씩 불러와 알림·문서·저장소를 전후 비교"
    reject_case(10, [(FIX / "unsupported.gif", "GIF"), (FIX / "unsupported.svg", "SVG"), (FIX / "unsupported.webp", "WEBP"),
                     (FIX / "unsupported.pdf", "PDF"), (FIX / "gif-renamed.png", "GIF"), (FIX / "text-renamed.png", "PNG 또는 JPEG")], how)
    reject_case(11, [(FIX / f, "손상") for f in ("broken-truncated.png", "broken-data.png", "broken-truncated.jpg", "broken-header-only.jpg")], how)
    reject_case(12, [(tmp / "over-20mb.png", "20.0MB"), (tmp / "over-8192px.png", "8192px"), (tmp / "over-24mp.png", "24백만")], how)
