"""고정 검사용 배경 이미지를 만든 스크립트 (기록용).

결과 파일 t05/fixtures/bg-9x16.png는 저장소에 들어 있고 해시가 고정되어 있다.
실험 중에는 다시 실행하지 않는다. 외부 사진이나 글꼴을 쓰지 않고 숫자로만 그린다.
"""
import pathlib

import numpy as np
from PIL import Image

OUT = pathlib.Path(__file__).resolve().parent.parent / "fixtures" / "bg-9x16.png"

if __name__ == "__main__":
    w, h = 1080, 1920
    y, x = np.mgrid[0:h, 0:w]
    r = (40 + 140 * x / w).astype(np.uint8)
    g = (60 + 120 * y / h).astype(np.uint8)
    b = (200 - 80 * (x + y) / (w + h)).astype(np.uint8)
    img = np.dstack([r, g, b])
    img[((x // 120 + y // 120) % 2 == 0) & (y > 1500)] //= 2  # 아래쪽 체크무늬: 이미지가 바뀌면 눈에 띈다
    Image.fromarray(img).save(OUT, optimize=False)
    print(OUT)
