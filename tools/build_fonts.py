"""assets/fonts 의 한글 글꼴을 만드는 스크립트 (다시 만들 때만 필요).

Noto Sans KR / Noto Serif KR 가변 글꼴(SIL OFL 1.1)을 두 조각으로 나눈다.
  core : 라틴·문장부호·자모 + 자주 쓰는 한글 2,350자 (KS X 1001)
  ext  : 나머지 한글 8,822자 (그 글자를 쓸 때만 브라우저가 내려받음)

사용: python tools/build_fonts.py <NotoSansKR-VF.ttf> <NotoSerifKR-VF.ttf> <출력 폴더>
필요: pip install fonttools brotli
"""
import sys
from fontTools import subset
from fontTools.ttLib import TTFont

HANGUL = range(0xAC00, 0xD7A4)


def is_ks(cp):
    # euc_kr 코덱은 KS X 1001 완성형 2,350자만 2바이트로 인코딩한다.
    try:
        return len(chr(cp).encode("euc_kr")) == 2
    except UnicodeEncodeError:
        return False


CORE = set(range(0x20, 0x7F)) | set(range(0xA0, 0x180)) | set(range(0x2000, 0x2070))
CORE |= set(range(0x20A0, 0x20C0)) | set(range(0x2100, 0x2150)) | set(range(0x2190, 0x2200))
CORE |= set(range(0x2200, 0x2270)) | set(range(0x2460, 0x2500)) | set(range(0x25A0, 0x2610))
CORE |= set(range(0x3000, 0x3040)) | set(range(0x3130, 0x3190)) | set(range(0xFF00, 0xFFEF))
CORE |= {cp for cp in HANGUL if is_ks(cp)}
EXT = {cp for cp in HANGUL if not is_ks(cp)}


def build(src, dst, cps):
    opt = subset.Options()
    opt.flavor = "woff2"
    opt.layout_features = ["kern", "mark", "mkmk", "ccmp", "locl"]
    opt.name_IDs = ["*"]
    opt.hinting = False
    font = TTFont(src)
    s = subset.Subsetter(opt)
    s.populate(unicodes=cps & set(font.getBestCmap()))
    s.subset(font)
    subset.save_font(font, dst, opt)
    print(dst.rsplit("/", 1)[-1], len(font.getBestCmap()), "chars")


if __name__ == "__main__":
    sans, serif, out = sys.argv[1:4]
    for name, src in (("noto-sans-kr", sans), ("noto-serif-kr", serif)):
        build(src, f"{out}/{name}-core.woff2", CORE)
        build(src, f"{out}/{name}-ext.woff2", EXT)

    # css/fonts.css: 조각별 unicode-range를 정확히 적어 필요한 조각만 내려받게 한다.
    def ranges(cps):
        cps, res = sorted(cps), []
        for cp in cps:
            if res and cp == res[-1][1] + 1:
                res[-1][1] = cp
            else:
                res.append([cp, cp])
        return ",".join(f"U+{a:X}" if a == b else f"U+{a:X}-{b:X}" for a, b in res)

    css = ["/* tools/build_fonts.py 가 만든 파일입니다. 직접 고치지 마세요. */"]
    for fam, name in (("PostLab Sans", "noto-sans-kr"), ("PostLab Serif", "noto-serif-kr")):
        low = 100 if "sans" in name else 200
        for part, cps in (("ext", EXT), ("core", CORE)):
            css.append(
                f'@font-face{{font-family:"{fam}";src:url("../assets/fonts/{name}-{part}.woff2") format("woff2");'
                f"font-weight:{low} 900;font-display:swap;unicode-range:{ranges(cps)}}}"
            )
    # Anton은 굵기가 하나뿐이다. 범위로 선언해 브라우저가 가짜 굵기를 만들지 않게 한다.
    css.append(
        '@font-face{font-family:"PostLab Display";src:url("../assets/fonts/anton-latin.woff2") format("woff2");'
        "font-weight:100 900;font-display:swap;unicode-range:U+20-7E,U+A0-FF,U+2013-2014,U+2018-201D,U+2022,U+2026}"
    )
    with open(f"{out}/../../css/fonts.css", "w", encoding="utf-8", newline="\n") as fp:
        fp.write("\n".join(css) + "\n")
