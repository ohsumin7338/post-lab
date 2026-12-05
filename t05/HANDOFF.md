# 인수인계 — SNS SAFE ZONE (AI A → AI B)

이 문서와 저장소만 읽고 이어받는다. 규칙 원본: `AGENTS.md`, `t05/EXPERIMENT_PLAN.md`, 요구사항: `t05/INITIAL_REQUEST.md`. 압축 전 원문: `t05/handoff-history/HANDOFF.t05-a-final.md`.

## 1. 목표

POST LAB 편집기에 SNS 안전영역 검사와 자동 위치 보정을 추가한다. AI A는 검사·표시까지, **AI B는 자동 위치 보정**을 맡는다. 완료 기준: 마지막 커밋의 공식 회차 10개 모두 PASS, 회귀 검사에 새 FAIL 없음.

## 2. 현재 상태

- 브랜치 `t05`. 코드 구현 커밋: `t05-a-1` = `0d9ae0d4b96ced0d97fe00cf11a7cc085d934cde`(검사 대상 코드).
- `t05-a-final`(`a60b07f608fec0c7f700c4533882ce452197163b`)과 이 문서가 든 `t05-a-handoff`는 문서·기록만 더했다. **앱 코드는 셋 다 같다.**
- 구현(A): `js/safezone.js` 새 파일
  - `safeZoneOf(ratio)`: 안전영역(출력 px 정수)
  - `textExtentOf(l, ratio)`: 렌더링 경계. `renderer.js` drawText와 같은 줄 배치 계산
  - `safeSidesOf(l, ratio)`: 이탈 방향(오차 0.5px), `riskyLayers(doc)`, `SIDE_WORDS`
  - `syncSafeZone()`: 가이드·상태·경고 갱신. 표시 ON/OFF는 모듈 변수뿐(문서·이력·JSON 아님)
- 그 밖의 변경: `js/config.js`(`SAFE_MARGIN`, `SAFE_TOLERANCE`), `index.html`(`#safe-zone-toggle`, `#overlay` 안 `#safe-zone`, `#safe-bar` 안 `#safe-zone-status`·`#safe-zone-warn`), `css/editor.css`, `js/main.js`(`paint()` 끝 `syncSafeZone()` 한 줄).
- 실시간 검사: 모든 문서·선택 변경이 `state.js` emit → `main.js` refresh → `paint()`로 모이므로 따로 연결할 곳이 없다.
- 가이드·경고는 DOM에만 있다. `renderer.js`는 바꾸지 않았다.

## 3. 실행 명령

프로젝트 루트에서 실행한다. Windows 콘솔 한글 오류 시 `PYTHONIOENCODING=utf-8`.

```
python -m venv .venv
.venv\Scripts\python -m pip install -r t05/requirements.txt
.venv\Scripts\python t05/tests/verify_fixed.py
.venv\Scripts\python tools/serve.py 4175
.venv\Scripts\python t05/tests/run_fixed_tests.py --record b
.venv\Scripts\python tests/run_tests.py --label t05-b
```

`run_tests.py`는 `tests/fixtures/*.json`을 새 시각·ID로 다시 쓴다. 내용 변화가 아니라서 A는 `git checkout -- tests/fixtures/`로 되돌렸다.

## 4. 통과 검사

| 실행 | 종류 | 코드 | 결과 |
|---|---|---|---|
| `a-dev1` | 비공식(`--label`) | `t05-a-1` 직전 작업 트리 | 7 PASS / 3 FAIL |
| `a-01` | 공식 | `t05-a-1` | 7 PASS / 3 FAIL |
| `a-02` | 공식, 새 임시 복제본 재현 | `t05-a-final` | 7 PASS / 3 FAIL |

- 통과: T01~T06, T10. FAIL: T07~T09. 원인은 셋 다 `[기능] #safe-fix` 또는 `#safe-fix-all`이 화면에 없음이다(B 범위라 만들지 않음).
- `a-dev1`은 규칙 위반이다(10개 전체는 `--record`로만). 회차가 아니며 파일은 보존했다.
- `a-02`는 AI A가 `git clone` → 3절 설치 → 검사 순서로 직접 실행했다. 결과 파일은 원 저장소로 복사했다.
- 공식 회차 2, **오류 회차 2**. FAIL이 나온 전체 실행은 3회(a-dev1, a-01, a-02).
- 회귀 검사 `t05-a`: **59 PASS / 1 FAIL**. FAIL은 알려진 edge 5(국기 이모지)이며 새 FAIL은 없다.

## 5. 남은 문제

- T07~T09 미구현(자동 보정).
- `tools/scan.py`가 `.gitignore`된 `.venv/`도 검사해 경로 경고를 낸다. `.venv/` 밖은 0건이었다. 결과 파일은 커밋하지 않았다.
- ON이면 `#safe-bar` 줄 때문에 맞춤 확대율이 조금 바뀐다. 가이드는 % 위치라 영향이 없다.
- `logs/usage-a.json`의 시각·요청 수는 사용자가 채운다.

## 6. 다음 작업 (AI B)

1. `#safe-fix`를 `#safe-zone-warn` 안에 만든다(지금은 `<p>`만 있다). `#safe-fix-all`은 `#safe-bar` 안에 두면 ON/OFF를 따라간다.
2. 보정: `e = textExtentOf`, `z = safeZoneOf`. 벗어난 축만 `left=z.left` 또는 `right=z.right`가 되게 옮긴다(세로도 같음). 좌표는 중심 비율이다: `x += dx/W`, `y += dy/H`. x, y 외에는 바꾸지 않는다.
3. 보정 불가: 폭 > 972 또는 높이 > 안전영역 높이면 옮기지 않는다. `#safe-zone-warn` 또는 `toast()`에 '위치 이동만으로'를 넣는다. 잠긴 문구는 옮기지 않고 안내한다.
4. **실행 취소:** `change(fn)`은 호출 1회에 이력 1개를 남긴다. 일괄 보정은 `change(doc => {…})` 한 번으로 처리한다. `changeLayer`를 레이어마다 부르면 이력이 여러 개 생긴다.
5. 정상 문구는 x, y도 건드리지 않는다(T08 N).
6. `--record b`, 회귀 검사, 커밋·`t05-b-*` 태그, 기록을 남긴다.

## 7. 변경 금지 범위

- `t05/FIXED_TESTS.json`, `FIXED_TESTS.sha256`, `INITIAL_REQUEST.md`, `EXPERIMENT_PLAN.md`, `requirements.txt`, `t05/tests/`, `t05/fixtures/`. 검사가 틀렸다고 보이면 고치지 말고 보고한다.
- 기존 결과(`t05/results/`)와 태그 `t05-v0`, `t05-a-*`는 지우거나 옮기지 않는다.
- `main` 병합, 허락 없는 푸시·배포를 하지 않는다.
- `overflowOf`, `#overflow-warn`, `fitText`, 다운로드 전 확인, 72px 스냅은 그대로 둔다.
- 사용자 값을 `innerHTML`에 넣지 않는다. 가이드를 출력 Canvas에 그리지 않는다.
