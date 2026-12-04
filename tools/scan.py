"""공개 안전성 검사: 이미지 메타데이터, 개인정보, 비밀값.

  python tools/scan.py            저장소 전체를 검사하고 tests/evidence/scan/result.json에 기록
검사 전에 일부러 GPS를 넣은 이미지와 가짜 값을 메모리에서 만들어, 검사기가 정말 찾아내는지 먼저 확인한다.
"""
import base64
import datetime
import io
import json
import os
import pathlib
import re
import struct
import sys

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "tests" / "evidence" / "scan" / "result.json"
SKIP_DIRS = {".git", "__pycache__", ".claude", "venv", ".vercel"}

# 공개 파일에 있으면 안 되는 값. 정규식 자체가 걸리지 않게 조각으로 적는다.
RULES = {
    "전화번호": r"(?<!\d)01[016789][-. ]?\d{3,4}[-. ]?\d{4}(?!\d)",
    "이메일": r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.(?:com|net|org|kr|io|edu|dev)\b",
    "주민등록번호 형태": r"(?<!\d)\d{6}-[1-4]\d{6}(?!\d)",
    "로컬 계정 경로": r"(?i)[a-z]:[\\/]+users[\\/]+\w+|/(?:home|Users)/\w+|/c/Users/\w+",
    "API 키·토큰": r"\b(?:sk-[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_\w{30,}|AIza[\w-]{35}|xox[abprs]-[\w-]{10,}|eyJ[\w-]{10,}\.eyJ[\w-]{10,})",
    "비밀키 블록": r"-----BEGIN [A-Z ]*PRIVATE " + "KEY-----",
    "비밀값 대입": r"(?i)\b(?:api[_-]?key|secret|passwd|password|access[_-]?token)\b\s*[:=]\s*[\"'][^\"'\s]{6,}[\"']",
}


def metadata_of(b):
    """이미지 바이트에서 메타데이터 조각을 직접 찾는다(라이브러리 결과에만 기대지 않는다)."""
    found = []
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        at = 8
        while at + 12 <= len(b):
            n, kind = struct.unpack(">I4s", b[at:at + 8])
            if kind in (b"eXIf", b"tEXt", b"iTXt", b"zTXt", b"tIME"):
                found.append(kind.decode())
            at += 12 + n
            if kind == b"IEND":
                break
    elif b[:2] == b"\xff\xd8":
        at = 2
        while at + 4 <= len(b) and b[at] == 0xFF and b[at + 1] != 0xDA:
            m, n = b[at + 1], struct.unpack(">H", b[at + 2:at + 4])[0]
            body = b[at + 4:at + 2 + n]
            if m in (0xE1, 0xED, 0xFE):
                found.append(f"APP{m - 0xE0}" if m != 0xFE else "COM")
            if m == 0xE1 and body[:4] == b"Exif":
                found.append("EXIF")
            at += 2 + n
    for tag in (b"GPSLatitude", b"http://ns.adobe.com/xap", b"GPSInfo"):
        if tag in b:
            found.append(tag.decode())
    try:
        ex = Image.open(io.BytesIO(b)).getexif()
        if len(ex):
            found.append(f"EXIF 태그 {len(ex)}개")
        if len(ex.get_ifd(0x8825)):
            found.append("GPS")
    except Exception:  # 손상 검사용 파일은 열리지 않는 것이 정상이다
        pass
    return found


def secrets_in(text):
    return [(name, m.group(0)[:6] + "…") for name, rx in RULES.items() for m in re.finditer(rx, text)]


def self_test():
    ex = Image.Exif()
    ex[0x8825] = {1: "N", 2: (1.0, 2.0, 3.0)}
    buf = io.BytesIO()
    Image.new("RGB", (8, 8)).save(buf, "JPEG", exif=ex)
    assert "GPS" in metadata_of(buf.getvalue()), "GPS를 찾지 못함"
    fake = ["010-" + "1234-5678", "someone@" + "example.com", "sk-" + "a" * 24, "C:\\Us" + "ers\\someone", "pass" + 'word = "abcdef1"']
    for f in fake:
        assert secrets_in(f), f"가짜 값을 찾지 못함: {f[:4]}"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    self_test()
    images, meta, hits, texts = [], [], [], 0
    personal = [w for w in (os.environ.get("USERNAME", ""),) if len(w) > 3]
    for p in sorted(ROOT.rglob("*")):
        if not p.is_file() or SKIP_DIRS & set(p.relative_to(ROOT).parts) or p == OUT:
            continue
        rel, b = p.relative_to(ROOT).as_posix(), p.read_bytes()
        if b[:8] == b"\x89PNG\r\n\x1a\n" or b[:2] == b"\xff\xd8" or p.suffix.lower() in (".gif", ".webp"):
            images.append(rel)
            if found := metadata_of(b):
                meta.append([rel, found])
            continue
        if p.suffix == ".woff2":
            continue
        text = b.decode("utf-8", "replace")
        texts += 1
        for i, m in enumerate(re.finditer(r"data:image/(?:png|jpeg);base64,([A-Za-z0-9+/=]+)", text)):
            images.append(f"{rel}#image{i + 1}")
            if found := metadata_of(base64.b64decode(m.group(1))):
                meta.append([f"{rel}#image{i + 1}", found])
        text = re.sub(r"base64,[A-Za-z0-9+/=]+", "base64,", text)
        hits += [[rel, *h] for h in secrets_in(text)]
        hits += [[rel, "이 컴퓨터의 계정 이름", "…"] for w in personal if w.lower() in text.lower()]
    res = {"ranAt": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), "selfTest": "통과(가짜 GPS·전화번호·이메일·키·경로·비밀번호를 찾아냄)",
           "imagesChecked": len(images), "imageMetadataFound": meta, "textFilesChecked": texts, "personalOrSecretFound": hits, "images": images}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"이미지 {len(images)}개: 메타데이터 {len(meta)}건\n텍스트 파일 {texts}개: 개인정보·비밀값 {len(hits)}건")
    for x in meta + hits:
        print("  ✗", x)
    return bool(meta or hits)


if __name__ == "__main__":
    sys.exit(main())
