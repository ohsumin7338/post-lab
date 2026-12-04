"""완성 예제 3장을 실제 편집기 화면을 조작해 만든다(브라우저 자동 조작).

  python tools/make_art.py && python tools/make_examples.py  → examples/
결과: PNG 3장(다운로드 버튼으로 받은 파일), 이어서 편집할 수 있는 JSON 3개, 편집 화면 캡처
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))
from harness import Editor, app  # noqa: E402

OUT = ROOT / "examples"
NOTE = "Claude Code가 tools/make_art.py 코드로 그린 그림. 외부 원본 없음"

# (버튼, 문구, {숫자 속성}, 색, 정렬, 글꼴, 굵기)
PIECES = [
    ("1_recruit_1x1", "모집 카드 예제", "1:1", "#CBE9DA", "summit.png", {}, [
        ("title", "새로운 도전,\n함께 시작해요.", {"크기": 120, "줄 간격": 1.16, "자간": -4, "영역 너비": 936, "X": 72, "Y": 128}, "#201D32", "sans", "900"),
        ("body", "2027 봄 신입 부원 모집", {"크기": 40, "영역 너비": 700, "X": 72, "Y": 60}, "#2444E0", "sans", "700"),
        ("body", "지원 기간\n3월 2일 – 3월 15일", {"크기": 34, "줄 간격": 1.4, "영역 너비": 420, "X": 72, "Y": 940}, "#FFFFFF", "sans", "500"),
    ]),
    ("2_event_4x5", "행사 카드 예제", "4:5", "#FFC928", "growing-dots.png", {}, [
        ("title", "작은 아이디어가\n만드는 큰 변화.", {"크기": 128, "줄 간격": 1.16, "자간": -4, "영역 너비": 936, "X": 72, "Y": 800}, "#201D32", "sans", "900"),
        ("title", "IDEA DAY", {"크기": 96, "줄 간격": 1.1, "자간": 0, "영역 너비": 420, "X": 72, "Y": 68}, "#201D32", "display", "300"),
        ("body", "5월 20일 오후 2시, 학생회관 대강당", {"크기": 40, "영역 너비": 936, "X": 72, "Y": 1150}, "#201D32", "sans", "700"),
        ("body", "누구나 5분 동안 아이디어를 발표할 수 있어요", {"크기": 34, "영역 너비": 936, "X": 72, "Y": 1216}, "#201D32", "sans", "500"),
    ]),
    ("3_story_9x16", "명언 스토리 예제", "9:16", "#0A3440", "night-hill.jpg", {}, [
        ("serif", "오늘의 기록이\n내일의 성장을\n만든다.", {"크기": 136, "줄 간격": 1.36, "자간": -4, "영역 너비": 900, "X": 90, "Y": 420}, "#FFFFFF", "serif", "700"),
        ("body", "하루 한 줄 기록하기", {"크기": 42, "영역 너비": 900, "X": 90, "Y": 1020}, "#FFE3A6", "sans", "500"),
    ]),
]


def make(ed, key, name, ratio, bg, art, img, texts):
    p = ed.page
    ed.panel("designs")
    p.click("#start-blank")
    ed.settle()
    ed.ratio(ratio)
    ed.panel("background")
    p.locator("#panel").get_by_label("배경색", exact=True).fill(bg)
    print(" ", ed.upload(OUT / "source" / art))
    for k, v in img.items():
        ed.set_num(k, v)
    p.locator("#props").get_by_label("출처 구분").select_option("ai")
    p.locator("#props").get_by_label("허가 근거·메모").fill(NOTE)
    for btn, text, nums, color, font, weight in texts:
        ed.panel("texts")
        p.click(f"#add-{btn}")
        ed.settle()
        ed.type_text(text)
        ed.field("글꼴").select_option(font)
        ed.field("굵기").select_option(weight)
        p.get_by_role("button", name="왼쪽 정렬", exact=True).click()
        ed.field("색상").fill(color)
        for k, v in nums.items():
            ed.set_num(k, v)
    ed.save_new(name)
    ed.clear_toasts()
    ed.shot(OUT / "source" / f"{key}_editor.png")
    with p.expect_download() as d:
        p.get_by_role("button", name=f"{name} JSON으로 내보내기").click()
    d.value.save_as(OUT / f"{key}.postlab.json")
    print(" ", ed.download(OUT / f"{key}.png"), "→", f"{key}.png")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    with app() as (browser, url):
        for piece in PIECES:
            ed = Editor(browser, url)
            make(ed, *piece)
            assert not ed.console, ed.console
            ed.close()
