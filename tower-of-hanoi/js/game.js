/* =============================================
   TOWER OF HANOI - Stack ADT Implementation
   Data Structures & Algorithms
============================================= */

// ============================================
// STACK CLASS - LIFO Data Structure
// ============================================
class Stack {
  constructor(name) {
    this._items = [];
    this.name = name;
  }

  push(item) {
    this._items.push(item);
  }

  pop() {
    if (this.isEmpty()) throw new Error(`Stack ${this.name} is empty`);
    return this._items.pop();
  }

  peek() {
    if (this.isEmpty()) return null;
    return this._items[this._items.length - 1];
  }

  isEmpty() {
    return this._items.length === 0;
  }

  size() {
    return this._items.length;
  }

  toArray() {
    return [...this._items];
  }

  clear() {
    this._items = [];
  }
}

// ============================================
// RECURSIVE SOLVER - Generates optimal moves
// ============================================
function solveHanoi(n, from, to, via, moves = []) {
  if (n === 1) {
    moves.push({ disk: 1, from, to });
    return moves;
  }
  solveHanoi(n - 1, from, via, to, moves);
  moves.push({ disk: n, from, to });
  solveHanoi(n - 1, via, to, from, moves);
  return moves;
}

// ============================================
// GAME STATE
// ============================================
const GameState = {
  pegs: { A: new Stack('A'), B: new Stack('B'), C: new Stack('C') },
  numDisks: 3,
  moves: 0,
  hints: 0,
  puzzlesCompleted: 0,
  totalMoves: 0,
  selectedPeg: null,
  gameStarted: false,
  gameOver: false,
  moveHistory: [],
  undoHistory: [],
  optimalMoves: [],
  optimalIndex: 0,

  // 20-min global timer
  globalSeconds: 1200,
  globalTimerInterval: null,
  globalTimerStarted: false,
  warn5Triggered: false,
  warn1Triggered: false,
  difficultiesCleared: [],

  // Learning mode
  learnMode: false,
  learnStep: 0,
  learnInterval: null,
  learnMoves: [],

  reset(numDisks) {
    this.numDisks = numDisks;
    this.pegs.A.clear();
    this.pegs.B.clear();
    this.pegs.C.clear();
    for (let i = numDisks; i >= 1; i--) {
      this.pegs.A.push(i);
    }
    this.moves = 0;
    this.selectedPeg = null;
    this.moveHistory = [];
    this.undoHistory = [];
    this.optimalMoves = solveHanoi(numDisks, 'A', 'C', 'B');
    this.optimalIndex = 0;
    this.learnMoves = solveHanoi(numDisks, 'A', 'C', 'B');
    this.learnStep = 0;
    if (this.learnInterval) { clearInterval(this.learnInterval); this.learnInterval = null; }
  }
};

// ============================================
// LEARNING MODE ANNOTATIONS
// ============================================
const ANNOTATIONS = {
  3: [
    { move: 'Move Disk 1 from Peg A → Peg C', annotation: 'Base case: Move the smallest disk. Stack A: pop(1), Stack C: push(1). This is the recursive base case T(1)=1.' },
    { move: 'Move Disk 2 from Peg A → Peg B', annotation: 'Move the middle disk to spare peg. Stack A: pop(2), Stack B: push(2). LIFO ensures only top disk moves.' },
    { move: 'Move Disk 1 from Peg C → Peg B', annotation: 'Stack C: pop(1), Stack B: push(1). Disk 1 stacks on Disk 2 — valid since 1 < 2.' },
    { move: 'Move Disk 3 from Peg A → Peg C', annotation: 'Move the largest disk to target. Stack A: pop(3), Stack C: push(3). Sub-problem: move n-1 disks out of the way first.' },
    { move: 'Move Disk 1 from Peg B → Peg A', annotation: 'Stack B: pop(1), Stack A: push(1). Clearing Disk 2 to move it to target.' },
    { move: 'Move Disk 2 from Peg B → Peg C', annotation: 'Stack B: pop(2), Stack C: push(2). Disk 2 on Disk 3 — valid since 2 < 3. Second sub-problem begins.' },
    { move: 'Move Disk 1 from Peg A → Peg C', annotation: 'Final move! Stack A: pop(1), Stack C: push(1). All disks on Peg C. Total: 2³-1 = 7 moves. T(n) = 2T(n-1)+1.' }
  ]
};

// ============================================
// TIMER FUNCTIONS
// ============================================
function startGlobalTimer() {
  if (GameState.globalTimerStarted) return;
  GameState.globalTimerStarted = true;
  GameState.globalTimerInterval = setInterval(() => {
    GameState.globalSeconds--;
    updateTimerDisplay();

    if (GameState.globalSeconds === 300 && !GameState.warn5Triggered) {
      GameState.warn5Triggered = true;
      showAlert('⚠ 5 MINUTES REMAINING!', 'warn');
      document.getElementById('global-timer').classList.add('warn');
    }

    if (GameState.globalSeconds === 60 && !GameState.warn1Triggered) {
      GameState.warn1Triggered = true;
      showAlert('🚨 1 MINUTE REMAINING!', 'danger');
      document.getElementById('global-timer').classList.remove('warn');
      document.getElementById('global-timer').classList.add('danger');
    }

    if (GameState.globalSeconds <= 0) {
      clearInterval(GameState.globalTimerInterval);
      triggerTimeout();
    }
  }, 1000);
}

function updateTimerDisplay() {
  const m = Math.floor(GameState.globalSeconds / 60).toString().padStart(2, '0');
  const s = (GameState.globalSeconds % 60).toString().padStart(2, '0');
  document.getElementById('global-timer').textContent = `${m}:${s}`;
}

function showAlert(msg, type) {
  const banner = document.getElementById('alert-banner');
  banner.textContent = msg;
  banner.className = `alert-banner ${type}`;
  setTimeout(() => { banner.className = 'alert-banner'; }, 4000);
}

function triggerTimeout() {
  GameState.gameOver = true;
  GameState.gameStarted = false;
  if (GameState.learnInterval) clearInterval(GameState.learnInterval);

  document.getElementById('timesup-overlay').classList.add('active');
  setTimeout(() => {
    document.getElementById('timesup-overlay').classList.remove('active');
    showSummaryModal();
  }, 2000);
}

// ============================================
// RENDER FUNCTIONS
// ============================================
function renderGame() {
  ['A', 'B', 'C'].forEach(pegId => {
    const stack = GameState.pegs[pegId];
    const container = document.getElementById(`disks-${pegId}`);
    const pegWrapper = document.getElementById(`peg-${pegId}`);
    container.innerHTML = '';

    // Highlight selected peg
    if (GameState.selectedPeg === pegId) {
      pegWrapper.classList.add('selected');
    } else {
      pegWrapper.classList.remove('selected');
    }

    stack.toArray().forEach((diskSize, idx) => {
      const disk = document.createElement('div');
      disk.className = 'disk';
      disk.dataset.size = diskSize;
      disk.textContent = `D${diskSize}`;

      if (GameState.selectedPeg === pegId && idx === stack.size() - 1) {
        disk.classList.add('selected');
      }
      container.appendChild(disk);
    });
  });

  updateStackViz();
  updateStats();
}

function updateStackViz() {
  ['A', 'B', 'C'].forEach(pegId => {
    const container = document.getElementById(`stack-viz-${pegId}`);
    container.innerHTML = '';
    const arr = GameState.pegs[pegId].toArray();
    // Show top of stack at top of viz
    [...arr].reverse().forEach(size => {
      const item = document.createElement('div');
      item.className = 'stack-item';
      item.dataset.size = size;
      item.textContent = size;
      container.appendChild(item);
    });
  });
}

function updateStats() {
  document.getElementById('move-count').textContent = GameState.moves;
  document.getElementById('min-moves').textContent = Math.pow(2, GameState.numDisks) - 1;
  document.getElementById('hints-used').textContent = GameState.hints;
  document.getElementById('puzzles-done').textContent = GameState.puzzlesCompleted;
}

function addMoveLog(text) {
  const log = document.getElementById('move-log');
  const entry = document.createElement('div');
  entry.className = 'move-entry';
  entry.innerHTML = `<span class="move-num">#${GameState.moves}</span><span>${text}</span>`;
  log.appendChild(entry);
  log.scrollTop = log.scrollHeight;
}

// ============================================
// GAME LOGIC
// ============================================
function handlePegClick(pegId) {
  if (!GameState.gameStarted || GameState.gameOver) return;
  if (GameState.learnMode) return;

  hideError();

  if (!GameState.selectedPeg) {
    // Select source peg
    if (GameState.pegs[pegId].isEmpty()) {
      showError('Source peg contains no disks.');
      return;
    }
    GameState.selectedPeg = pegId;
    renderGame();
  } else {
    const fromPeg = GameState.selectedPeg;

    if (fromPeg === pegId) {
      // Deselect same peg
      GameState.selectedPeg = null;
      renderGame();
      return;
    }

    // Attempt move to different peg
    const movingDisk = GameState.pegs[fromPeg].peek();
    const targetTop = GameState.pegs[pegId].peek();

    GameState.selectedPeg = null;

    if (targetTop !== null && movingDisk > targetTop) {
      showError(`Cannot place Disk ${movingDisk} on Disk ${targetTop}. Larger disk cannot go on smaller disk!`);
      renderGame();
      return;
    }

    executeMove(fromPeg, pegId);
  }
}

function executeMove(from, to, silent = false) {
  const disk = GameState.pegs[from].pop();
  GameState.pegs[to].push(disk);
  GameState.moves++;
  GameState.totalMoves++;

  // Save for undo
  GameState.undoHistory.push({ from, to, disk });
  GameState.moveHistory.push({ from, to, disk });

  if (!silent) {
    addMoveLog(`Disk ${disk}: Peg ${from} → Peg ${to}`);
  }

  renderGame();
  checkWin();
}

function checkWin() {
  const target = GameState.pegs.C;
  if (target.size() === GameState.numDisks) {
    GameState.puzzlesCompleted++;
    if (!GameState.difficultiesCleared.includes(GameState.numDisks)) {
      GameState.difficultiesCleared.push(GameState.numDisks);
    }
    GameState.gameStarted = false;
    setTimeout(() => showVictoryModal(), 300);
  }
}

function showError(msg) {
  const el = document.getElementById('error-msg');
  el.textContent = msg;
  el.style.display = 'block';
  setTimeout(() => { el.style.display = 'none'; }, 3000);
}

function hideError() {
  document.getElementById('error-msg').style.display = 'none';
}

// ============================================
// HINT
// ============================================
function getHint() {
  if (!GameState.gameStarted || GameState.gameOver) return;

  // Find next optimal move from current state
  const optimal = solveHanoi(GameState.numDisks, 'A', 'C', 'B');
  // Replay from current move history to find next
  const nextMove = findNextOptimalMove();

  if (nextMove) {
    GameState.hints++;
    const hintEl = document.getElementById('hint-msg');
    hintEl.textContent = `💡 Hint: Move Disk ${nextMove.disk} from Peg ${nextMove.from} to Peg ${nextMove.to}`;
    hintEl.style.display = 'block';
    setTimeout(() => { hintEl.style.display = 'none'; }, 4000);
    updateStats();
  }
}

function findNextOptimalMove() {
  const allMoves = solveHanoi(GameState.numDisks, 'A', 'C', 'B');
  return allMoves[GameState.moveHistory.length] || null;
}

// ============================================
// UNDO
// ============================================
function undoMove() {
  if (!GameState.gameStarted || GameState.undoHistory.length === 0) return;

  const last = GameState.undoHistory.pop();
  GameState.moveHistory.pop();
  GameState.pegs[last.to].pop();
  GameState.pegs[last.from].push(last.disk);
  GameState.moves = Math.max(0, GameState.moves - 1);

  // Remove last log entry
  const log = document.getElementById('move-log');
  if (log.lastChild) log.removeChild(log.lastChild);

  renderGame();
}

// ============================================
// DIFFICULTY
// ============================================
function setDifficulty(n) {
  GameState.numDisks = n;
  GameState.gameStarted = false;
  GameState.reset(n);

  document.querySelectorAll('.diff-btn').forEach(b => b.classList.remove('active'));
  document.querySelector(`[data-disks="${n}"]`).classList.add('active');

  // Re-enable start button when difficulty changes
  document.getElementById('btn-start').textContent = '▶ Start Challenge';
  document.getElementById('btn-start').disabled = false;

  document.getElementById('move-log').innerHTML = '';
  document.getElementById('hint-msg').style.display = 'none';
  hideError();

  if (GameState.learnMode) updateLearnPanel();

  renderGame();
}

// ============================================
// START / RESTART
// ============================================
function startGame() {
  if (GameState.gameOver) return;
  GameState.reset(GameState.numDisks);
  GameState.gameStarted = true;
  document.getElementById('move-log').innerHTML = '';
  document.getElementById('hint-msg').style.display = 'none';
  hideError();
  startGlobalTimer();
  renderGame();

  document.getElementById('btn-start').textContent = '▶ STARTED';
  document.getElementById('btn-start').disabled = true;
}

function restartPuzzle() {
  if (GameState.gameOver) return;
  GameState.reset(GameState.numDisks);
  GameState.gameStarted = true;
  document.getElementById('move-log').innerHTML = '';
  document.getElementById('hint-msg').style.display = 'none';
  document.getElementById('btn-start').textContent = '▶ STARTED';
  document.getElementById('btn-start').disabled = true;
  hideError();
  renderGame();
}

// ============================================
// LEARNING MODE
// ============================================
function toggleLearnMode() {
  GameState.learnMode = !GameState.learnMode;
  const panel = document.getElementById('learning-panel');

  if (GameState.learnMode) {
    panel.classList.add('active');
    GameState.learnStep = 0;
    GameState.learnMoves = solveHanoi(GameState.numDisks, 'A', 'C', 'B');
    updateLearnPanel();
    document.getElementById('btn-learn').textContent = '✕ Close Learn';
  } else {
    panel.classList.remove('active');
    if (GameState.learnInterval) { clearInterval(GameState.learnInterval); GameState.learnInterval = null; }
    document.getElementById('btn-learn').textContent = '📚 Learn Mode';
  }
}

function updateLearnPanel() {
  const moves = GameState.learnMoves;
  const step = GameState.learnStep;
  const annotations = ANNOTATIONS[GameState.numDisks] || [];

  // Progress dots
  const dotsEl = document.getElementById('learn-dots');
  dotsEl.innerHTML = '';
  moves.forEach((_, i) => {
    const dot = document.createElement('div');
    dot.className = `learn-dot ${i < step ? 'done' : i === step ? 'current' : ''}`;
    dotsEl.appendChild(dot);
  });

  // Step display
  if (step < moves.length) {
    const m = moves[step];
    const ann = annotations[step] || {};
    document.getElementById('learn-step-num').textContent = `Step ${step + 1} of ${moves.length}`;
    document.getElementById('learn-step-move').textContent = ann.move || `Move Disk ${m.disk} from Peg ${m.from} → Peg ${m.to}`;
    document.getElementById('learn-step-annotation').textContent = ann.annotation || `Stack ${m.from}: pop(${m.disk}), Stack ${m.to}: push(${m.disk})`;
  } else {
    document.getElementById('learn-step-num').textContent = 'Complete!';
    document.getElementById('learn-step-move').textContent = `All ${moves.length} steps done ✓`;
    document.getElementById('learn-step-annotation').textContent = `Minimum moves = 2^${GameState.numDisks} - 1 = ${moves.length}. Optimal solution complete!`;
  }
}

function learnPrev() {
  if (GameState.learnStep > 0) {
    GameState.learnStep--;
    updateLearnPanel();
  }
}

function learnNext() {
  if (GameState.learnStep < GameState.learnMoves.length) {
    GameState.learnStep++;
    updateLearnPanel();
  }
}

function learnAutoplay() {
  if (GameState.learnInterval) return; // already playing
  document.getElementById('btn-autoplay').classList.add('active');
  document.getElementById('btn-pause').classList.remove('active');
  GameState.learnInterval = setInterval(() => {
    if (GameState.learnStep >= GameState.learnMoves.length) {
      clearInterval(GameState.learnInterval);
      GameState.learnInterval = null;
      document.getElementById('btn-autoplay').classList.remove('active');
      return;
    }
    GameState.learnStep++;
    updateLearnPanel();
  }, 1500);
}

function learnPause() {
  if (GameState.learnInterval) {
    clearInterval(GameState.learnInterval);
    GameState.learnInterval = null;
    document.getElementById('btn-autoplay').classList.remove('active');
    document.getElementById('btn-pause').classList.add('active');
  }
}

// ============================================
// MODALS
// ============================================
function showVictoryModal() {
  const optimal = Math.pow(2, GameState.numDisks) - 1;
  const efficiency = Math.round((optimal / GameState.moves) * 100);

  document.getElementById('v-moves').textContent = GameState.moves;
  document.getElementById('v-optimal').textContent = optimal;
  document.getElementById('v-efficiency').textContent = `${efficiency}%`;
  document.getElementById('v-disks').textContent = GameState.numDisks;
  document.getElementById('v-msg').textContent =
    GameState.moves === optimal
      ? '🏆 PERFECT! You solved it in the minimum number of moves!'
      : `You used ${GameState.moves - optimal} extra moves. Try again for a perfect score!`;

  document.getElementById('modal-victory').classList.add('active');
}

function closeVictory() {
  document.getElementById('modal-victory').classList.remove('active');
  if (GameState.numDisks < 5) {
    const next = GameState.numDisks + 1;
    setDifficulty(next);
    // Auto-start next difficulty, timer already running
    GameState.gameStarted = true;
    document.getElementById('btn-start').textContent = '▶ STARTED';
    document.getElementById('btn-start').disabled = true;
    renderGame();
  }
}

function showSummaryModal() {
  document.getElementById('s-puzzles').textContent = GameState.puzzlesCompleted;
  document.getElementById('s-moves').textContent = GameState.totalMoves;
  document.getElementById('s-hints').textContent = GameState.hints;
  document.getElementById('s-time').textContent = '20:00';
  const cleared = GameState.difficultiesCleared.length > 0
    ? GameState.difficultiesCleared.map(n => `${n} Disks`).join(', ')
    : 'None';
  document.getElementById('s-difficulties').textContent = cleared;
  document.getElementById('modal-summary').classList.add('active');
}

// ============================================
// INIT
// ============================================
document.addEventListener('DOMContentLoaded', () => {
  GameState.reset(3);
  renderGame();
  updateTimerDisplay();
});
