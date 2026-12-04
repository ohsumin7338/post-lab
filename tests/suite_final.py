"""CARD 5 완성 이미지 3개 (T03-C25, C26, C28). examples/의 파일 자체를 검사한다."""
import json

import numpy as np
from PIL import Image

from harness import ROOT, Editor
from scan import metadata_of


def run(browser, url, rec):
    texts, sizes = [], []
    for key, size in (("1_recruit_1x1", (1080, 1080)), ("2_event_4x5", (1080, 1350)), ("3_story_9x16", (1080, 1920))):
        f = ROOT / "examples" / f"{key}.png"
        Image.open(f).verify()
        im = Image.open(f)
        im.load()
        raw = np.asarray(im.convert("RGBA"))
        tpl = json.loads((ROOT / "examples" / f"{key}.postlab.json").read_text(encoding="utf-8"))["templates"][0]
        title = next(l["text"] for l in tpl["layers"] if l["type"] == "text").replace("\n", " ")
        rights = [l["rights"] for l in tpl["layers"] if l["type"] == "image"]
        texts.append(title)
        sizes.append(im.size)
        # 브라우저에서도 열고, JSON을 가져와 편집기 미리보기와 픽셀을 비교한다
        ed = Editor(browser, url)
        ed.import_json(ROOT / "examples" / f"{key}.postlab.json")
        ed.page.wait_for_timeout(300)
        ed.page.locator(".tpl-open").click()
        ed.page.wait_for_timeout(400)
        ed.settle()
        prev = np.frombuffer(ed.preview_pixels(), np.uint8).reshape(size[1], size[0], 4)
        bad = int((prev != raw).any(axis=2).sum())
        pg = ed.ctx.new_page()
        pg.goto(f"{url}examples/{key}.png")
        nat = pg.evaluate("() => [document.images[0].naturalWidth, document.images[0].naturalHeight]")
        ed.close()
        rec.add(f"F-{key}", f"완성 이미지 {key}.png", ["T03-C25", "T03-C26", "T03-C28"], f"examples/{key}.png ({title})", "파일을 디코딩해 열고, 브라우저에서도 열고, 같은 JSON의 미리보기 픽셀과 비교, 파일 바이트에서 메타데이터 검색",
                "정상적으로 열리고 크기가 맞으며 위치 정보가 없다",
                [("전체 디코딩 성공", im.format == "PNG" and im.size == size, f"{im.size} {im.format} {f.stat().st_size:,}B"), ("브라우저에서 열림", tuple(nat) == size, nat),
                 ("편집기 미리보기와 다른 픽셀 0개", bad == 0, bad), ("메타데이터 0건", not metadata_of(f.read_bytes()), metadata_of(f.read_bytes())), ("사용 권한 기록 있음", all(r["kind"] != "unset" and r["note"] for r in rights), rights)])
    rec.add("F-diff", "세 이미지의 문구와 비율이 서로 다름", ["T03-C25"], "위 세 파일", "문구와 크기 비교", "모두 다르다", [("문구 3종", len(set(texts)) == 3, texts), ("비율 3종", len(set(sizes)) == 3, sizes)])
