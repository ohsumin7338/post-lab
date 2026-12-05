"""고정 검사 파일이 V0 때와 같은지 SHA-256으로 대조한다.

  python t05/tests/verify_fixed.py          대조만 한다 (실험 중 언제든)
  python t05/tests/verify_fixed.py --write  해시 목록을 새로 쓴다 (V0 커밋 전 준비 단계에서만. 실험 중 사용 금지)

이 스크립트를 믿지 않고 직접 확인하려면 프로젝트 루트에서:
  Git Bash:   sha256sum -c t05/FIXED_TESTS.sha256
  PowerShell: Get-FileHash t05/FIXED_TESTS.json -Algorithm SHA256   (각 파일 값을 목록과 비교)
  Git:        git diff --stat t05-v0 -- t05/FIXED_TESTS.json t05/FIXED_TESTS.sha256 t05/INITIAL_REQUEST.md t05/EXPERIMENT_PLAN.md t05/tests t05/fixtures t05/requirements.txt
"""
import hashlib
import pathlib
import sys

T05 = pathlib.Path(__file__).resolve().parent.parent
ROOT = T05.parent
LIST = T05 / "FIXED_TESTS.sha256"
FILES = [
    "t05/FIXED_TESTS.json",
    "t05/INITIAL_REQUEST.md",
    "t05/EXPERIMENT_PLAN.md",
    "t05/requirements.txt",
    "t05/fixtures/bg-9x16.png",
    "t05/tests/fixed_harness.py",
    "t05/tests/run_fixed_tests.py",
    "t05/tests/verify_fixed.py",
    "t05/tests/make_fixture.py",
]


def digest(rel):
    return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()


def verify(quiet=False):
    want = {}
    for line in LIST.read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            h, rel = line.split(maxsplit=1)
            want[rel.lstrip("*")] = h
    mismatch = []
    for rel in sorted(set(want) | set(FILES)):
        if rel not in want:
            mismatch.append(f"{rel}: 목록에 없음")
        elif not (ROOT / rel).is_file():
            mismatch.append(f"{rel}: 파일 없음")
        elif digest(rel) != want[rel]:
            mismatch.append(f"{rel}: 해시 다름")
    res = {"ok": not mismatch, "checked": len(want), "mismatch": mismatch}
    if not quiet:
        print("일치" if res["ok"] else "불일치")
        for m in mismatch:
            print("  ✗", m)
    return res


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--write" in sys.argv:
        LIST.write_bytes("".join(f"{digest(r)}  {r}\n" for r in FILES).encode("utf-8"))
        print(LIST.read_text(encoding="utf-8"))
    else:
        sys.exit(0 if verify()["ok"] else 1)
