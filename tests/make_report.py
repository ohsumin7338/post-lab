"""실행 결과(result.json)를 읽어 사람이 보는 검사 기록을 만든다. 결과를 손으로 적지 않는다.

  python tests/make_report.py
"""
import json
import sys

from harness import EVID, ROOT

T = ROOT / "tests"


def load(suite, label="final"):
    return json.loads((EVID / suite / label / "result.json").read_text(encoding="utf-8"))


def cell(v, n=260):
    s = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
    s = s.replace("\n", " ").replace("|", "\\|").replace("<", "&lt;")
    return s if len(s) <= n else s[:n] + "…"


def block(r):
    out = [f"### {r['id']}. {r['name']}: **{r['status']}**\n"]
    if r["criteria"]:
        out.append(f"- 평가 항목: {', '.join(r['criteria'])}")
    out += [f"- 입력: {cell(r['input'])}", f"- 방법: {cell(r['method'])}", f"- 예상: {cell(r['expected'])}", "\n| 확인한 것 | 결과 | 관찰값 |\n|---|---|---|"]
    out += [f"| {cell(c['check'])} | {'✓' if c['ok'] else '**✗**'} | {'' if c['value'] in (None, '', []) else cell(c['value'])} |" for c in r["observed"]]
    if r["evidence"]:
        out.append("\n증거: " + ", ".join(f"[{e.split('/')[-1]}](evidence/{e})" for e in r["evidence"]))
    return "\n".join(out) + "\n"


def head(title, d, note):
    p = sum(r["status"] == "PASS" for r in d["results"])
    return f"# {title}\n\n{note}\n\n- 실행: {d['ranAt']}\n- 환경: {d['environment']} (실제 OS는 Windows 11이며, 사용한 Python 3.9가 10으로 표시함)\n- 결과: {len(d['results'])}건 중 PASS {p}건, FAIL {len(d['results']) - p}건\n- 이 문서는 `tests/make_report.py`가 실행 결과 파일에서 만들었다.\n"


def write(name, text):
    (T / name).write_bytes(text.encode("utf-8"))
    print(name)


def edge_doc():
    exp = json.loads((T / "cases/edge-cases.json").read_text(encoding="utf-8"))
    runs = [("run1-initial", "1차"), ("run2-before-fix", "2차(수정 전)"), ("run3-after-fix", "3차(수정 후)"), ("final", "최종")]
    data = {k: load("edge", k) for k, _ in runs}
    status = lambda k, i: next(r["status"] for r in data[k]["results"] if r["id"] == i)
    rows = [f"| {c['id']} | {c['name']} | {cell(c['input'])} | {' | '.join(status(k, c['id']) for k, _ in runs)} |" for c in exp["cases"]]
    fin = data["final"]
    return head("극단 입력 12건 검사", fin, "T03-C09, C10, C14, C15, C16의 기록이다.") + f"""
예상 결과는 [cases/edge-cases.json](cases/edge-cases.json)에 **첫 검사 전({exp['writtenAt']})** 에 적었고 이후 고치지 않았다.

## 검사표

| 번호 | 사례 | 입력 | {' | '.join(n for _, n in runs)} |
|---|---|---|{'---|' * len(runs)}
{chr(10).join(rows)}

실행 시각: {', '.join(f"{n} {data[k]['ranAt']}" for k, n in runs)}

**읽을 때 주의할 점**

- 1차의 7·8·9번 FAIL은 앱 결함이 아니다. 검사 도구가 픽셀을 읽을 때 브라우저가 낸 성능 안내를 ‘콘솔 오류’로 잘못 셌다. 이 안내를 제외하도록 검사 도구를 고쳤고, 결함 수정 사례로 세지 않는다.
- 1차의 5번 PASS는 검사가 느슨해서 나온 결과다. 캡처를 눈으로 보니 국기가 글자 KR로 나와 있어, 2차부터 국기 그림 여부를 검사에 넣었다.
- 2차에서 2·3번 사례에 공백 없이 문장부호·영문이 섞인 입력을 더했다. 예상 결과 문장은 그대로다.

## 대표 결함: 3번 한글·영문·숫자 혼합 (T03-C15)

| | 수정 전 (2차) | 수정 후 (3차) |
|---|---|---|
| 같은 입력 | `POSTLAB봄학기에시작하는Creative워크숍과portfolio전시회그리고Startup발표회를2027년3월에` | 같음 |
| 결과 | **FAIL**: `Cre/ative`, `p/ortfolio`로 단어가 줄 사이에서 잘림 | **PASS**: 단어와 숫자가 한 덩어리로 다음 줄에 넘어감 |
| 기록 | [run2 result.json](evidence/edge/run2-before-fix/result.json) | [run3 result.json](evidence/edge/run3-after-fix/result.json) |

- 원인: 띄어쓰기 없는 덩어리가 영역보다 길면 모든 글자를 하나씩 끊었다. 한글에는 맞지만 붙어 있는 영문 단어까지 잘랐다.
- 수정: `js/text.js`의 `breakable()`이 영문 단어·숫자는 한 조각, 한글은 글자마다 한 조각으로 나눈다. 닫는 문장부호는 앞 글자에 붙인다.

![수정 전후](evidence/defects/D02-before-after.png)

## 남은 FAIL: 5번 국기 이모지

Windows 기본 이모지 글꼴에는 국기 그림이 없어 🇰🇷가 KR로 그려진다. 나머지 복합 이모지는 정상이고 줄바꿈에서 쪼개지지 않는다.
앱은 이 경우 입력칸 아래에 안내를 보여 주며 미리보기와 다운로드 결과는 같다. 국기 글꼴을 추가하면 해결되지만 외부 글꼴 반입이라 적용하지 않았다. 그래서 PASS로 바꾸지 않고 FAIL로 남긴다.

## 최종 검사 상세

""" + "\n".join(block(r) for r in fin["results"])


def simple(suite, title, note, extra=""):
    d = load(suite)
    return head(title, d, note) + extra + "\n" + "\n".join(block(r) for r in d["results"])


def acceptance():
    rows = {}
    for s, doc in (("edit", "acceptance-checklist.md"), ("preview", "preview-export-test.md"), ("edge", "edge-case-test.md"), ("crud", "template-crud-test.md"), ("json", "json-import-test.md"), ("final", "acceptance-checklist.md"), ("ui", "acceptance-checklist.md")):
        for r in load(s)["results"]:
            for c in r["criteria"]:
                rows.setdefault(c, []).append((r, doc))
    scan = json.loads((EVID / "scan/result.json").read_text(encoding="utf-8"))
    guide = [l.split("|")[1:3] for l in (ROOT / "docs/ASSIGNMENT_GUIDE.md").read_text(encoding="utf-8").splitlines() if l.startswith("| T03")]
    manual = {
        "T03-C01": ("미검증", "로컬에서는 새 브라우저 프로필로 로그인 없이 열리는 것을 확인했다(E01). 공개 URL 두 개는 아직 배포하지 않아 확인하지 못했다."),
        "T03-C15": ("PASS", "3번 사례: 2차 FAIL → 같은 입력으로 3차 PASS. [기록](edge-case-test.md)"),
        "T03-C14": ("PASS", "12건의 검사 기록이 있다. 그중 11건 PASS, 5번(국기 이모지)은 FAIL로 남아 있다. [기록](edge-case-test.md)"),
        "T03-C27": ("확인 필요", "그림 3장은 Claude Code가 코드로 그렸고 외부 원본이 없다는 사실을 [ASSET_LICENSES.md](../docs/ASSET_LICENSES.md)에 적었다. ‘본인 제작’으로 적을 수 있는지는 제출자가 직접 판단해야 하며, 직접 만든 이미지로 바꾸면 기록도 바꿔야 한다."),
        "T03-C28": ("PASS" if not scan["imageMetadataFound"] else "FAIL", f"저장소 이미지 {scan['imagesChecked']}개를 바이트 단위로 검사: {len(scan['imageMetadataFound'])}건. GPS가 든 JPEG를 불러와도 결과물에 남지 않음(E11). [결과](evidence/scan/result.json)"),
        "T03-C29": ("PASS (배포 전)" if not scan["personalOrSecretFound"] else "FAIL", f"파일 {scan['textFilesChecked']}개에서 전화번호·이메일·계정 경로 0건. 제출문을 완성하고 배포한 뒤 다시 확인해야 한다(커밋 작성자 이메일 포함)."),
        "T03-C30": ("PASS (배포 전)" if not scan["personalOrSecretFound"] else "FAIL", "API 키·토큰·비밀키 형태 0건. 앱은 비밀값을 쓰지 않는다. 배포 뒤 다시 확인해야 한다."),
        "T03-C31": ("확인 필요", "[SUBMISSION_TEMPLATE.md](../docs/SUBMISSION_TEMPLATE.md)에 4줄을 구분해 적었다. 결과물 URL은 배포 뒤 채워야 한다."),
        "T03-C32": ("미충족", "제출자가 직접 써야 하는 항목이라 비워 두었다."),
    }
    out = []
    for c, what in ((a.strip(), b.strip()) for a, b in guide):
        if c in manual:
            st, why = manual[c]
        else:
            rs = rows.get(c, [])
            st = "미검증" if not rs else "PASS" if all(r["status"] == "PASS" for r, _ in rs) else "FAIL"
            why = ", ".join(f"[{r['id']}]({doc}) {r['name']}" for r, doc in rs)
        out.append(f"| {c} | {what} | **{st}** | {why} |")
    e, f, u = load("edit"), load("final"), load("ui")
    return f"""# 공식 평가 기준 대조표

`tests/make_report.py`가 실행 결과에서 만들었다. 사람이 판단해야 하는 항목(C01, C14, C15, C27~C32)의 설명은 스크립트에 적힌 문장이다.
검사 환경: {e['environment']}. Chrome, Firefox, Safari에서는 **실행하지 않았다(미검증)**.

| 번호 | 기준 | 상태 | 근거 |
|---|---|---|---|
{chr(10).join(out)}

## 실제로 발견한 결함

| 번호 | 발견 방법 | 증상 | 수정 | 재검사 |
|---|---|---|---|---|
| D01 | 첫 실행 화면을 눈으로 확인 | 첫 접속 때 캔버스가 화면에 맞춰 축소되지 않고 아래가 잘림 ([전](evidence/defects/D01-before.png)) | 시작할 때 화면 맞춤 계산을 실행 | PASS ([후](evidence/defects/D01-after.png)), U-1366 |
| D02 | 극단 입력 2차 검사 3번 | 한글에 붙은 영문 단어가 줄 중간에서 잘림 | `js/text.js` 줄바꿈 조각 규칙 | 같은 입력 PASS ([비교](evidence/defects/D02-before-after.png)) |
| D03 | 미리보기 검사 1차의 콘솔 오류 | 문구를 추가해도 입력칸으로 커서가 옮겨지지 않고 오류 발생 ([전](evidence/preview/run1-initial/result.json)) | 속성 패널이 그려진 뒤 초점 이동 | PASS (U-keyboard, 미리보기 검사) |
| D04 | 코드 검토에서 의심해 검사 추가(E15) | 저장 창에서 Enter를 누르면 저장이 아니라 취소됨 ([전](evidence/edit/run2-before-fix/result.json)) | 취소를 submit 버튼이 아니게 변경 | 같은 검사 PASS ([후](evidence/edit/run3-after-fix/result.json)) |
| D05 | 화면 배치 검사(1024px) | 좁은 창에서 JSON 버튼 줄이 패널을 넘침(수정 전 결과 파일은 남기지 않음) | 버튼 줄바꿈 허용 | PASS (U-1024) |
| D06 | 반복 접속 검사(250회 중 11회 실패) | 이 컴퓨터의 로컬 연결이 가끔 끊겨 앱 파일 하나를 못 받으면 안내 없이 빈 화면으로 남음. 연결 끊김은 Python·미리보기 서버에서도 Windows 소켓 오류 10014로 나타난 컴퓨터 쪽 문제이며 근본 원인은 확인하지 못함 | 앱: 이유와 새로고침 버튼 표시. `tools/serve.py`: 연결 재사용과 재시도. 검사 도구: 연결이 끊긴 경우에만 다시 접속하고 횟수를 `connectionRetries`에 기록 | 안내는 PASS (E17) |
| D07 | 최종 화면을 눈으로 확인 | 편집하지 않고 새로고침만 해도 ‘저장 안 된 변경 있음’이 표시됨 ([전](evidence/edit/run4-before-fix/result.json)) | 키 순서와 무관하게 내용을 비교 | 같은 검사 PASS (E16) |
| D08 | E15 검사가 가끔 실패해 25회 반복 측정 | 브라우저가 썸네일 인코딩(`toBlob`)을 미뤄 저장이 보통 1초, 최대 6.7초 늦어지고 그동안 아무 표시가 없음 | 썸네일은 즉시 인코딩, 다운로드·불러오기·JSON 검사에는 진행 표시 추가 | 같은 25회 반복에서 측정한 값은 [save-timing.txt](evidence/defects/save-timing.txt) |

## 편집 검사 상세 (CARD 1, 편집 안전성)

실행: {e['ranAt']}

{chr(10).join(block(r) for r in e['results'])}
## 완성 이미지 검사 상세 (CARD 5)

실행: {f['ranAt']}

{chr(10).join(block(r) for r in f['results'])}
## 화면·버튼·키보드 검사 상세

실행: {u['ranAt']}

{chr(10).join(block(r) for r in u['results'])}"""


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    write("edge-case-test.md", edge_doc())
    sheet = "\n| 1:1 | 4:5 | 9:16 |\n|---|---|---|\n| ![1:1](evidence/preview/final/1x1-compare.png) | ![4:5](evidence/preview/final/4x5-compare.png) | ![9:16](evidence/preview/final/9x16-compare.png) |\n\n왼쪽부터 미리보기, 다운로드 파일, 차이(8배 강조, 완전히 같으면 검정)다.\n"
    write("preview-export-test.md", simple("preview", "미리보기와 다운로드 일치 검사", "T03-C11, C12, C13의 기록이다.", sheet))
    write("template-crud-test.md", simple("crud", "템플릿 CRUD와 재접속 검사", "T03-C17~C21의 기록이다."))
    write("json-import-test.md", simple("json", "JSON 가져오기 검사", "T03-C22, C23, C24의 기록이다. 검사 파일은 `fixtures/`에 있고, 거부 검사는 개수가 아니라 ID·내용·이미지 해시 전체를 전후 비교했다."))
    write("acceptance-checklist.md", acceptance())
