"""과제 5 고정 검사 10개 실행기.

  python t05/tests/run_fixed_tests.py --label 이름              결과 → t05/results/runs/이름.json
  python t05/tests/run_fixed_tests.py --record a                 AI A 공식 회차 → runs/a-NN.json + ai-a-results.json에 추가
  python t05/tests/run_fixed_tests.py --record b                 AI B 공식 회차
  python t05/tests/run_fixed_tests.py --out t05/results/x.json  결과 파일 경로를 직접 지정
  옵션: --browser chromium (Edge가 없을 때), --only T01 T02 (확인용. 공식 회차로 기록할 수 없음)

결과 상태: PASS / FAIL / NOT_RUN(실행되지 않음). 기능 요소가 없으면 FAIL이다. 가짜 PASS를 만들지 않는다.
이 파일은 고정 검사의 일부다. 실험 중에 고치지 않는다.
"""
import argparse
import datetime
import json
import pathlib
import platform
import subprocess
import sys
import time
import traceback

import numpy as np
from PIL import Image

from fixed_harness import ROOT, T05, Editor, Missing, app
from verify_fixed import verify

SPEC = json.loads((T05 / "FIXED_TESTS.json").read_text(encoding="utf-8"))
FIX = T05 / "fixtures"
TOL = SPEC["renderedExtent"]["toleranceFloat"]
DIRS = SPEC["renderedExtent"]["directions"]
NON_POSITION_SAME = lambda a, b: {k: v for k, v in a.items() if k not in ("x", "y")} == {k: v for k, v in b.items() if k not in ("x", "y")}


class Precondition(Exception):
    """기존 기능으로 만든 준비 상태가 정의와 다름"""


class Case:
    def __init__(self, test, ev_dir):
        self.t, self.ev_dir, self.checks, self.evidence, self.phase = test, ev_dir, [], [], "준비"

    def check(self, name, ok, value=None):
        self.checks.append({"check": name, "ok": bool(ok), "value": value})
        return ok

    def pre(self, name, ok, value=None):
        if not self.check(f"[준비] {name}", ok, value):
            raise Precondition(f"{name}: {value}")

    def shot(self, ed, name):
        p = self.ev_dir / f"{self.t['id']}-{name}.png"
        ed.shot(p)
        self.evidence.append(p.relative_to(ROOT).as_posix())


def spec_layer(raw):
    return {**{k: v for k, v in SPEC["textDefaults"].items() if k != "note"}, **raw}


def turn_on(ed, c):
    c.phase = "기능"
    ed.need("#safe-zone-toggle", "안전영역 토글").click()
    ed.settle()


def build(ed, c):
    """FIXED_TESTS.json의 준비 상태를 실제 화면 조작으로 만든다. toggle 값에 따라 가이드를 켜는 시점이 다르다."""
    t = c.t
    ed.start_blank(t["ratio"])
    if t.get("fixture"):
        ed.upload(FIX / t["fixture"])
    if t["toggle"] == "before-layers":
        turn_on(ed, c)
        c.phase = "준비"
    _place(ed, c)
    if t["toggle"] == "after-layers":
        turn_on(ed, c)


def _place(ed, c):
    t = c.t
    for raw in t["layers"]:
        ed.add_text(spec_layer(raw))
    for raw in t["layers"]:
        e = ed.extent_of(raw["text"])
        for k, v in raw.get("expectExtent", {}).items():
            c.pre(f"{raw['key']} 렌더링 경계 {k} = {v}", abs(e[k] - v) <= 0.01, round(e[k], 3))
        if "expectLines" in raw:
            c.pre(f"{raw['key']} 줄 수 = {raw['expectLines']}", e["lines"] == raw["expectLines"], e["lines"])
        if "expectWidestOver" in raw:
            c.pre(f"{raw['key']} 렌더링 폭 > {raw['expectWidestOver']}", e["widest"] > raw["expectWidestOver"], round(e["widest"], 2))


def risky_count(ed):
    el = ed.need("#safe-zone-status", "안전영역 상태 표시")
    v = el.get_attribute("data-risky")
    return int(v) if v is not None and v.strip().lstrip("-").isdigit() else v


def toggle_state(ed):
    return ed.page.locator("#safe-zone-toggle").first.get_attribute("aria-pressed")


def text_key(t, key):
    return next(l["text"] for l in t["layers"] if l["key"] == key)


# ── 검사 ────────────────────────────────────────────────
def t01(ed, c):
    build(ed, c)
    c.pre("처음에는 가이드가 보이지 않음", not ed.visible("#safe-zone"))
    doc0, px0 = ed.doc(), ed.canvas_pixels()
    c.phase = "기능"
    ed.need("#safe-zone-toggle", "안전영역 토글").click()
    ed.settle()
    c.check("ON: #safe-zone 보임", ed.visible("#safe-zone"))
    c.check("ON: aria-pressed='true'", toggle_state(ed) == "true", toggle_state(ed))
    c.check("ON: 문서가 처음과 같음", ed.doc() == doc0)
    c.check("ON: 캔버스 픽셀이 처음과 같음", ed.canvas_pixels() == px0)
    c.shot(ed, "on")
    ed.page.click("#safe-zone-toggle")
    ed.settle()
    c.check("OFF: #safe-zone 보이지 않음", not ed.visible("#safe-zone"))
    c.check("OFF: aria-pressed='false'", toggle_state(ed) == "false", toggle_state(ed))
    c.check("OFF: 문서가 처음과 같음", ed.doc() == doc0)
    c.check("OFF: 캔버스 픽셀이 처음과 같음", ed.canvas_pixels() == px0)
    c.shot(ed, "off")


def zone_test(ed, c):
    build(ed, c)
    c.phase = "기능"
    z = c.t["expectedZone"]
    g = ed.need("#safe-zone", "안전영역 가이드")
    got = {k: g.get_attribute(f"data-{k}") for k in z}
    for k, v in z.items():
        c.check(f"data-{k} = {v}", got[k] is not None and got[k].strip() == str(v), got[k])
    cb = ed.page.locator("#canvas").bounding_box()
    gb = g.bounding_box()
    W, H = SPEC["safeZones"][c.t["ratio"]]["output"]
    sx, sy = cb["width"] / W, cb["height"] / H
    want = {"left": cb["x"] + z["left"] * sx, "top": cb["y"] + z["top"] * sy, "right": cb["x"] + z["right"] * sx, "bottom": cb["y"] + z["bottom"] * sy}
    have = {"left": gb["x"], "top": gb["y"], "right": gb["x"] + gb["width"], "bottom": gb["y"] + gb["height"]} if gb else None
    for k in z:
        c.check(f"화면 위치 {k} 일치(1.5 CSS px 이내)", have is not None and abs(have[k] - want[k]) <= 1.5,
                None if have is None else {"화면": round(have[k], 2), "기대": round(want[k], 2)})
    c.shot(ed, "zone")


def t05(ed, c):
    build(ed, c)
    c.phase = "기능"
    c.check("data-risky = 0", risky_count(ed) == 0, risky_count(ed))
    for raw in c.t["layers"]:
        ed.select_text(raw["text"])
        c.check(f"{raw['key']} 선택 시 경고 없음", not ed.visible("#safe-zone-warn"), ed.visible_text("#safe-zone-warn") or None)
    c.shot(ed, "boundary")


def t06(ed, c):
    build(ed, c)
    c.phase = "기능"
    w = ed.need("#safe-zone-warn", "선택 문구 안전영역 경고")
    txt = w.inner_text()
    c.check("경고에 '좌측' 포함", DIRS["left"] in txt, txt)
    c.check("경고에 '상단' 포함", DIRS["top"] in txt, txt)
    c.check("경고에 '우측'·'하단' 없음", DIRS["right"] not in txt and DIRS["bottom"] not in txt, txt)
    c.check("data-risky = 1", risky_count(ed) == 1, risky_count(ed))
    c.shot(ed, "warn")


def t07(ed, c):
    build(ed, c)
    c.phase = "기능"
    ed.need("#safe-zone-warn", "선택 문구 안전영역 경고")
    text = text_key(c.t, "R")
    before, order0 = ed.layer_of(text), [l["id"] for l in ed.doc()["layers"]]
    ed.need("#safe-fix", "선택 문구 자동 보정 버튼").click()
    ed.settle()
    e = ed.extent_of(text)
    for k, v in c.t["expectExtentAfter"]["R"].items():
        c.check(f"보정 후 {k} = {v}", abs(e[k] - v) <= TOL, round(e[k], 3))
    c.check("경고 해제", not ed.visible("#safe-zone-warn"), ed.visible_text("#safe-zone-warn") or None)
    c.check("data-risky = 0", risky_count(ed) == 0, risky_count(ed))
    after = ed.layer_of(text)
    c.check("x, y 외 속성 유지", NON_POSITION_SAME(before, after), {k: (before.get(k), after.get(k)) for k in set(before) | set(after) if k not in ("x", "y") and before.get(k) != after.get(k)} or None)
    c.check("레이어 순서 유지", [l["id"] for l in ed.doc()["layers"]] == order0)
    c.shot(ed, "fixed")


def t08(ed, c):
    build(ed, c)
    c.phase = "기능"
    c.check("보정 전 data-risky = 2", risky_count(ed) == 2, risky_count(ed))
    texts = {l["key"]: l["text"] for l in c.t["layers"]}
    before = {k: ed.layer_of(t) for k, t in texts.items()}
    order0 = [l["id"] for l in ed.doc()["layers"]]
    ed.need("#safe-fix-all", "위험 문구 일괄 보정 버튼").click()
    ed.settle()
    for key, want in c.t["expectExtentAfter"].items():
        e = ed.extent_of(texts[key])
        for k, v in want.items():
            c.check(f"{key} 보정 후 {k} = {v}", abs(e[k] - v) <= TOL, round(e[k], 3))
    after = {k: ed.layer_of(t) for k, t in texts.items()}
    c.check("N 모든 속성 유지(x, y 포함)", after["N"] == before["N"], None if after["N"] == before["N"] else {"전": before["N"], "후": after["N"]})
    for k in ("R1", "R2"):
        c.check(f"{k} x, y 외 속성 유지", NON_POSITION_SAME(before[k], after[k]))
    c.check("레이어 순서 유지", [l["id"] for l in ed.doc()["layers"]] == order0)
    c.check("보정 후 data-risky = 0", risky_count(ed) == 0, risky_count(ed))
    c.shot(ed, "fixed-all")


def t09(ed, c):
    build(ed, c)
    c.phase = "기능"
    ed.need("#safe-zone-warn", "선택 문구 안전영역 경고")
    text = text_key(c.t, "W")
    before = ed.layer_of(text)
    ed.page.locator("#toasts").evaluate("e => e.replaceChildren()")
    ed.need("#safe-fix", "선택 문구 자동 보정 버튼").click()
    ed.settle()
    ed.page.wait_for_timeout(300)
    msg = ed.visible_text("#safe-zone-warn, #toasts")
    c.check("'위치 이동만으로' 안내가 보임", "위치 이동만으로" in msg, msg or None)
    after = ed.layer_of(text)
    c.check("문구의 모든 속성 유지", after == before, None if after == before else {k: (before.get(k), after.get(k)) for k in set(before) | set(after) if before.get(k) != after.get(k)})
    c.check("data-risky = 1 (여전히 위험)", risky_count(ed) == 1, risky_count(ed))
    c.shot(ed, "too-large")


def t10(ed, c):
    build(ed, c)
    c.phase = "기능"
    ed.need("#safe-zone-toggle", "안전영역 토글").click()
    ed.settle()
    ed.select_text(text_key(c.t, "R1"))
    ed.need("#safe-zone", "안전영역 가이드")
    ed.need("#safe-zone-warn", "선택 문구 안전영역 경고")
    c.shot(ed, "on-before-download")
    doc0 = ed.doc()
    p_on = c.ev_dir / "T10-download-on.png"
    ed.download(p_on)
    ed.page.click("#safe-zone-toggle")
    ed.settle()
    c.check("OFF로 전환됨", not ed.visible("#safe-zone") and toggle_state(ed) == "false", toggle_state(ed))
    W, H = SPEC["safeZones"]["9:16"]["output"]
    px = np.frombuffer(ed.canvas_pixels(), np.uint8).reshape(H, W, 4)
    p_off = c.ev_dir / "T10-download-off.png"
    ed.download(p_off)
    c.evidence += [p.relative_to(ROOT).as_posix() for p in (p_on, p_off)]
    a, b = Image.open(p_on), Image.open(p_off)
    c.check("ON 파일 1080×1920 PNG", a.format == "PNG" and a.size == (W, H), [a.format, a.size])
    c.check("OFF 파일 1080×1920 PNG", b.format == "PNG" and b.size == (W, H), [b.format, b.size])
    ra, rb = np.asarray(a.convert("RGBA")), np.asarray(b.convert("RGBA"))
    same = ra.shape == rb.shape and np.array_equal(ra, rb)
    c.check("ON·OFF 다운로드 RGBA 픽셀 전부 같음", same, None if same else int((ra != rb).any(axis=2).sum()) if ra.shape == rb.shape else "크기 다름")
    same_px = ra.shape == px.shape and np.array_equal(ra, px)
    c.check("다운로드 = OFF 상태 캔버스 픽셀", same_px, None if same_px else int((ra != px).any(axis=2).sum()) if ra.shape == px.shape else "크기 다름")
    c.check("다운로드 전후 문서 같음", ed.doc() == doc0)
    # 가이드가 ON·OFF와 상관없이 출력에 그려지는 경우도 잡는다: 안전영역 경계선 주변 띠(±4px)에서
    # 문구가 없는 곳은 배경 fixture와 픽셀이 같아야 한다(1080×1920 이미지를 1:1로 깔았으므로).
    z = SPEC["safeZones"]["9:16"]
    band = np.zeros((H, W), bool)
    for v in (z["top"], z["bottom"]):
        band[v - 4:v + 5, :] = True
    for v in (z["left"], z["right"]):
        band[:, v - 4:v + 5] = True
    for e in ed.extents():
        band[max(0, int(e["top"]) - 6):int(e["bottom"]) + 7, max(0, int(e["left"]) - 6):int(e["right"]) + 7] = False
    bg = np.asarray(Image.open(FIX / c.t["fixture"]).convert("RGBA"))
    bad = int((ra[band] != bg[band]).any(axis=1).sum()) if ra.shape == bg.shape else -1
    c.check("안전영역 경계선 주변(문구 제외)이 배경 이미지와 같음 = 가이드가 출력에 없음", bad == 0, f"다른 픽셀 {bad} / {int(band.sum())}")


RUN = {"T01": t01, "T02": zone_test, "T03": zone_test, "T04": zone_test, "T05": t05, "T06": t06, "T07": t07, "T08": t08, "T09": t09, "T10": t10}


def git(*args):
    try:
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8").stdout.rstrip()  # 앞 공백은 status 형식의 일부
    except OSError:
        return None


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--label")
    g.add_argument("--record", choices=["a", "b"])
    g.add_argument("--out")
    ap.add_argument("--browser", default="msedge", choices=["msedge", "chromium"])
    ap.add_argument("--only", nargs="*")
    args = ap.parse_args()
    if args.record and args.only:
        sys.exit("--record 는 10개 전체를 실행해야 한다(--only 와 함께 쓸 수 없음)")

    # 실행 시작 시점의 작업 트리 상태. 이 검사가 만드는 t05/results/ 아래 파일은 제외한다.
    status = git("-c", "core.quotePath=false", "status", "--porcelain", "--untracked-files=all")
    dirty_files = None if status is None else [ln[3:] for ln in status.splitlines() if not ln[3:].strip('"').startswith("t05/results/")]
    results_dir = T05 / "results"
    log = results_dir / f"ai-{args.record}-results.json" if args.record else None
    if args.record:
        book = json.loads(log.read_text(encoding="utf-8"))
        n = len(book["rounds"]) + 1
        label = f"{args.record}-{n:02d}"
        out = results_dir / "runs" / f"{label}.json"
    elif args.out:
        out = pathlib.Path(args.out)
        out = out if out.is_absolute() else ROOT / out
        label = out.stem
    else:
        label = args.label
        out = results_dir / "runs" / f"{label}.json"
    ev_dir = results_dir / "evidence" / label
    ev_dir.mkdir(parents=True, exist_ok=True)
    out.parent.mkdir(parents=True, exist_ok=True)

    integrity = verify(quiet=True)
    integrity_ok = integrity["ok"] and integrity["v0"]["state"] == "일치"
    print(f"고정 검사 무결성: {'일치' if integrity_ok else '불일치 → 이 실행은 공식 회차로 인정되지 않음'}"
          f" (V0 태그 {integrity['v0']['tag']}: {integrity['v0']['state']}{', ' + integrity['v0']['commit'] if integrity['v0']['commit'] else ''})")
    for bad in integrity["mismatch"]:
        print(f"  ✗ {bad}")

    started = datetime.datetime.now().astimezone()
    rows = []
    wanted = set(args.only or RUN)
    with app(args.browser) as (browser, url):
        name = "Microsoft Edge" if args.browser == "msedge" else "Playwright Chromium"
        env = f"{name} {browser.version} (headless), {platform.system()} {platform.release()}, Python {platform.python_version()}"
        for t in SPEC["tests"]:
            if t["id"] not in wanted:
                rows.append({"id": t["id"], "title": t["title"], "status": "NOT_RUN", "reason": "--only로 제외", "checks": [], "evidence": []})
                continue
            c = Case(t, ev_dir)
            t0 = time.time()
            status, reason = "PASS", None
            ed = None
            try:
                ed = Editor(browser, url)
                RUN[t["id"]](ed, c)
                if not all(x["ok"] for x in c.checks):
                    status, reason = "FAIL", "기대 결과와 다른 항목이 있음"
            except Missing as e:
                status, reason = "FAIL", f"[{c.phase}] {e}"
            except Precondition as e:
                status, reason = "FAIL", f"[준비] 기존 기능으로 만든 준비 상태가 정의와 다름: {e}"
            except Exception as e:  # noqa: BLE001  예외는 그 검사만 FAIL로 만들고 다음 검사로 넘어간다
                first = (str(e).splitlines() or [""])[0][:300]
                status, reason = "FAIL", f"[{c.phase}] 검사 중 오류: {type(e).__name__}: {first}"
                c.check("검사 중 예외 없음", False, traceback.format_exc(limit=3)[-1500:])
            if ed is not None:
                if status == "FAIL":
                    try:
                        c.shot(ed, "fail")
                    except Exception:  # noqa: BLE001
                        pass
                if ed.console:
                    c.checks.append({"check": "(참고) 콘솔 오류", "ok": True, "value": ed.console[:5]})
                try:
                    ed.close()
                except Exception:  # noqa: BLE001
                    pass
            if not c.checks and status == "PASS":  # 아무것도 확인하지 않은 PASS는 없다
                status, reason = "FAIL", "확인한 항목이 없음"
            rows.append({"id": t["id"], "title": t["title"], "status": status, "reason": reason, "phase": c.phase,
                         "seconds": round(time.time() - t0, 1), "checks": c.checks, "evidence": c.evidence})
            print(f"  [{status}] {t['id']} {t['title']}" + (f" — {reason}" if reason else ""))

    counts = {s: sum(r["status"] == s for r in rows) for s in ("PASS", "FAIL", "NOT_RUN")}
    complete = counts["NOT_RUN"] == 0 and len(rows) == 10
    result = {
        "format": "post-lab-t05/fixed-test-run",
        "label": label,
        "startedAt": started.isoformat(timespec="seconds"),
        "finishedAt": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "git": {"commit": git("rev-parse", "HEAD"), "branch": git("rev-parse", "--abbrev-ref", "HEAD"), "dirty": None if dirty_files is None else bool(dirty_files), "dirtyFiles": dirty_files},
        "environment": env,
        "integrity": integrity,
        "complete": complete,
        "officialRound": bool(args.record) and complete and integrity_ok,
        "counts": counts,
        "hasFail": counts["FAIL"] > 0,
        "results": rows,
    }
    out.write_bytes((json.dumps(result, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
    print(f"\nPASS {counts['PASS']} / FAIL {counts['FAIL']} / NOT_RUN {counts['NOT_RUN']}  → {out.relative_to(ROOT).as_posix() if out.is_relative_to(ROOT) else out}")

    if args.record:
        book["rounds"].append({
            "round": n, "file": out.relative_to(ROOT).as_posix(), "startedAt": result["startedAt"], "commit": result["git"]["commit"],
            "dirty": result["git"]["dirty"], "integrityOk": integrity_ok, "v0Commit": integrity["v0"]["commit"], "official": result["officialRound"],
            "pass": counts["PASS"], "fail": counts["FAIL"], "notRun": counts["NOT_RUN"],
            "failedIds": [r["id"] for r in rows if r["status"] == "FAIL"], "hasFail": result["hasFail"],
        })
        official = [r for r in book["rounds"] if r["official"]]
        book["summary"] = {
            "officialRounds": len(official),
            "errorRounds": sum(r["hasFail"] for r in official),
            "lastOfficial": official[-1]["round"] if official else None,
            "allPassInLastOfficial": (official[-1]["pass"] == 10) if official else None,
        }
        log.write_bytes((json.dumps(book, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
        print(f"{log.relative_to(ROOT).as_posix()}: 공식 회차 {book['summary']['officialRounds']}, 오류 회차 {book['summary']['errorRounds']}")
    sys.exit(1 if counts["FAIL"] else 0)


if __name__ == "__main__":
    main()
