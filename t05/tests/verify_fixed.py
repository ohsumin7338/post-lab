"""고정 검사 파일이 V0 때와 같은지 SHA-256으로 대조한다.

  python t05/tests/verify_fixed.py          대조만 한다 (실험 중 언제든)
  python t05/tests/verify_fixed.py --write  해시 목록을 새로 쓴다 (V0 커밋 전 준비 단계에서만. 실험 중 사용 금지)

대조는 두 가지다.
  1) 작업 폴더의 파일 ↔ t05/FIXED_TESTS.sha256 목록
  2) 작업 폴더의 파일과 목록 ↔ Git 태그 t05-v0 안의 같은 파일 (목록을 함께 고쳐 쓴 경우도 잡는다)
태그 t05-v0가 없으면 2)는 '태그 없음'으로 남고, 그 실행은 공식 회차가 될 수 없다.

이 스크립트를 믿지 않고 직접 확인하려면 프로젝트 루트에서:
  Git Bash:   sha256sum -c t05/FIXED_TESTS.sha256
  PowerShell: Get-FileHash t05/FIXED_TESTS.json -Algorithm SHA256   (각 파일 값을 목록과 비교)
  Git:        git diff --stat t05-v0 -- t05/FIXED_TESTS.json t05/FIXED_TESTS.sha256 t05/INITIAL_REQUEST.md t05/EXPERIMENT_PLAN.md t05/tests t05/fixtures t05/requirements.txt
"""
import hashlib
import pathlib
import subprocess
import sys

T05 = pathlib.Path(__file__).resolve().parent.parent
ROOT = T05.parent
LIST = T05 / "FIXED_TESTS.sha256"
V0_TAG = "t05-v0"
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


def _git_bytes(*args):
    try:
        r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True)
    except OSError:
        return None
    return r.stdout if r.returncode == 0 else None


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

    # Git 태그 V0와 대조
    tag_commit = _git_bytes("rev-parse", "--verify", "--quiet", f"{V0_TAG}^{{commit}}")
    if tag_commit is None:
        v0 = {"tag": V0_TAG, "commit": None, "state": "태그 없음"}
    else:
        v0_bad = []
        for rel in FILES + ["t05/FIXED_TESTS.sha256"]:
            blob = _git_bytes("show", f"{V0_TAG}:{rel}")
            if blob is None:
                v0_bad.append(f"{rel}: V0에 없음")
            elif not (ROOT / rel).is_file() or hashlib.sha256(blob).digest() != hashlib.sha256((ROOT / rel).read_bytes()).digest():
                v0_bad.append(f"{rel}: V0와 다름")
        mismatch += v0_bad
        v0 = {"tag": V0_TAG, "commit": tag_commit.decode().strip(), "state": "일치" if not v0_bad else "불일치"}

    res = {"ok": not mismatch, "checked": len(want), "v0": v0, "mismatch": mismatch}
    if not quiet:
        print(f"목록 대조·V0 대조: {'일치' if res['ok'] else '불일치'} (V0 태그: {v0['state']}{', ' + v0['commit'] if v0['commit'] else ''})")
        for m in mismatch:
            print("  ✗", m)
    return res


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--write" in sys.argv:
        LIST.write_bytes("".join(f"{digest(r)}  {r}\n" for r in FILES).encode("utf-8"))
        print(LIST.read_text(encoding="utf-8"))
    else:
        r = verify()
        sys.exit(0 if r["ok"] and r["v0"]["state"] == "일치" else 1)
