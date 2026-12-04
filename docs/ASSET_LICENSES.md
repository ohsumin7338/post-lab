# 자료 출처와 사용 권한

## 완성 이미지 (예제)

세 이미지는 **예제**입니다. 최종 제출용은 제출자가 고르거나 직접 만든 뒤 아래 표를 갱신해야 합니다.

| 파일 | 문구 | 들어간 그림 | 제작 방식 | 외부 원본 |
|---|---|---|---|---|
| `examples/1_recruit_1x1.png` | 새로운 도전, 함께 시작해요. | `source/summit.png` | AI(Claude Code)가 작성한 `tools/make_art.py` 코드로 그림 | 없음 |
| `examples/2_event_4x5.png` | 작은 아이디어가 만드는 큰 변화. | `source/growing-dots.png` | 같음 | 없음 |
| `examples/3_story_9x16.png` | 오늘의 기록이 내일의 성장을 만든다. | `source/night-hill.jpg` | 같음 | 없음 |

- 문구: 과제 기획서에 제출자가 적은 초기 제안을 그대로 썼습니다. 날짜, 장소 같은 보조 문구는 AI가 지은 예시입니다.
- 배치: AI가 `tools/make_examples.py`로 실제 편집기를 조작해 만들고 `PNG 다운로드`로 받았습니다.
- 사진, 타인의 그림, 기관 로고, 이미지 생성 모델의 결과물은 쓰지 않았습니다.
- 원본 출처 URL: 외부 원본이 없어 적을 주소가 없습니다.

### 제출자가 확인할 것 (T03-C27)

- [ ] 최종 제출 이미지 3장을 골랐다.
- [ ] 직접 만든 이미지는 ‘본인 제작’으로, AI가 만든 예제를 그대로 쓰면 그 사실대로 기록했다.
- [ ] 다른 사람의 사진을 넣었다면 원본 주소와 허가 근거를 적었다.

## 기본 제공 디자인 6종, 아이콘, 로고

`js/templates.js`, `index.html`, `assets/icons/favicon.svg`에 코드로 직접 구성했습니다(AI 작성). 외부 리소스가 없습니다. 데이터 인사이트 카드의 숫자는 지어낸 예시이며 카드 안에도 그렇게 적혀 있습니다.

## 글꼴

모두 SIL Open Font License 1.1입니다. 웹사이트에 넣어 재배포할 수 있고 만든 이미지도 자유롭게 쓸 수 있습니다(글꼴만 따로 파는 것은 금지).

| 글꼴 | 파일 | 출처 | 가공 | 라이선스 전문 |
|---|---|---|---|---|
| Noto Sans KR 2.04 | `noto-sans-kr-core/ext.woff2` | Windows에 포함된 원본 파일. 글꼴 안에 OFL 1.1이 적혀 있음. 공식 배포처 https://fonts.google.com/noto/specimen/Noto+Sans+KR | 한글·라틴만 남기고 두 조각으로 나눔 | `assets/fonts/LICENSE-NotoSansKR.txt` |
| Noto Serif KR 2.02 | `noto-serif-kr-core/ext.woff2` | 같음. https://fonts.google.com/noto/specimen/Noto+Serif+KR | 같음 | `assets/fonts/LICENSE-NotoSerifKR.txt` |
| Anton | `anton-latin.woff2` | 과제 1에서 쓰던 파일을 복사. https://github.com/googlefonts/AntonFont | 없음 | `assets/fonts/LICENSE-Anton.txt` |

이모지는 글꼴을 넣지 않고 보는 사람의 운영체제 글꼴을 씁니다. 완성 예제 3장에는 이모지가 없습니다.

## 검사용 파일

`tests/fixtures/`의 이미지는 `tests/make_fixtures.py`가 그린 눈금과 도형입니다. GPS를 넣은 검사 이미지는 실행할 때 임시 폴더에만 만들며 저장소에 없습니다.
