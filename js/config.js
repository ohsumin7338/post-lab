// 앱 전체에서 쓰는 한계값과 선택지. 값을 바꾸면 README의 "허용 기준"도 함께 고친다.

export const SCHEMA_VERSION = 1;
export const JSON_FORMAT = 'post-lab/templates';

export const RATIOS = {
  '1:1': { w: 1080, h: 1080, label: '정사각 게시물' },
  '4:5': { w: 1080, h: 1350, label: '세로 게시물' },
  '9:16': { w: 1080, h: 1920, label: '스토리' },
};

export const LIMITS = {
  imageBytes: 20 * 1024 * 1024,
  imageSide: 8192,
  imagePixels: 24_000_000,
  workShortSide: 2160, // 불러온 이미지는 짧은 변을 이 크기까지만 보관한다
  jsonBytes: 60 * 1024 * 1024,
  jsonTemplates: 50,
  layers: 60,
  textLength: 2000,
  nameLength: 40,
  layerNameLength: 40,
  noteLength: 300,
  history: 50,
};

const FALLBACK = '"Apple SD Gothic Neo","Malgun Gothic","Segoe UI Emoji","Apple Color Emoji","Noto Color Emoji",sans-serif';
export const FONTS = {
  sans: { label: '고딕', stack: `"PostLab Sans",${FALLBACK}` },
  serif: { label: '명조', stack: `"PostLab Serif","PostLab Sans",${FALLBACK}` },
  display: { label: '영문 제목용 (Anton)', stack: `"PostLab Display","PostLab Sans",${FALLBACK}` },
};
export const WEIGHTS = { 300: '가늘게', 400: '보통', 500: '중간', 700: '굵게', 900: '아주 굵게' };

export const SHAPES = {
  rect: '사각형', ellipse: '원', ring: '고리', half: '반원', quarter: '사분원', triangle: '삼각형', burst: '별 모양',
};
export const PATTERNS = { none: '없음', dots: '점', grid: '격자', lines: '빗금' };

export const RIGHTS = {
  unset: '아직 기록하지 않음',
  self: '본인 제작',
  ai: 'AI로 제작',
  licensed: '타인 저작물 (허가·라이선스 있음)',
};

export const SWATCHES = [
  '#FFFFFF', '#201D32', '#7254E8', '#2444E0', '#0B6E5B', '#FF5A2B',
  '#FFC928', '#F5B8CB', '#CBE9DA', '#5C1230', '#9A9BAE', '#000000',
];

// 숫자 속성의 허용 범위. 패널 입력과 JSON 검증이 같은 표를 쓴다.
export const RANGE = {
  pos: [-2, 3],
  size: [0.005, 4],
  fontSize: [8, 600],
  lineHeight: [0.8, 3],
  letterSpacing: [-0.1, 0.5],
  opacity: [0, 1],
  zoom: [0.2, 5],
  off: [-1, 1],
  brightness: [-0.9, 0.9],
  radius: [0, 0.5],
  angle: [0, 360],
};

/** SNS 안전영역 여백 비율(과제 5). 자체 편집 기준이며 특정 SNS의 공식 규격이 아니다.
 *  좌우는 출력 너비, 상하는 출력 높이에 곱하고 각각 반올림한다. 정렬·스냅의 72px과는 별개다. */
export const SAFE_MARGIN = {
  '1:1': { x: 0.05, y: 0.05 },
  '4:5': { x: 0.05, y: 0.05 },
  '9:16': { x: 0.05, y: 0.15 },
};
/** 안전영역 이탈 판정 허용 오차(출력 px) */
export const SAFE_TOLERANCE = 0.5;
