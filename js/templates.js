// 기본 제공 디자인 6종. 전부 도형과 글자만으로 직접 구성했다(외부 이미지·로고 없음).
// 좌표는 각 디자인의 기본 화면비에서 왼쪽 위 px로 적고, 여기서 정규화한다.
import { RATIOS } from './config.js';
import { makeShape, makeText } from './layers.js';

const W = 1080;

function kit(ratio) {
  const H = RATIOS[ratio].h;
  return {
    text: (text, left, top, width, fontSize, o = {}) => {
      const lineHeight = o.lineHeight ?? 1.25;
      const h = text.split('\n').length * fontSize * lineHeight;
      return makeText({ text, x: (left + width / 2) / W, y: (top + h / 2) / H, w: width / W, fontSize, align: 'left', ...o, lineHeight });
    },
    shape: (kind, left, top, w, h, fill, o = {}) =>
      makeShape({ kind, x: (left + w / 2) / W, y: (top + h / 2) / H, w: w / W, h: h / W, fill, ...o }),
  };
}
const solid = (color, o = {}) => ({ type: 'solid', color, color2: '#FFFFFF', angle: 180, pattern: 'none', patternColor: '#FFFFFF', patternOpacity: 0.2, ...o });

export const DESIGNS = [
  {
    key: 'recruit', name: '동아리 모집 카드', ratio: '1:1', focus: '제목',
    build({ text, shape }) {
      return {
        background: solid('#2444E0'),
        layers: [
          shape('quarter', 540, 0, 270, 270, '#FFC928', { name: '노란 사분원' }),
          shape('ellipse', 810, 0, 270, 270, '#FF5A2B', { name: '주황 원' }),
          shape('rect', 540, 270, 270, 270, '#F5B8CB', { name: '분홍 사각형' }),
          shape('ring', 560, 290, 230, 230, '#2444E0', { name: '파란 고리' }),
          shape('triangle', 810, 270, 270, 270, '#CBE9DA', { name: '민트 삼각형' }),
          text('NEW\nMEMBERS', 72, 70, 440, 104, { name: '영문 제목', font: 'display', weight: 400, color: '#FFFFFF', lineHeight: 1.12, letterSpacing: 0 }),
          text('새로운 도전,\n함께 시작해요.', 72, 606, 940, 136, { name: '제목', weight: 900, color: '#FFFFFF', lineHeight: 1.18, letterSpacing: -0.04 }),
          text('신입 부원 모집  3월 2일 – 3월 15일', 72, 962, 640, 36, { name: '모집 기간', weight: 500, color: '#FFFFFF' }),
          text('누구나 환영해요', 728, 962, 280, 36, { name: '대상', weight: 500, color: '#FFC928', align: 'right' }),
        ],
      };
    },
  },
  {
    key: 'event', name: '행사 홍보 카드', ratio: '4:5', focus: '제목',
    build({ text, shape }) {
      return {
        background: solid('#CBE9DA'),
        layers: [
          shape('ellipse', 72, 716, 24, 24, '#FF5A2B', { name: '원 1' }),
          shape('ellipse', 138, 670, 70, 70, '#FF5A2B', { name: '원 2' }),
          shape('ellipse', 250, 550, 190, 190, '#FF5A2B', { name: '원 3' }),
          shape('ellipse', 482, 90, 650, 650, '#FF5A2B', { name: '원 4' }),
          shape('rect', 0, 740, 1080, 8, '#0B3D33', { name: '기준선' }),
          text('IDEA DAY', 72, 80, 420, 84, { name: '행사 이름', font: 'display', weight: 400, color: '#0B3D33', lineHeight: 1.1, letterSpacing: 0 }),
          text('작은 아이디어가\n만드는 큰 변화.', 72, 806, 940, 132, { name: '제목', weight: 900, color: '#0B3D33', lineHeight: 1.18, letterSpacing: -0.04 }),
          text('5월 20일\n오후 2시', 72, 1186, 420, 38, { name: '일시', weight: 700, color: '#0B3D33', lineHeight: 1.4 }),
          text('학생회관 1층 대강당\n사전 신청 없이 입장', 540, 1186, 468, 38, { name: '장소', weight: 500, color: '#0B3D33', lineHeight: 1.4 }),
        ],
      };
    },
  },
  {
    key: 'quote', name: '명언 카드', ratio: '1:1', focus: '문장',
    build({ text, shape }) {
      return {
        background: solid('#F5B8CB'),
        layers: [
          shape('half', 690, 885, 390, 195, '#E88BA8', { name: '반원' }),
          text('“', 62, 60, 400, 520, { name: '따옴표', font: 'display', weight: 400, color: '#5C1230', lineHeight: 1, letterSpacing: 0 }),
          text('완벽한 시작보다\n꾸준한 하루가\n멀리 간다.', 80, 400, 920, 118, { name: '문장', font: 'serif', weight: 700, color: '#5C1230', lineHeight: 1.36, letterSpacing: -0.04 }),
          text('오늘의 문장', 80, 946, 500, 36, { name: '서명', weight: 500, color: '#5C1230' }),
        ],
      };
    },
  },
  {
    key: 'insight', name: '데이터 인사이트 카드', ratio: '4:5', focus: '제목',
    build({ text, shape }) {
      const data = [['3월', 31], ['4월', 22], ['5월', 35], ['6월', 12], ['9월', 42], ['10월', 27], ['11월', 18]];
      const bars = data.flatMap(([m, v], i) => {
        const left = 72 + i * 136;
        const h = v * 11.5;
        const hot = v === 42;
        return [
          shape('rect', left, 1130 - h, 120, h, hot ? '#FFC928' : '#3C9280', { name: `${m} 막대` }),
          text(String(v), left, 1130 - h - 60, 120, 40, { name: `${m} 값`, weight: hot ? 900 : 500, color: hot ? '#FFC928' : '#FFFFFF', align: 'center' }),
          text(m, left, 1146, 120, 34, { name: `${m} 이름`, weight: 500, color: '#FFFFFF', align: 'center' }),
        ];
      });
      return {
        background: solid('#0B6E5B'),
        layers: [
          text('한 달 활동 건수', 72, 80, 936, 40, { name: '주제', weight: 500, color: '#FFFFFF' }),
          text('우리 동아리가\n가장 바쁜 달은 9월', 72, 146, 940, 108, { name: '제목', weight: 900, color: '#FFFFFF', lineHeight: 1.2, letterSpacing: -0.04 }),
          ...bars,
          text('예시 수치입니다. 실제 데이터로 바꿔 쓰세요.', 72, 1250, 936, 30, { name: '출처', weight: 500, color: '#CBE9DA' }),
        ],
      };
    },
  },
  {
    key: 'schedule', name: '일정 공지 카드', ratio: '1:1', focus: '제목',
    build({ text, shape }) {
      const rows = [['03.05', '신입 부원 오리엔테이션', '18:00'], ['03.12', '첫 정기 모임', '18:30'], ['03.19', '봄 프로젝트 팀 정하기', '18:30'], ['03.28', '봄맞이 나들이', '10:00']];
      return {
        background: solid('#FFC928'),
        layers: [
          shape('burst', 760, 66, 260, 260, '#FF5A2B', { name: '별 모양' }),
          text('꼭 확인!', 760, 168, 260, 46, { name: '강조', weight: 900, color: '#FFFFFF', align: 'center' }),
          text('3월 일정', 72, 110, 660, 160, { name: '제목', weight: 900, color: '#201D32', lineHeight: 1.1, letterSpacing: -0.05 }),
          ...rows.flatMap(([d, t, time], i) => {
            const top = 400 + i * 150;
            return [
              shape('rect', 72, top, 936, 5, '#201D32', { name: `${d} 선` }),
              text(d, 72, top + 36, 220, 68, { name: `${d} 날짜`, font: 'display', weight: 400, color: '#201D32', letterSpacing: 0 }),
              text(t, 290, top + 48, 560, 44, { name: `${d} 내용`, weight: 700, color: '#201D32' }),
              text(time, 850, top + 48, 158, 44, { name: `${d} 시간`, weight: 500, color: '#201D32', align: 'right' }),
            ];
          }),
        ],
      };
    },
  },
  {
    key: 'story', name: 'SNS 스토리', ratio: '9:16', focus: '문장',
    build({ text, shape }) {
      return {
        background: { ...solid('#23215C'), type: 'gradient', color2: '#FF8A5C' },
        layers: [
          shape('half', 220, 1060, 640, 320, '#FFD79A', { name: '해' }),
          shape('rect', 0, 1380, 1080, 540, '#171540', { name: '바다' }),
          ...[[520, 1420], [400, 1466], [270, 1512], [150, 1558], [70, 1604]].map(([w, t], i) =>
            shape('rect', (W - w) / 2, t, w, 14, '#FFD79A', { name: `윤슬 ${i + 1}`, radius: 0.5 })),
          text('DAILY NOTE', 90, 250, 900, 62, { name: '영문 제목', font: 'display', weight: 400, color: '#FFD79A', letterSpacing: 0.02 }),
          text('오늘의 기록이\n내일의 성장을\n만든다.', 90, 380, 900, 138, { name: '문장', font: 'serif', weight: 700, color: '#FFFFFF', lineHeight: 1.36, letterSpacing: -0.04 }),
          text('오늘도 한 줄 남겨 보세요', 90, 1700, 900, 42, { name: '안내', weight: 500, color: '#FFFFFF', align: 'center' }),
        ],
      };
    },
  },
];

export function buildDesign(key) {
  const d = DESIGNS.find((x) => x.key === key);
  const doc = { ratio: d.ratio, ...d.build(kit(d.ratio)) };
  return { doc, name: d.name, selectedId: doc.layers.find((l) => l.name === d.focus).id };
}

export const blankDoc = (ratio = '1:1') => ({ ratio, background: solid('#FFFFFF', { patternColor: '#201D32' }), layers: [] });
