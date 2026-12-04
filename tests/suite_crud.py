"""CARD 4 템플릿 CRUD와 재접속 (T03-C17~C21). 저장소 내용을 ID·문구·이미지 해시까지 비교한다."""
from harness import FIX, Editor


def brief(ts):
    return {t["name"]: {"id": t["id"], "ratio": t["ratio"], "text": next((l["text"] for l in t["layers"] if l["name"] == "제목"), None),
                        "created": t["createdAt"], "updated": t["updatedAt"], "images": [a["sha256"][:12] for a in t["assets"]]} for t in ts}


def run(browser, url, rec):
    ed = Editor(browser, url)
    p = ed.page
    names = lambda: p.locator(".tpl strong").all_inner_texts()
    open_tpl = lambda n: (p.get_by_role("button", name=f"{n} 불러오기").click(), p.wait_for_timeout(300), ed.settle())

    # Create
    msgs = []
    ed.upload(FIX / "photo.jpg")
    ed.page.locator("#props").get_by_label("출처 구분").select_option("ai")
    ed.settle()
    doc_a = ed.doc()
    msgs.append(ed.save_new("템플릿 A"))
    ed.design("event")
    doc_b = ed.doc()
    msgs.append(ed.save_new("템플릿 B"))
    ed.design("story")
    msgs.append(ed.save_new("템플릿 C"))
    p.wait_for_timeout(300)
    s0 = ed.templates()
    ed.shot(rec.dir / "1-created.png")
    ids = {t["name"]: t["id"] for t in s0}
    need = {"id", "name", "createdAt", "updatedAt", "schemaVersion", "ratio", "background", "layers", "assets", "thumb"}
    rec.add("T1", "템플릿 3개 생성", ["T03-C17"], "이미지 있는 1:1 A, 4:5 B, 9:16 C", "‘새 템플릿으로 저장’으로 이름을 넣어 저장", "서로 다른 ID의 템플릿 3개가 저장되고 목록에 보인다",
            [("저장소에 3개", len(s0) == 3, list(ids)), ("ID가 모두 다름", len(set(ids.values())) == 3, ids), ("화면 목록에 3개", sorted(names()) == ["템플릿 A", "템플릿 B", "템플릿 C"], names()),
             ("필수 정보가 모두 있음", all(need <= set(t) for t in s0), sorted(s0[0])), ("저장 알림", all("저장했습니다" in m for m in msgs), msgs)], ["1-created.png"])

    # Read
    open_tpl("템플릿 A")
    got = ed.doc()
    ed.shot(rec.dir / "2-opened-A.png")
    rec.add("T2", "템플릿 A 불러오기", ["T03-C18"], "목록에서 템플릿 A 클릭", "저장 직전 문서와 전체 비교", "배경·이미지·문구·권한 기록이 모두 복원된다",
            [("문서 전체 동일", got == doc_a, f"레이어 {len(got['layers'])}개"), ("이미지 픽셀이 보임(왼쪽 아래 파랑)", ed.pixel(5, 1075)[2] > 200, ed.pixel(5, 1075)),
             ("프로젝트 이름", p.input_value("#project-name") == "템플릿 A"), ("권한 기록 유지", got["layers"][0]["rights"]["kind"] == "ai")], ["2-opened-A.png"])

    # Update: 열기 → 수정 → '기존 템플릿 업데이트'
    open_tpl("템플릿 B")
    same_b = ed.doc() == doc_b
    layer = next(l for l in ed.doc()["layers"] if l["name"] == "제목")
    ed.panel("layers")
    p.locator(f'.layer[data-id="{layer["id"]}"] .layer-name').click()
    ed.type_text("수정된 템플릿 B의 제목")
    p.click("#save")
    choices = p.locator("dialog .btn").all_inner_texts()
    ed.shot(rec.dir / "3-save-choice.png")
    ed.clear_toasts()
    p.get_by_role("button", name="기존 템플릿 업데이트").click()
    p.wait_for_selector("#toasts .toast")
    msg = ed.toast()
    s1 = ed.templates()
    b0, b1 = brief(s0), brief(s1)
    ed.panel("templates")
    p.wait_for_timeout(300)
    ed.shot(rec.dir / "3-updated-B.png")
    pick = lambda s, n: next(t for t in s if t["name"] == n)
    rec.add("T3", "템플릿 B 수정", ["T03-C19"], "제목을 ‘수정된 템플릿 B의 제목’으로 바꾸고 업데이트", "저장 전후 저장소 비교", "같은 ID의 내용만 바뀌고 A와 C는 그대로다",
            [("저장 직후 불러온 B가 원본과 같음", same_b), ("새로 저장과 업데이트가 구분됨", {"새 템플릿으로 저장", "기존 템플릿 업데이트"} <= set(choices), choices), ("개수 그대로 3개", len(s1) == 3, len(s1)),
             ("ID·생성일 유지", b0["템플릿 B"]["id"] == b1["템플릿 B"]["id"] and b0["템플릿 B"]["created"] == b1["템플릿 B"]["created"]),
             ("문구와 수정일이 바뀜", b1["템플릿 B"]["text"] == "수정된 템플릿 B의 제목" and b1["템플릿 B"]["updated"] > b0["템플릿 B"]["updated"], b1["템플릿 B"]),
             ("A·C는 그대로", pick(s0, "템플릿 A") == pick(s1, "템플릿 A") and pick(s0, "템플릿 C") == pick(s1, "템플릿 C")), ("알림", "업데이트" in msg, msg)], ["3-save-choice.png", "3-updated-B.png"])

    # Delete
    p.get_by_role("button", name="템플릿 C 삭제").click()
    q = p.inner_text("dialog")
    ed.shot(rec.dir / "4-delete-confirm.png")
    p.get_by_role("button", name="취소", exact=True).click()
    kept = len(ed.templates()) == 3
    p.get_by_role("button", name="템플릿 C 삭제").click()
    p.locator("dialog .btn.danger").click()
    p.wait_for_timeout(400)
    s2 = ed.templates()
    ed.shot(rec.dir / "4-deleted-C.png")
    rec.add("T4", "템플릿 C 삭제", ["T03-C20"], "삭제 → 취소 → 다시 삭제 → 확인", "확인 창 문구와 저장소 비교", "이름을 보여 주고 확인한 뒤 C만 지워진다",
            [("확인 창에 이름 표시", "템플릿 C" in q, q), ("취소하면 남아 있음", kept), ("C만 삭제", sorted(t["name"] for t in s2) == ["템플릿 A", "템플릿 B"], names()),
             ("A·B 내용 그대로", pick(s1, "템플릿 A") == pick(s2, "템플릿 A") and pick(s1, "템플릿 B") == pick(s2, "템플릿 B"))], ["4-deleted-C.png", "4-delete-confirm.png"])

    # Persistence: 새로고침, 그리고 탭을 닫았다가 다시 접속
    ed.reload()
    s3 = ed.templates()
    ed.panel("templates")
    p.wait_for_timeout(300)
    ed.shot(rec.dir / "5-after-reload.png")
    shown = names()
    p.close()
    ed.page = p = ed.ctx.new_page()
    ed.open()
    s4 = ed.templates()
    ed.panel("templates")
    p.wait_for_timeout(300)
    open_tpl("템플릿 A")
    a_ok = ed.doc() == doc_a and ed.pixel(5, 1075)[2] > 200
    rec.add("T5", "새로고침·재접속 뒤 유지", ["T03-C21"], "새로고침 → 탭 닫고 새 탭으로 접속", "저장소 전체를 새로고침 전과 비교하고 A를 다시 연다", "A 유지, B는 수정된 상태, C는 없음",
            [("새로고침 뒤 저장소 동일", s3 == s2, brief(s3)), ("목록도 A·B만", sorted(shown) == ["템플릿 A", "템플릿 B"], shown), ("재접속 뒤 동일", s4 == s2), ("재접속 뒤 A의 이미지까지 복원", a_ok),
             ("콘솔 오류 없음", not ed.console, ed.console)], ["5-after-reload.png"])

    # 저장 실패를 성공으로 표시하지 않는지: 실제 저장소 쓰기가 용량 오류로 실패하는 상황을 만든다
    before = ed.templates()
    p.evaluate("""() => { const add = IDBObjectStore.prototype.add; IDBObjectStore.prototype.add = function () {
        IDBObjectStore.prototype.add = add; throw new DOMException('full', 'QuotaExceededError'); }; }""")
    msg = ed.save_new("저장되면 안 됨")
    rec.add("T6", "저장 실패 안내", ["T03-C16"], "저장소가 용량 초과 오류를 내도록 한 상태에서 새로 저장", "알림과 저장소 확인", "실패 이유가 보이고 저장된 것처럼 표시되지 않는다",
            [("공간 부족 안내", "공간이 부족" in msg, msg), ("저장소 그대로", ed.templates() == before), ("편집 내용 그대로", ed.doc() == doc_a)])
    ed.close()
