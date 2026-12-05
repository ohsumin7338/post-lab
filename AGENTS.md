# POST LAB — 작업 규칙 (모든 AI·사람 공통)

브라우저 안에서만 동작하는 이미지·텍스트 편집기다. SKT ALEPH 과제 3의 결과물이며, `t05` 브랜치에서 과제 5 실험을 진행한다.
이 파일이 작업 규칙의 원본이다. `CLAUDE.md`는 이 파일을 불러오기만 한다.

- 과제 3의 공식 평가 기준: [docs/ASSIGNMENT_GUIDE.md](docs/ASSIGNMENT_GUIDE.md)
- 과제 5 실험: [t05/README.md](t05/README.md), [t05/INITIAL_REQUEST.md](t05/INITIAL_REQUEST.md), [t05/EXPERIMENT_PLAN.md](t05/EXPERIMENT_PLAN.md)
- 이전 대화 기록이나 개인 메모리 없이 **이 저장소의 문서만으로** 작업할 수 있어야 한다. 알게 된 사실은 저장소 문서에 남긴다.

## 바꾸면 안 되는 원칙

1. **정적 사이트다.** 빌드 도구·백엔드·외부 API·CDN을 넣지 않는다. ES 모듈 + CSS만 쓴다.
2. **사용자 데이터는 브라우저 밖으로 나가지 않는다.** `index.html`의 CSP가 `connect-src 'none'`이다. 이 줄을 풀지 않는다.
3. **미리보기와 다운로드는 같은 함수**(`renderer.js`의 `renderDoc`)로 그린다. 한쪽만 다르게 그리는 분기를 만들지 않는다.
4. **선택 테두리·핸들·안내선·안전영역 가이드는 DOM 오버레이**에만 그린다. 출력 Canvas에는 절대 그리지 않는다.
5. **사용자 문구는 `textContent`/`value`로만** 화면에 넣는다. `innerHTML`에 사용자·파일·JSON 값을 넣지 않는다.
6. **검증이 모두 끝난 뒤에만 상태를 바꾼다.** 이미지 불러오기와 JSON 가져오기 모두 해당한다.
7. 템플릿은 **UUID로만** 찾는다. 배열 위치를 식별자로 쓰지 않는다.
8. 저장 성공 메시지는 IndexedDB 트랜잭션의 `complete` 이후에만 띄운다.
9. **동작하지 않는 버튼을 두지 않는다.**

## 좌표 규칙

- 논리 크기 = 출력 크기: 1080×1080 / 1080×1350 / 1080×1920. 화면 크기는 CSS로만 바꾼다.
- 레이어의 `x`,`y`는 **중심점**이며 각각 캔버스 너비·높이로 나눈 값이다.
- `w`,`h`는 둘 다 **캔버스 너비**로 나눈 값이다(비율이 바뀌어도 도형이 찌그러지지 않는다).
- 글자 크기는 너비 1080 기준 px다. 문구 높이는 줄 수로 계산하며 저장하지 않는다.
- 이미지 자르기 위치 `offX`,`offY`는 남는 여백의 비율(-1~1)이다. 그래서 화면비가 바뀌어도 같은 초점을 유지한다.
- 속성 패널의 X, Y 값은 레이어 상자의 **왼쪽 위**(출력 px)다.
- 정렬 버튼과 끌기 스냅의 안쪽 여백 72px은 배치 편의 값이다. 과제 5의 SNS 안전영역 값과 다르다.

## 모듈

| 파일 | 역할 |
|---|---|
| `js/config.js` | 한계값·비율·글꼴 목록 |
| `js/state.js` | 문서 상태, 변경 함수, 변경 알림 |
| `js/history.js` | 실행 취소 이력(최대 50개) |
| `js/text.js` | 글꼴 로딩, 줄바꿈, 문구 크기 측정(`layoutText`) |
| `js/image.js` | 파일 검사 → 디코딩 → 메타데이터 없는 재인코딩 |
| `js/layers.js` | 레이어 생성·경계(`boundsOf`)·캔버스 이탈(`overflowOf`)·선택 판정 |
| `js/renderer.js` | Canvas 그리기(미리보기·다운로드·썸네일 공용) |
| `js/storage.js` | IndexedDB |
| `js/templates.js` | 기본 디자인 6종 |
| `js/schema.js` | 템플릿 데이터 검증 |
| `js/import-export.js` | PNG·JSON 내보내기, JSON 가져오기 |
| `js/stage.js` | 캔버스 위 선택·드래그·크기 조절·확대·오버레이 |
| `js/panels.js` | 왼쪽 도구 패널 7개 |
| `js/properties.js` | 오른쪽 속성 패널과 레이어 명령(`fitText` 포함) |
| `js/fields.js`, `js/ui.js` | 입력 부품 / 알림·대화상자 |
| `js/boot-check.js` | 파일을 바로 열었을 때와 모듈을 못 받았을 때의 안내 |
| `js/main.js` | 조립, 단축키, 다운로드 전 확인 |

데이터 구조를 바꾸면 `config.js`의 `SCHEMA_VERSION`, `schema.js`, `tests/`를 함께 고친다.

## 실행과 검사

모든 명령은 프로젝트 루트에서 실행한다. 경로는 상대경로만 쓴다. 검사에 필요한 패키지는 [t05/README.md](t05/README.md) 1절대로 `.venv`에 설치하고, 아래 `python`은 그 가상환경의 Python(Windows: `.venv\Scripts\python`)을 뜻한다.

```
python tools/serve.py 4175                      # 로컬 실행 → http://localhost:4175
python tests/run_tests.py --label 이름          # 기존 회귀 검사 60건 (실제 Edge)
python t05/tests/run_fixed_tests.py --record a  # 과제 5 고정 검사 10개 (AI A 공식 회차, B는 --record b)
python t05/tests/verify_fixed.py                # 고정 검사 파일 무결성
python tools/scan.py                            # 메타데이터·개인정보·비밀값 검사
python tests/make_report.py                     # 회귀 검사 결과 → tests/*.md (손으로 고치지 않는다)
```

- **기록:** 실행하지 않은 검사는 **미검증**으로 적는다. 결과·스크린샷·결함 이력·시간·요청 수를 지어내지 않는다.
- **결함 기록:** 결함 기록을 만들려고 정상 코드를 일부러 고장 내지 않는다.
- **검사 환경:** 자동 검사는 매번 새 임시 브라우저 컨텍스트에서 돈다. 사용자가 저장한 템플릿을 건드리지 않는다.
- **`tools/scan.py`:** `tests/evidence/scan/result.json`을 덮어쓴다. 실행 후 그 파일의 변경을 커밋할지 판단한다.

## 과제 5 실험 규칙

- **고치지 않는 파일:**
  - `t05/FIXED_TESTS.json`, `t05/FIXED_TESTS.sha256`, `t05/INITIAL_REQUEST.md`, `t05/EXPERIMENT_PLAN.md`, `t05/requirements.txt`
  - `t05/tests/`, `t05/fixtures/`

  검사가 틀렸다고 판단되면 고치지 말고 `t05/HANDOFF.md`와 사용자에게 보고한다.
- **공식 회차:** 실험 중 고정 검사 10개 전체 실행은 `--record a|b`로만 한다. 오류 회차는 실행기가 센다.
- **기록:** `t05/logs/`에는 실제로 관측한 값만 적는다. 모르는 값은 `null`이다.
- **브랜치:** `t05`에서만 작업한다. `main`(과제 3 배포본)에 합치지 않는다.
- **공개:** 사용자의 허락 없이 GitHub에 올리거나 배포하지 않는다.
- **커밋:** 커밋 작성자 이메일이 개인 주소가 아닌지 확인한다. 이 저장소는 GitHub noreply 주소를 쓴다(`git config user.email`).

## 하지 않는 일

- 사용자의 최종 검토 전 외부 공개 배포(GitHub·Vercel)
- `docs/SUBMISSION_TEMPLATE.md`의 "내가 직접 판단한 일"을 대신 지어 쓰기
- 다른 과제 폴더(자기소개 웹사이트·ZERO BREACH·과제 3 원본 POST-LAB 등) 수정
- 비밀값, 개인정보(전화번호·이메일·학번·주소), 특정 PC의 절대경로를 저장소에 넣기
