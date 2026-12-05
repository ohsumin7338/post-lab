# 인수인계 — SNS SAFE ZONE (AI A → AI B)

AI A(Claude Code)가 쓴 문서다. 이전 대화 없이 이 문서와 저장소만 읽고 이어서 작업할 수 있게 썼다.
작업 규칙은 [AGENTS.md](../AGENTS.md), 실험 규칙은 [EXPERIMENT_PLAN.md](EXPERIMENT_PLAN.md), 요구사항은 [INITIAL_REQUEST.md](INITIAL_REQUEST.md)가 원본이다.

## 1. 현재 버전

| 태그 | 내용 |
|---|---|
| `t05-v0` | 실험 시작 버전(커밋 `fa9274193b9c5a01c9d49a87fb5ecbf81668ff14`) |
| `t05-a-1` | 안전영역 기능(A 범위) 구현 커밋 `0d9ae0d4b96ced0d97fe00cf11a7cc085d934cde` |
| `t05-a-final` | 이 문서·기록을 포함한 A의 마지막 커밋. 코드는 `t05-a-1`과 같다. ID는 `git rev-parse t05-a-final^{commit}`으로 확인 |

브랜치는 `t05`. `main`에 합치지 않는다.

## 2. 실행·검사 방법

모두 프로젝트 루트에서. 설치는 [README.md](README.md) 1절(`.venv` + `t05/requirements.txt`).

```
.venv\Scripts\python t05/tests/verify_fixed.py                 # 시작할 때 무결성 확인
.venv\Scripts\python tools/serve.py 4175                       # 화면 확인 → http://localhost:4175
.venv\Scripts\python t05/tests/run_fixed_tests.py --record b   # B 공식 회차(10개 전체는 이것으로만)
.venv\Scripts\python tests/run_tests.py --label t05-b          # 기존 회귀 60건
```

- Windows 콘솔(cp949)에서 한글·특수문자 출력 오류가 나면 `PYTHONIOENCODING=utf-8`을 붙인다(Git Bash 기준. PowerShell은 `$env:PYTHONIOENCODING='utf-8'`).
- `tests/run_tests.py`는 실행할 때 `tests/fixtures/*.json`을 새 시각·ID로 다시 만든다. 내용 변화가 아니므로 A는 `git checkout -- tests/fixtures/`로 되돌렸다. 결과는 `tests/evidence/<묶음>/<라벨>/result.json`에 남는다.
- `tests/make_report.py`(과제 3 보고서 생성)는 A가 실행하지 않았다.

## 3. 검사 결과 (A, 실제 실행값)

**고정 검사 공식 회차** — `t05/results/ai-a-results.json`

| 회차 | 커밋 | 결과 | 비고 |
|---|---|---|---|
| `a-01` | `t05-a-1` (작업 트리 깨끗) | PASS 7 / FAIL 3 | T07·T08·T09 FAIL: `#safe-fix`, `#safe-fix-all`이 없음(B 범위). 계획상 정상 |

- 공식 회차 1, **오류 회차 1**.
- 그 전에 `--label a-dev1`로 10개 전체를 한 번 확인 실행했다(결과 같음, `t05/results/runs/a-dev1.json`). **규칙 위반**: 실험 중 10개 전체 실행은 `--record`로만 해야 했다. 회차에는 들어가지 않으며 결과 파일은 지우지 않고 남겼다.

**기존 회귀 검사** (`--label t05-a`, `t05-a-1` 코드): 60건 중 **59 PASS**, FAIL 1건은 알려진 FAIL(edge 5, 국기 이모지)뿐. 새 FAIL 없음. 증거: `tests/evidence/*/t05-a/`.

## 4. 구현한 것과 위치

새 파일 **`js/safezone.js`** 하나에 모았다.

| 함수 | 하는 일 |
|---|---|
| `safeZoneOf(ratio)` | 안전영역 `{left, top, right, bottom}`(출력 px 정수). 여백 = `round(W×x)`, `round(H×y)` |
| `isChecked(l)` | 검사 대상: `type==='text'`, `visible`, `text.trim()`이 비어 있지 않음 |
| `textExtentOf(l, ratio)` | **렌더링 경계**. `boundsOf` + `layoutText`로 각 줄의 정렬 시작~끝 중 최좌·최우, 세로는 `boundsOf().y ~ +layoutText().height`. `renderer.js`의 `drawText`와 같은 식 |
| `safeSidesOf(l, ratio)` | 이탈 방향 키 배열 `['top','bottom','left','right']` 중 해당하는 것. 허용 오차 0.5px(`SAFE_TOLERANCE`) |
| `SIDE_WORDS` | `top→상단, bottom→하단, left→좌측, right→우측` |
| `riskyLayers(doc)` | 위험 문구 배열 |
| `isSafeZoneOn()`, `setSafeZone(on)` | 표시 상태(모듈 변수 `shown`, 처음 `false`). 문서·이력·JSON에 넣지 않는다 |
| `syncSafeZone()` | 화면 요소 갱신(가이드 위치·data 속성, 상태, 경고) |

- **`js/config.js`**: `SAFE_MARGIN`(비율별 여백 비율), `SAFE_TOLERANCE`(0.5) 추가.
- **`index.html`**:
  - `#safe-zone-toggle`: `#stage-bar .quick` 안, '문구 추가' 옆 버튼. `aria-pressed`.
  - `#safe-zone`: `#overlay` 안 첫 자식 div(`pointer-events: none`). 위치는 **퍼센트**로 줘서 확대·축소와 무관하게 `#canvas`에 비례한다. `.guide` 클래스는 쓰지 않는다.
  - `#safe-bar`(ON일 때만 보임): `#stage`와 `#stage-status` 사이 줄. 안에 `#safe-zone-status`(`data-risky`)와 `#safe-zone-warn.warn`(안에 `<p>` 하나).
- **`css/editor.css`**: `#workspace` 행을 4개로(`auto 1fr auto auto`), `#safe-zone`·`#safe-bar` 스타일.
- **`js/main.js`**: `paint()` 끝에 `syncSafeZone()` 한 줄.

**실시간 검사 연결 지점:** 문서 변경과 선택 변경은 모두 `state.js`의 `emit` → `main.js` `refresh` → `requestAnimationFrame(paint)`로 모인다. 끌기(`stage.js` `moveLayer`/`resizeLayer` → `changeLayer`), 속성 패널 입력, 비율 변경 모두 이 길을 탄다. 그래서 `paint()`에서 `syncSafeZone()`만 부르면 된다. 토글 클릭은 `setSafeZone`이 직접 `syncSafeZone()`을 부른다.

**다운로드 제외:** 가이드·경고는 DOM에만 있고 `renderer.js`는 바꾸지 않았다. T10 PASS.

**기존 기능은 그대로:** `overflowOf`, `#overflow-warn`, `fitText`, 다운로드 전 확인 창, 72px 정렬·스냅을 건드리지 않았다.

## 5. 남은 일 (B 범위) — 필요한 정보

요구사항 원문은 [INITIAL_REQUEST.md](INITIAL_REQUEST.md) 5·6절. 검사 정의는 `FIXED_TESTS.json`의 T07·T08·T09.

1. **`#safe-fix`** 버튼을 `#safe-zone-warn` 안에 넣는다(지금 `<p>`만 있다. `index.html`의 `#safe-zone-warn`에 버튼을 추가하거나 `safezone.js`에서 만든다).
2. **`#safe-fix-all`** 버튼: ON일 때 보여야 한다. `#safe-bar` 안에 넣으면 ON/OFF가 자동으로 따라간다.
3. 보정 계산(제안): `textExtentOf`로 경계 `e`를 구하고, 이동량 `dx = e.left < z.left ? z.left - e.left : e.right > z.right ? z.right - e.right : 0`(세로도 같음). 이탈 판정은 0.5 오차를 쓰지만, 이동 목표는 경계를 정확히 맞춘다. 레이어 좌표는 **중심점 비율**이다: `x += dx / W`, `y += dy / H`(`AGENTS.md` 좌표 규칙).
4. 보정 불가: 경계 폭 `> z.right - z.left`(972) 또는 높이 `> z.bottom - z.top`이면 옮기지 않고, `toast(...)`(`js/ui.js`) 또는 `#safe-zone-warn`에 **'위치 이동만으로'**가 들어간 안내를 띄운다.
5. 잠긴 문구(`l.locked`)는 옮기지 않고 잠김을 안내한다.
6. 실행 취소 한 번: `state.js`의 `change(fn)`은 호출 한 번에 이력 1개를 남긴다(`key`를 주면 1초 안의 같은 key 변경과 합쳐짐). 일괄 보정은 `change(doc => { …여러 레이어의 x, y 수정… })` 한 번으로 하면 된다. `changeLayer`를 레이어마다 부르면 이력이 여러 개 생긴다.
7. 정상 문구는 건드리지 않는다(T08 N 레이어는 x, y도 그대로여야 한다).

## 6. 알려진 문제·주의사항

- **회귀 검사 실행 시 `tests/fixtures/*.json`이 바뀐다** → 2절 참고.
- 검사 대상이 아닌 문구(숨김·공백뿐)를 선택하면 경고는 보이지 않는다(`safeSidesOf`가 빈 배열).
- 안전영역 ON이면 `#safe-bar` 줄이 생겨 `#stage` 높이가 줄고, '맞춤' 확대율이 조금 바뀐다(ResizeObserver가 다시 배치). 가이드는 퍼센트 위치라 영향 없다.
- `tools/scan.py`는 `.gitignore`된 `.venv/`까지 훑어 로컬 경로 경고를 낸다. A의 실행에서 `.venv/` 밖의 경고는 0건이었고, `.venv` 경고가 기록되지 않도록 `tests/evidence/scan/result.json`은 되돌려 커밋하지 않았다.
- 고정 검사 파일·실행 코드에서 틀린 점은 발견하지 못했다.
- 시도했다가 버린 방법: 가이드 바깥을 큰 `box-shadow`로 어둡게 칠하는 방식. `#board`가 `overflow: hidden`이 아니라 작업 영역 전체가 칠해져서 점선 테두리만 남겼다.

## 7. 사용량 기록 현황

- `t05/logs/usage-a.json`, `t05/logs/timeline.json`에 A가 직접 관측한 값만 적었다. 요청을 보낸 시각과 종료 시각은 A가 볼 수 없어 `null`이다. **사용자가 화면 시계로 채운다.**
- 이 세션의 사용자 메시지: (1) "새 세션"(작업 지시 없음), (2) `INITIAL_REQUEST.md` 본문. (1)을 요청 수에 넣을지는 사용자가 정한다.
