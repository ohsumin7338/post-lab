"""검사용 파일을 만든다. 전부 코드로 그린 도형이며 외부 자료를 쓰지 않는다.

  python tests/make_fixtures.py          → tests/fixtures/ (저장소에 포함)
run_tests.py는 용량이 크거나 일부러 GPS를 넣은 파일을 임시 폴더에만 만든다.
"""
import io
import pathlib
import random
import sys

from PIL import Image, ImageDraw

FIX = pathlib.Path(__file__).resolve().parent / "fixtures"


def grid(w, h, step=100):
    """네 귀퉁이 색이 다른 눈금 이미지. 잘림·뒤집힘·찌그러짐을 눈과 픽셀로 확인할 수 있다."""
    im = Image.new("RGB", (w, h), "#CBE9DA")
    d = ImageDraw.Draw(im)
    for x in range(0, w, step):
        d.line([(x, 0), (x, h)], fill="#0B6E5B", width=3)
    for y in range(0, h, step):
        d.line([(0, y), (w, y)], fill="#0B6E5B", width=3)
    c = min(w, h) // 4
    for (x, y), col in zip([(0, 0), (w - c, 0), (0, h - c), (w - c, h - c)], ["#FF0000", "#00FF00", "#0000FF", "#FFFF00"]):
        d.rectangle([x, y, x + c - 1, y + c - 1], fill=col)
    r = min(w, h) // 3
    d.ellipse([w // 2 - r, h // 2 - r, w // 2 + r, h // 2 + r], fill="#FF5A2B")
    return im


def data(im, fmt, **kw):
    b = io.BytesIO()
    im.save(b, fmt, **kw)
    return b.getvalue()


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    put = lambda name, b: (out / name).write_bytes(b)
    base = grid(1200, 900)
    png, jpg = data(base, "PNG"), data(base, "JPEG", quality=90)
    put("photo.png", png)
    put("photo.jpg", jpg)
    put("wide-4000x500.jpg", data(grid(4000, 500), "JPEG", quality=85))
    put("tall-500x4000.png", data(grid(500, 4000), "PNG"))
    t = Image.new("RGBA", (800, 800), (0, 0, 0, 0))
    ImageDraw.Draw(t).ellipse([200, 200, 600, 600], fill=(255, 90, 43, 255))
    put("transparent.png", data(t, "PNG"))
    # 지원하지 않는 형식
    small = grid(300, 300)
    gif = data(small, "GIF")
    put("unsupported.gif", gif)
    put("unsupported.webp", data(small, "WEBP"))
    put("unsupported.svg", b'<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"><rect width="10" height="10"/></svg>')
    put("unsupported.pdf", b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n")
    put("gif-renamed.png", gif)
    put("text-renamed.png", "이미지가 아닙니다".encode())
    # 손상된 파일
    put("broken-truncated.png", png[: len(png) // 2])
    mid = bytearray(png)
    rnd = random.Random(3)
    for i in range(len(png) // 2, len(png) // 2 + 60):
        mid[i] = rnd.randrange(256)
    put("broken-data.png", bytes(mid))
    put("broken-truncated.jpg", jpg[: len(jpg) // 2])
    put("broken-header-only.jpg", jpg[:200])


def build_heavy(out):
    """임시 폴더 전용: 큰 파일과 GPS가 든 파일"""
    noise = Image.frombytes("RGB", (2800, 2700), random.Random(1).randbytes(2800 * 2700 * 3))
    (out / "over-20mb.png").write_bytes(data(noise, "PNG", compress_level=0))
    (out / "over-8192px.png").write_bytes(data(Image.new("RGB", (8200, 100), "#7254E8"), "PNG"))
    (out / "over-24mp.png").write_bytes(data(Image.new("RGB", (5000, 5000), "#7254E8"), "PNG"))
    # 세로로 찍은 사진처럼 방향 태그 6과 가짜 GPS를 넣은 JPEG
    ex = Image.Exif()
    ex[0x0112] = 6
    ex[0x010E] = "SECRET-DESCRIPTION"
    ex[0x8825] = {1: "N", 2: (10.0, 20.0, 30.0), 3: "E", 4: (40.0, 50.0, 60.0)}
    (out / "gps-rotated.jpg").write_bytes(data(grid(1200, 900), "JPEG", quality=90, exif=ex))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    build(FIX)
    print("\n".join(f"{p.name}  {p.stat().st_size:,}B" for p in sorted(FIX.iterdir())))
