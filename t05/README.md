# 과제 5 실험 폴더

| 파일 | 내용 | 실험 중 수정 |
|---|---|---|
| [INITIAL_REQUEST.md](INITIAL_REQUEST.md) | AI A·B 공통 최초 개발 요청 | 금지 |
| [EXPERIMENT_PLAN.md](EXPERIMENT_PLAN.md) | 사용량 상한, 담당 범위, 오류 회차 정의, 진행 순서 | 금지 |
| [FIXED_TESTS.json](FIXED_TESTS.json) | 고정 검사 10개의 입력·절차·기대 결과 | 금지 |
| [FIXED_TESTS.sha256](FIXED_TESTS.sha256) | 고정 검사 파일 해시 목록 | 금지 |
| `requirements.txt`, `tests/`, `fixtures/` | 고정 검사 실행 코드와 입력 이미지 | 금지 |
| `results/` | 기준 결과, 회차 결과(실행기가 씀), 회귀 기준 | 실행기가 추가 |
| `logs/` | 시간·요청 수·사건 기록 | 관측한 값만 기록 |
| `versions.json` | 버전(커밋) 기록 | 커밋 뒤 다음 커밋에서 기록 |
| `HANDOFF.md` | AI A가 쓰는 인수인계 문서 | AI A 작성 |
| `archive/` | 이전 V0 후보의 최초 요청 원문 보존본. 작업 기준이 아니다 | 금지 |

모든 명령은 **프로젝트 루트**(`index.html`이 있는 폴더)에서 실행한다.

## 1. 준비 (처음 한 번)

필요한 것: Python 3.9 이상, Microsoft Edge. Edge가 없으면 아래 2번의 Chromium을 쓴다.

```
python -m venv .venv
.venv\Scripts\python -m pip install -r t05/requirements.txt
```

macOS·Linux에서는 `.venv/bin/python`을 쓴다. Edge가 없으면 아래를 한 번 실행하고, 검사할 때 `--browser chromium`을 붙인다.

```
.venv\Scripts\python -m playwright install chromium
```

`.venv/`는 `.gitignore`에 들어 있어 커밋되지 않는다.

## 2. 고정 검사 10개

```
.venv\Scripts\python t05/tests/verify_fixed.py                  # 고정 파일이 V0와 같은지 확인
.venv\Scripts\python t05/tests/run_fixed_tests.py --record a    # AI A 공식 회차
.venv\Scripts\python t05/tests/run_fixed_tests.py --record b    # AI B 공식 회차
.venv\Scripts\python t05/tests/run_fixed_tests.py --label 확인용 --only T02 T03   # 일부만 확인(회차 아님)
```

**동작 방식**
- 검사 코드가 프로젝트 루트를 `127.0.0.1`의 임의 포트로 직접 띄운다. 따로 서버를 켤 필요가 없다.
- 검사마다 빈 저장 공간의 새 브라우저 컨텍스트를 쓴다. 사용자의 브라우저 프로필이나 저장한 템플릿은 건드리지 않는다.
- 화면은 1366×768, 배율 1, `ko-KR`이다.
- 실제로 버튼을 누르고 입력칸에 값을 넣는다. 확인은 화면 요소, 캔버스 픽셀, 다운로드한 PNG로 한다.

**결과 상태**
- `PASS`, `FAIL`, `NOT_RUN`(실행하지 않음) 세 가지다.
- 기능 요소가 없으면 FAIL이며 이유가 함께 적힌다. 예: `[기능] 안전영역 토글(#safe-zone-toggle)가 화면에 없음`
- 준비 단계에서 기존 기능으로 만든 상태가 정의와 다르면 `[준비]` FAIL이다.

**결과 파일**
- `t05/results/runs/<이름>.json`
- 화면 증거: `t05/results/evidence/<이름>/`
- `--record` 실행은 `t05/results/ai-a-results.json`(또는 `ai-b-results.json`)에 회차가 추가되고 오류 회차가 다시 계산된다.

**종료 코드:** FAIL이 있으면 1, 없으면 0이다.

## 3. 무결성 직접 확인

검사 스크립트를 믿지 않고 직접 확인할 수도 있다.

```
sha256sum -c t05/FIXED_TESTS.sha256                       # Git Bash
git diff --stat t05-v0 -- t05/FIXED_TESTS.json t05/FIXED_TESTS.sha256 t05/INITIAL_REQUEST.md t05/EXPERIMENT_PLAN.md t05/requirements.txt t05/tests t05/fixtures
```

- 두 번째 명령은 출력이 없어야 한다.
- `verify_fixed.py`와 실행기는 두 가지를 모두 대조한다: 해시 목록, 그리고 Git 태그 `t05-v0` 안의 같은 파일. 태그가 없거나 내용이 다르면 그 실행은 공식 회차가 아니다. 저장소를 다른 곳으로 넘길 때는 태그도 함께 넘긴다.
- `git rev-parse t05-v0`가 과제 플랫폼에 등록한 V0 커밋 ID와 같은지도 확인한다.
- `.gitattributes`가 `t05/` 아래 텍스트 파일을 항상 LF로 받게 한다. 그래서 Windows에서 새로 복제해도 해시가 같다.

## 4. 기존 회귀 검사 60건 (별도 집계)

```
.venv\Scripts\python -m pip install -r t05/requirements.txt   # 같은 패키지를 쓴다
.venv\Scripts\python tests/run_tests.py --label t05-a
```

- 결과는 `tests/evidence/<검사>/t05-a/`에 남는다.
- 기준은 59 PASS와 알려진 FAIL 1건(극단 입력 5번 국기 이모지)이다. [results/regression-baseline.json](results/regression-baseline.json)
- 고정 검사 10개와 섞어 세지 않는다.

## 5. 편집기 직접 실행

```
python tools/serve.py 4175
```

이후 `http://localhost:4175`에 접속한다. 과제 3 원본 폴더와 동시에 켤 때 포트가 겹치지 않도록 4175를 쓴다.
