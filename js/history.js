// 실행 취소 이력. 스냅샷(문서 + 작업 정보)을 정해진 개수만 보관한다.
import { LIMITS } from './config.js';

const undoStack = [];
const redoStack = [];

export const history = {
  push(snapshot) {
    undoStack.push(snapshot);
    if (undoStack.length > LIMITS.history) undoStack.shift();
    redoStack.length = 0;
  },
  undo(current) {
    if (!undoStack.length) return null;
    redoStack.push(current);
    return undoStack.pop();
  },
  redo(current) {
    if (!redoStack.length) return null;
    undoStack.push(current);
    return redoStack.pop();
  },
  get canUndo() { return undoStack.length > 0; },
  get canRedo() { return redoStack.length > 0; },
  get depth() { return undoStack.length; },
  all: () => [...undoStack, ...redoStack],
};
