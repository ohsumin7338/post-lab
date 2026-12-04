# 미리보기와 다운로드 일치 검사

T03-C11, C12, C13의 기록이다.

- 실행: 2026-12-04T00:21:16+09:00
- 환경: Microsoft Edge 158.0.4370.45 (headless), Windows 10 (실제 OS는 Windows 11이며, 사용한 Python 3.9가 10으로 표시함)
- 결과: 4건 중 PASS 4건, FAIL 0건
- 이 문서는 `tests/make_report.py`가 실행 결과 파일에서 만들었다.

| 1:1 | 4:5 | 9:16 |
|---|---|---|
| ![1:1](evidence/preview/final/1x1-compare.png) | ![4:5](evidence/preview/final/4x5-compare.png) | ![9:16](evidence/preview/final/9x16-compare.png) |

왼쪽부터 미리보기, 다운로드 파일, 차이(8배 강조, 완전히 같으면 검정)다.

### P-1x1. 1:1 미리보기와 다운로드 일치: **PASS**

- 평가 항목: T03-C11
- 입력: photo.jpg(확대 130%, 위치 35/-60, 밝기 -25) + 네 귀퉁이 문구 + 줄바꿈 검사 문구
- 방법: 화면 Canvas 픽셀과 내려받은 PNG의 디코딩 픽셀을 전부 비교하고, 화면 스크린샷과도 대조
- 예상: 1080×1080px PNG이고 모든 픽셀이 같다. 선택 테두리는 파일에 없다

| 확인한 것 | 결과 | 관찰값 |
|---|---|---|
| 파일 크기 | ✓ | 1080×1080 PNG (새 디자인_1080x1080.png) |
| 다른 픽셀 0개 | ✓ | 0 / 1,166,400 |
| 검사 문구가 여러 줄로 자동 줄바꿈됨 | ✓ | ["가장자리 검사 ABC 123", "줄바꿈이 같은 곳에서", "일어나는지 보는 긴 문장입니다", "preview와 download가", "같아야 합니다"] |
| 내려받을 때 선택 테두리가 화면에 있었음(파일에는 없음) | ✓ |  |
| 화면 스크린샷과 배치 일치(평균 차이 3 미만) | ✓ | 0.96 / 255 |
| 콘솔 오류 없음 | ✓ |  |

증거: [1x1-screen.png](evidence/preview/final/1x1-screen.png), [1x1-preview.png](evidence/preview/final/1x1-preview.png), [1x1-download.png](evidence/preview/final/1x1-download.png), [1x1-compare.png](evidence/preview/final/1x1-compare.png)

### P-4x5. 4:5 미리보기와 다운로드 일치: **PASS**

- 평가 항목: T03-C12
- 입력: photo.jpg(확대 130%, 위치 35/-60, 밝기 -25) + 네 귀퉁이 문구 + 줄바꿈 검사 문구
- 방법: 화면 Canvas 픽셀과 내려받은 PNG의 디코딩 픽셀을 전부 비교하고, 화면 스크린샷과도 대조
- 예상: 1080×1350px PNG이고 모든 픽셀이 같다. 선택 테두리는 파일에 없다

| 확인한 것 | 결과 | 관찰값 |
|---|---|---|
| 파일 크기 | ✓ | 1080×1350 PNG (새 디자인_1080x1350.png) |
| 다른 픽셀 0개 | ✓ | 0 / 1,458,000 |
| 검사 문구가 여러 줄로 자동 줄바꿈됨 | ✓ | ["가장자리 검사 ABC 123", "줄바꿈이 같은 곳에서", "일어나는지 보는 긴 문장입니다", "preview와 download가", "같아야 합니다"] |
| 내려받을 때 선택 테두리가 화면에 있었음(파일에는 없음) | ✓ |  |
| 화면 스크린샷과 배치 일치(평균 차이 3 미만) | ✓ | 2.38 / 255 |
| 콘솔 오류 없음 | ✓ |  |

증거: [4x5-screen.png](evidence/preview/final/4x5-screen.png), [4x5-preview.png](evidence/preview/final/4x5-preview.png), [4x5-download.png](evidence/preview/final/4x5-download.png), [4x5-compare.png](evidence/preview/final/4x5-compare.png)

### P-9x16. 9:16 미리보기와 다운로드 일치: **PASS**

- 평가 항목: T03-C13
- 입력: photo.jpg(확대 130%, 위치 35/-60, 밝기 -25) + 네 귀퉁이 문구 + 줄바꿈 검사 문구
- 방법: 화면 Canvas 픽셀과 내려받은 PNG의 디코딩 픽셀을 전부 비교하고, 화면 스크린샷과도 대조
- 예상: 1080×1920px PNG이고 모든 픽셀이 같다. 선택 테두리는 파일에 없다

| 확인한 것 | 결과 | 관찰값 |
|---|---|---|
| 파일 크기 | ✓ | 1080×1920 PNG (새 디자인_1080x1920.png) |
| 다른 픽셀 0개 | ✓ | 0 / 2,073,600 |
| 검사 문구가 여러 줄로 자동 줄바꿈됨 | ✓ | ["가장자리 검사 ABC 123", "줄바꿈이 같은 곳에서", "일어나는지 보는 긴 문장입니다", "preview와 download가", "같아야 합니다"] |
| 내려받을 때 선택 테두리가 화면에 있었음(파일에는 없음) | ✓ |  |
| 화면 스크린샷과 배치 일치(평균 차이 3 미만) | ✓ | 2.47 / 255 |
| 콘솔 오류 없음 | ✓ |  |

증거: [9x16-screen.png](evidence/preview/final/9x16-screen.png), [9x16-preview.png](evidence/preview/final/9x16-preview.png), [9x16-download.png](evidence/preview/final/9x16-download.png), [9x16-compare.png](evidence/preview/final/9x16-compare.png)

### P-ratio. 화면비 왕복: **PASS**

- 입력: 1:1 → 4:5 → 9:16 → 1:1
- 방법: 문서와 픽셀을 처음과 비교
- 예상: 이미지 초점이 유지되고 돌아오면 처음과 같다

| 확인한 것 | 결과 | 관찰값 |
|---|---|---|
| 초점(가로 위치 80%) 유지 | ✓ | {"4:5": 0.8, "9:16": 0.8, "1:1": 0.8} |
| 문서 동일 | ✓ |  |
| 픽셀 동일 | ✓ |  |
