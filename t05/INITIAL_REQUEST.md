# 최초 개발 요청 — SNS SAFE ZONE

POST LAB 편집기에 **SNS SAFE ZONE — 콘텐츠 안전영역 검사 및 자동 위치 보정** 기능을 추가한다. SNS 앱 UI에 가려지는 가장자리를 피해 문구를 배치하게 돕는다.

## 0. 시작
- 먼저 `AGENTS.md`, `t05/EXPERIMENT_PLAN.md`, (있으면) `t05/HANDOFF.md`를 읽는다.
- 담당 범위·기록 이름·종료 조건은 EXPERIMENT_PLAN.md 3절을 따른다. `t05/HANDOFF.md`가 없으면 첫 작업자(AI A 범위), 있으면 이어받는 작업자(AI B 범위)다.
- 시작 때 `python t05/tests/verify_fixed.py`로 무결성 확인.

## 1. 현재 상태
- 과제 3 제출본(`t03-submission`)에서 출발한 정적 편집기(ES 모듈, Canvas 2D, IndexedDB). 빌드 도구·서버·외부 API 없음.
- 기존 회귀 검사 60건 중 59 PASS, 알려진 FAIL 1건(극단 입력 5번, 국기 이모지). 기준: `t05/results/regression-baseline.json`.
- 아래 기존 기능은 그대로 두고 안전영역은 **별도 기능**으로 만든다: `js/layers.js`의 `overflowOf`(캔버스 가장자리 이탈), `js/properties.js`의 `fitText`(글자 크기 자동 맞춤), `js/main.js`의 다운로드 전 확인 창, 정렬·스냅 여백 72px.

## 2. 안전영역 (자체 편집 기준, 특정 SNS 공식 규격이라 표현하지 않음)
| 비율 | 출력 | 좌우·상하 여백 | (left,top)~(right,bottom) |
|---|---|---|---|
| 1:1 | 1080×1080 | 5%·5% | (54,54)~(1026,1026) |
| 4:5 | 1080×1350 | 5%·5% | (54,68)~(1026,1282) |
| 9:16 | 1080×1920 | 5%·15% | (54,288)~(1026,1632) |
- 여백은 각각 반올림. 화면 축소 좌표가 아닌 **출력 이미지 좌표**로 계산·검사한다.

## 3. 렌더링 경계
문구 상자가 아닌 **실제 줄 배치 경계**로 검사한다(`renderer.js`의 `drawText`와 같은 계산).
- 가로: 각 줄을 정렬대로 그린 시작~끝(줄 폭 `layoutText`의 `line.width`) 중 최좌·최우
- 세로: `boundsOf().y` ~ 그 값 + `layoutText().height`. 글리프 잉크 돌출 제외.
- 경계에 닿으면 정상. 허용 오차 0.5px: left < 안전.left−0.5 좌측, top < 안전.top−0.5 상단, right > 안전.right+0.5 우측, bottom > 안전.bottom+0.5 하단 이탈.
- 대상: 보이는(`visible`) 문구 중 공백뿐이 아닌 것. 이미지·도형 제외.

## 4. 기능 요구사항
1. 비율별 안전영역 가이드를 편집용 DOM 오버레이로만 표시(출력 Canvas에 그리지 않음).
2. 표시 ON/OFF 토글, 처음은 OFF. 화면 상태일 뿐 문서·템플릿·JSON에 저장하지 않고 스키마를 바꾸지 않으며 실행 취소 이력을 만들지 않는다.
3. 상단·하단·좌측·우측 이탈 방향을 각각 알린다.
4. 끌기, 속성 패널 이동, 크기·내용·줄 간격·영역 너비·비율 변경 시 **즉시 재검사**.
5. 선택 문구가 위험하면 경고와 **선택 문구 자동 위치 보정** 버튼.
6. **위험 문구 일괄 보정** 버튼.
7. 정상 문구는 위치를 포함해 아무것도 바꾸지 않는다.
8. 가이드·경고는 다운로드 PNG, 미리보기 Canvas, 썸네일에 들어가지 않는다.
9. 기존 `#overflow-warn`과 다운로드 전 확인 창은 지금처럼 동작한다.

## 5. 자동 위치 보정
- **x, y만** 바꾼다. 내용·크기·글꼴·굵기·색상·정렬·불투명도·줄 간격·자간·영역 너비·잠금·표시 상태·레이어 순서는 그대로.
- **최소 이동:** 벗어난 축만 벗어난 만큼. 좌측 이탈은 left=안전.left, 우측 이탈은 right=안전.right가 되게 옮긴다(세로도 같음).
- **보정 불가:** 경계 폭 > 972px 또는 높이 > 그 비율의 안전영역 높이(1:1 972, 4:5 1214, 9:16 1344)면 옮기지 않고 그대로 둔다. 글자 크기나 영역 너비를 줄이라는 안내에 '위치 이동만으로'를 반드시 넣는다.
- **잠긴 문구:** 옮기지 않고 잠김을 안내한다.
- **일괄 보정:** 보정 가능한 위험 문구만 옮기고 보정할 수 없는 문구 수를 안내한다. 한 번의 보정은 실행 취소 한 번으로 되돌린다.

## 6. 화면 접점 (고정 검사 계약, 상세는 `t05/FIXED_TESTS.json`의 `uiContract`)
- `#safe-zone-toggle`: 항상 보임, `aria-pressed` true/false
- `#safe-zone`: ON일 때만 보임, 출력 px 정수 `data-left`·`data-top`·`data-right`·`data-bottom`, 위치는 `#canvas` 표시 영역에 비례(오차 1.5 CSS px), `.guide` 클래스 미사용
- `#safe-zone-status`: ON일 때 보임, `data-risky`=위험 문구 수
- `#safe-fix-all`: ON일 때 보이는 일괄 보정 버튼
- `#safe-zone-warn`: ON이고 선택 문구가 위험할 때만 보임, 벗어난 방향 단어만 포함
- `#safe-fix`: `#safe-zone-warn` 안의 선택 보정 버튼
- 보정 불가 안내: `#safe-zone-warn` 또는 `#toasts`에 '위치 이동만으로'
- 검사가 쓰는 기존 이름(속성 패널 입력칸, `#quick-text`, `#layer-list`, `/js/state.js`의 `state`, `/js/layers.js`의 `boundsOf`, `/js/text.js`의 `layoutText`·`ensureFonts`, `/js/config.js`의 `RATIOS`)과 의미를 바꾸지 않는다.

## 7. 유지 조건
- 과제 3 기능·디자인 유지. 회귀 검사(`python tests/run_tests.py`)에 알려진 1건 외 새 FAIL 금지.
- AGENTS.md 원칙 준수(사용자 데이터 외부 전송 금지, `innerHTML`에 사용자 값 금지, 미리보기·다운로드 같은 함수, 동작 안 하는 버튼 금지).
- 고치지 않는 파일: `t05/FIXED_TESTS.json`, `t05/FIXED_TESTS.sha256`, `t05/INITIAL_REQUEST.md`, `t05/EXPERIMENT_PLAN.md`, `t05/requirements.txt`, `t05/tests/`, `t05/fixtures/`. 검사가 틀렸다고 보이면 고치지 말고 인수인계 문서와 사용자에게 보고한다.
- 실행하지 않은 검사를 통과로 적지 않고 결과·시간·요청 수를 지어내지 않는다.
- `main`에 합치지 않는다. 사용자 허락 없이 GitHub 업로드·배포하지 않는다.

## 8. 완료 기준
- 담당 범위 종료: EXPERIMENT_PLAN.md 3절의 범위와 공식 회차(`python t05/tests/run_fixed_tests.py --record <a|b>`), 커밋·태그, 기록(`t05/logs/`, `t05/results/`, `t05/versions.json`, 인수인계 문서) 갱신.
- 기능 전체 완료: 마지막 커밋의 공식 회차 10개 모두 PASS(무결성 일치, 작업 트리 깨끗), 회귀 검사 새 FAIL 없음, 4절 요구사항이 화면에서 모두 동작.
