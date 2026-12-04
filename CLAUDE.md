# POST LAB — 작업 규칙

브라우저 안에서만 동작하는 이미지·텍스트 편집기. SKT ALEPH 과제 3 결과물.
공식 평가 기준은 [docs/ASSIGNMENT_GUIDE.md](docs/ASSIGNMENT_GUIDE.md)이고 다른 모든 결정보다 우선한다.

## 바꾸면 안 되는 원칙

1. **정적 사이트다.** 빌드 도구·백엔드·외부 API·CDN을 넣지 않는다. ES 모듈 + CSS만 쓴다.
2. **사용자 데이터는 브라우저 밖으로 나가지 않는다.** `index.html`의 CSP가 `connect-src 'none'`이다. 이 줄을 풀지 않는다.
3. **미리보기와 다운로드는 같은 함수**(`renderer.js`의 `renderDoc`)로 그린다. 한쪽만 다르게 그리는 분기를 만들지 않는다.
4. **선택 테두리·핸들·안내선은 DOM 오버레이**에만 그린다. 출력 Canvas에는 절대 그리지 않는다.
5. **사용자 문구는 `textContent`/`value`로만** 화면에 넣는다. `innerHTML`에 사용자·파일·JSON 값을 넣지 않는다.
6. **검증이 모두 끝난 뒤에만 상태를 바꾼다.** 이미지 불러오기와 JSON 가져오기 모두 해당한다.
7. 템플릿은 **UUID로만** 찾는다. 배열 위치를 식별자로 쓰지 않는다.
8. 저장 성공 메시지는 IndexedDB 트랜잭션의 `complete` 이후에만 띄운다.
9. **동작하지 않는 버튼을 두지 않는다.**

## 좌표 규칙

- 논리 크기 = 출력 크기: 1080×1080 / 1080×1350 / 1080×1920. 화면 크기는 CSS로만 바꾼다.
- 레이어의 `x`,`y`는 **중심점**이며 각각 캔버스 너비·높이로 나눈 값이다.
- `w`,`h`는 둘 다 **캔버스 너비**로 나눈 값이다(비율이 바뀌어도 도형이 찌그러지지 않는다).
- 글자 크기는 너비 1080 기준 px. 문구 높이는 줄 수로 계산하며 저장하지 않는다.
- 이미지 자르기 위치 `offX`,`offY`는 남는 여백의 비율(-1~1)이라 화면비가 바뀌어도 같은 초점을 유지한다.

## 모듈

| 파일 | 역할 |
|---|---|
| `js/config.js` | 한계값·비율·글꼴 목록 |
| `js/state.js` | 문서 상태, 변경 함수, 변경 알림 |
| `js/history.js` | 실행 취소 이력(최대 50개) |
| `js/text.js` | 글꼴 로딩, 줄바꿈, 문구 크기 측정 |
| `js/image.js` | 파일 검사 → 디코딩 → 메타데이터 없는 재인코딩 |
| `js/layers.js` | 레이어 생성·경계·선택 판정 |
| `js/renderer.js` | Canvas 그리기(미리보기·다운로드·썸네일 공용) |
| `js/storage.js` | IndexedDB |
| `js/templates.js` | 기본 디자인 6종 |
| `js/schema.js` | 템플릿 데이터 검증 |
| `js/import-export.js` | PNG·JSON 내보내기, JSON 가져오기 |
| `js/stage.js` | 캔버스 위 선택·드래그·크기 조절·확대 |
| `js/panels.js` | 왼쪽 도구 패널 7개 |
| `js/properties.js` | 오른쪽 속성 패널과 레이어 명령 |
| `js/fields.js`, `js/ui.js` | 입력 부품 / 알림·대화상자 |
| `js/boot-check.js` | 파일을 바로 열었을 때의 안내 |
| `js/main.js` | 조립과 단축키 |

데이터 구조를 바꾸면 `config.js`의 `SCHEMA_VERSION`, `schema.js`, `tests/`를 함께 고친다.

## 검사

```
python tools/serve.py                   # 로컬 실행 → http://localhost:4173
python tests/run_tests.py               # 전체 자동 검사 (실제 Edge/Chromium)
python tools/scan.py                    # 메타데이터·개인정보·비밀값 검사
python tests/make_report.py             # 실행 결과 → tests/*.md (손으로 고치지 않는다)
```

- 실행하지 않은 검사는 **미검증**으로 적는다. 결과·스크린샷·결함 이력을 지어내지 않는다.
- 결함 기록을 만들려고 정상 코드를 일부러 고장 내지 않는다.
- 자동 검사는 매번 새 임시 브라우저 프로필에서 돈다. 사용자가 저장한 템플릿을 건드리지 않는다.

## 하지 않는 일

- 사용자의 최종 검토 전 외부 공개 배포(GitHub·Vercel)
- `docs/SUBMISSION_TEMPLATE.md`의 "내가 직접 판단한 일"을 대신 지어 쓰기
- 이웃 폴더의 자기소개 웹사이트·ZERO BREACH 수정
