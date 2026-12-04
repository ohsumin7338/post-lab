"""완성 예제에 넣을 원본 그림 3장을 코드로 그린다. 외부 사진·그림을 쓰지 않는다.

  python tools/make_art.py  → examples/source/
"""
import math
import pathlib
import random

from PIL import Image, ImageDraw

OUT = pathlib.Path(__file__).resolve().parent.parent / "examples" / "source"
S = 2  # 두 배로 그린 뒤 줄여 가장자리를 매끈하게 한다


def canvas(w, h, color):
    im = Image.new("RGBA", (w * S, h * S), color)
    return im, ImageDraw.Draw(im)


def save(im, name, **kw):
    im = im.resize((im.width // S, im.height // S), Image.LANCZOS)
    if name.endswith(".jpg"):
        im = im.convert("RGB")
    im.save(OUT / name, **kw)
    print(name, im.size)


def poly(d, pts, fill):
    d.polygon([(x * S, y * S) for x, y in pts], fill=fill)


def circle(d, x, y, r, fill):
    d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=fill)


def summit():
    """1:1 모집 카드: 산꼭대기의 깃발"""
    im, d = canvas(1440, 1440, "#CBE9DA")
    k = 50  # 제목과 깃발 사이 간격
    circle(d, 1090, 790 + k, 190, "#FFC928")
    poly(d, [(0, 1180), (330, 830 + k), (560, 1060 + k), (760, 900 + k), (1440, 1300), (1440, 1440), (0, 1440)], "#7FA8F5")
    poly(d, [(250, 1440), (880, 690 + k), (1440, 1330 + k), (1440, 1440)], "#2444E0")
    poly(d, [(880, 690 + k), (765, 827 + k), (850, 800 + k), (905, 862 + k), (962, 800 + k), (1000, 827 + k)], "#FFFFFF")
    poly(d, [(0, 1440), (0, 1300), (300, 1180), (760, 1440)], "#162C96")
    d.line([(880 * S, (696 + k) * S), (880 * S, (540 + k) * S)], fill="#201D32", width=9 * S)
    poly(d, [(884, 540 + k), (1010, 582 + k), (884, 624 + k)], "#FF5A2B")
    save(im, "summit.png")


def growing_dots():
    """4:5 행사 카드: 작은 점이 커지는 망점. 배경이 투명한 PNG"""
    im, d = canvas(1080, 1350, (0, 0, 0, 0))
    step = 72
    for j in range(20):
        for i in range(17):
            x = i * step + (step / 2 if j % 2 else 0) - 20
            y = j * step * 0.87 + 10
            t = (x / 1080) * 0.75 + (1 - y / 830) * 0.45
            r = max(0, min(1, t)) ** 1.8 * 44
            # 문구가 놓일 자리(왼쪽 위 행사 이름, 아래쪽 제목)는 비워 둔다
            if y < 760 and r > 2.5 and not (x < 500 and y < 215):
                circle(d, x, y, r, "#FF5A2B")
    save(im, "growing-dots.png")


def night():
    """9:16 스토리: 불 켜진 작은 집이 있는 밤 언덕"""
    w, h = 1080, 1920
    im, d = canvas(w, h, "#000")
    top, mid, low = (7, 35, 48), (23, 92, 96), (245, 190, 120)
    for y in range(h * S):
        t = y / (h * S) / 0.8
        a, b, k = (top, mid, t / 0.7) if t < 0.7 else (mid, low, min(1, (t - 0.7) / 0.3))
        d.line([(0, y), (w * S, y)], fill=tuple(round(p + (q - p) * k) for p, q in zip(a, b)))
    rnd = random.Random(11)
    for _ in range(90):
        x, y, r = rnd.uniform(0, w), rnd.uniform(0, 1050), rnd.choice([1.5, 2, 2, 3])
        if not (60 < x < 920 and y > 400):  # 문구 자리는 비워 둔다
            circle(d, x, y, r, "#F8EBCB")
    circle(d, 850, 250, 84, "#FFE3A6")

    def hill(base, amp, freq, phase, color):
        pts = [(x, base + amp * math.sin(x / w * math.pi * freq + phase)) for x in range(0, w + 11, 10)]
        poly(d, [*pts, (w, h), (0, h)], color)
    hill(1440, 70, 1.6, 0.4, "#2E7A72")
    hill(1560, 80, 1.3, 2.4, "#155257")
    hill(1700, 60, 1.1, 0.2, "#0A3440")
    poly(d, [(700, 1560), (700, 1480), (760, 1425), (820, 1480), (820, 1560)], "#0A3440")
    poly(d, [(686, 1486), (760, 1416), (834, 1486)], "#06222C")
    poly(d, [(742, 1490), (782, 1490), (782, 1530), (742, 1530)], "#FFD36B")
    save(im, "night-hill.jpg", quality=93)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    summit()
    growing_dots()
    night()
