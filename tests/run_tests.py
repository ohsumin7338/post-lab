"""전체 자동 검사. 실제 Edge(Chromium)를 새 임시 프로필로 띄워 화면을 직접 조작한다.

  python tests/run_tests.py                  모든 검사 → tests/evidence/<검사>/final/
  python tests/run_tests.py edge crud        고른 검사만
  python tests/run_tests.py --label run1 edge  결과 폴더 이름 지정
필요: pip install playwright pillow numpy (브라우저는 설치된 Edge를 사용)
"""
import argparse
import importlib
import platform
import sys

from harness import Recorder, app

SUITES = ["edge", "edit", "preview", "crud", "json", "ui", "final"]

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("suites", nargs="*", default=[])
    ap.add_argument("--label", default="final")
    args = ap.parse_args()
    failed = 0
    with app() as (browser, url):
        env = f"Microsoft Edge {browser.version} (headless), {platform.system()} {platform.release()}"
        for name in args.suites or SUITES:
            print(f"\n■ {name}")
            rec = Recorder(name, args.label, env)
            try:
                importlib.import_module(f"suite_{name}").run(browser, url, rec)
            finally:
                failed += rec.save()
    print(f"\n실패 {failed}건" if failed else "\n모두 통과")
    sys.exit(bool(failed))
