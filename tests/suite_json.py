"""CARD 5 JSON 가져오기 (T03-C22~C24). 거부할 때는 저장소 전체를 ID·내용·이미지 해시까지 전후 비교한다."""
import base64
import copy
import json

from harness import FIX, Editor


def run(browser, url, rec):
    # 정상 파일은 편집기에서 실제로 내보내 만든다. 이 파일을 나머지 검사 파일의 바탕으로 쓴다.
    src = Editor(browser, url)
    src.upload(FIX / "photo.jpg")
    src.set_num("확대", 120)
    doc = src.doc()
    src.save_new("가져오기 검사")
    with src.page.expect_download() as d:
        src.page.get_by_role("button", name="가져오기 검사 JSON으로 내보내기").click()
    valid = FIX / "valid.postlab.json"
    d.value.save_as(valid)
    original = src.templates()
    px = src.preview_pixels()
    src.close()
    good = json.loads(valid.read_text(encoding="utf-8"))

    ed = Editor(browser, url)
    p = ed.page
    ed.save_new("원래 있던 템플릿")
    base = ed.templates()
    msg = ed.import_json(valid)
    p.wait_for_timeout(300)
    ed.shot(rec.dir / "1-valid.png")
    after = ed.templates()
    p.get_by_role("button", name="가져오기 검사 불러오기").click()
    p.wait_for_timeout(400)
    ed.settle()
    ed.shot(rec.dir / "1-valid-opened.png")
    new = [t for t in after if t["name"] == "가져오기 검사"]
    rec.add("J1", "정상 JSON 가져오기", ["T03-C22"], "fixtures/valid.postlab.json (다른 브라우저 프로필에서 내보낸 파일)", "가져온 뒤 원본 템플릿·문서·픽셀과 비교", "이미지·문구·레이어·편집 상태가 원본과 같게 복원된다",
            [("성공 알림", "가져왔습니다" in msg, msg), ("템플릿이 원본과 동일(ID·레이어·이미지 해시)", len(new) == 1 and {**new[0], "thumb": 0} == {**original[0], "thumb": 0}),
             ("열었을 때 문서 동일", ed.doc() == doc), ("미리보기 픽셀 동일", ed.preview_pixels() == px), ("기존 템플릿 유지", base[0] in after, len(after))], ["1-valid.png", "1-valid-opened.png"])

    def write(name, data):
        (FIX / name).write_text(data if isinstance(data, str) else json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return FIX / name

    def reject(id, name, crit, path, word, shot):
        snap, work = ed.templates(), ed.doc()
        m = ed.import_json(path)
        ed.page.wait_for_timeout(100)
        ed.shot(rec.dir / shot)
        inline = p.inner_text("#json-error")
        now = ed.templates()
        rec.add(id, name, crit, f"fixtures/{path.name}", "가져오기 전후 저장소와 편집 중인 문서를 전부 비교", "저장 전에 거부하고 이유를 보여 준다. 기존 템플릿은 그대로다",
                [("거부와 이유", "가져오지 않았습니다" in m and word in m, m), ("패널에도 이유가 남음", word in inline), ("템플릿 개수·ID·내용·이미지 동일", now == snap, [t["id"][:8] for t in now]), ("편집 중인 문서 동일", ed.doc() == work)], [shot])

    text = valid.read_text(encoding="utf-8")
    reject("J2", "구문 오류 JSON", ["T03-C23"], write("invalid-syntax.json", text.replace('"schemaVersion": 1,', '"schemaVersion": 1', 1)), "문법 오류", "2-syntax.png")

    def bad(fn):
        g = copy.deepcopy(good)
        g["templates"][0]["id"] = "11111111-2222-4333-8444-555555555555"
        fn(g, g["templates"][0])
        return g

    def drop(g, t):
        del t["layers"]
    reject("J3", "필수 항목이 빠진 JSON", ["T03-C24"], write("invalid-missing-layers.json", bad(drop)), "필수 항목 'layers'", "3-missing.png")

    png = lambda f: "data:image/png;base64," + base64.b64encode((FIX / f).read_bytes()).decode()
    cases = [
        ("값의 범위 초과", "invalid-range.json", lambda g, t: t["layers"][-1].update(fontSize=99999), "fontSize"),
        ("외부 이미지 주소", "invalid-external-url.json", lambda g, t: t["assets"][0].update(data="https://example.com/a.png"), "외부 이미지"),
        ("손상된 이미지", "invalid-broken-image.json", lambda g, t: t["assets"][0].update(mime="image/png", data=png("broken-truncated.png")), "손상"),
        ("알 수 없는 항목", "invalid-unknown-key.json", lambda g, t: t["layers"][-1].update(onclick="alert(1)"), "알 수 없는 항목"),
        ("지원하지 않는 스키마 버전", "invalid-version.json", lambda g, t: g.update(schemaVersion=99), "스키마 버전"),
        ("뒤쪽 템플릿만 잘못된 파일", "invalid-second-item.json", lambda g, t: g["templates"].append({**copy.deepcopy(t), "id": "22222222-2222-4333-8444-555555555555", "ratio": "3:2"}), "templates[1].ratio"),
    ]
    for i, (name, f, fn, word) in enumerate(cases):
        reject(f"J{i + 4}", name, [], write(f, bad(fn)), word, f"{i + 4}-rejected.png")
    danger = json.dumps(bad(lambda g, t: None), ensure_ascii=False).replace('"background":', '"__proto__": {"polluted": 1}, "background":', 1)
    reject("J10", "위험한 객체 키", [], write("invalid-proto.json", danger), "허용하지 않는 항목 이름", "10-rejected.png")

    # 같은 ID: 자동으로 덮어쓰지 않고 물어본다
    snap = ed.templates()
    ed.import_json(valid)
    q = p.inner_text("dialog")
    ed.shot(rec.dir / "11-conflict.png")
    p.get_by_role("button", name="가져오기 취소").click()
    p.wait_for_timeout(200)
    kept = ed.templates() == snap
    ed.import_json(valid)
    p.get_by_role("button", name="사본으로 추가").click()
    p.wait_for_timeout(600)
    now = ed.templates()
    rec.add("J11", "ID가 겹치는 JSON", [], "이미 가져온 valid.postlab.json을 다시 가져오기", "취소와 사본 추가를 각각 실행", "기존 템플릿을 덮어쓰지 않는다",
            [("충돌 안내", "덮어쓰지 않습니다" in q, q), ("취소하면 그대로", kept), ("사본은 새 ID로 추가", len(now) == len(snap) + 1 and len({t["id"] for t in now}) == len(now)), ("기존 템플릿 내용 그대로", all(t in now for t in snap)),
             ("콘솔 오류 없음", not ed.console, ed.console)], ["11-conflict.png"])
    ed.close()
