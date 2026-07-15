/* ══════════════════════════════════════════════════════════════
   SecureAI Guardian — Application Logic
   Adaptive AI interview · Sentiment analysis · AI Security
══════════════════════════════════════════════════════════════ */

const API = '';   // Same-origin: backend serves this file

// ── State ─────────────────────────────────────────────────────
let state = {
  sessionId:       null,
  name:            'Candidate',
  role:            'AI/ML Engineer',
  level:           'mid',
  questionNumber:  0,
  totalQuestions:  8,
  isSubmitting:    false,
  scores:          [],
  sentiments:      [],
  securityEvents:  0,
};

// ── SVG gradient defs (injected into DOM once) ─────────────────
function injectSVGDefs() {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('class', 'svg-defs');
  svg.innerHTML = `
    <defs>
      <linearGradient id="progress-grad" x1="0%" y1="0%" x2="100%" y2="0%">
        <stop offset="0%" stop-color="#818cf8"/>
        <stop offset="100%" stop-color="#22d3ee"/>
      </linearGradient>
      <linearGradient id="report-grad" x1="0%" y1="0%" x2="100%" y2="0%">
        <stop offset="0%" stop-color="#818cf8"/>
        <stop offset="100%" stop-color="#22d3ee"/>
      </linearGradient>
    </defs>`;
  document.body.prepend(svg);
}

// ── Particle animation (setup screen) ─────────────────────────
function spawnParticles() {
  const container = document.getElementById('particles');
  if (!container) return;
  for (let i = 0; i < 22; i++) {
    const p = document.createElement('div');
    p.className = 'particle';
    const size = Math.random() * 6 + 3;
    p.style.cssText = `
      width:${size}px; height:${size}px;
      left:${Math.random()*100}%;
      animation-duration:${8 + Math.random()*12}s;
      animation-delay:${Math.random()*10}s;
    `;
    container.appendChild(p);
  }
}

// ── Screen management ─────────────────────────────────────────
function showScreen(id) {
  document.querySelectorAll('.screen').forEach(s => s.classList.remove('active'));
  document.getElementById(id).classList.add('active');
  window.scrollTo(0, 0);
}

// ── Option buttons (role / level) ─────────────────────────────
function initOptionGrids() {
  document.querySelectorAll('.option-grid').forEach(grid => {
    const isRole = grid.id === 'role-grid';
    grid.addEventListener('click', e => {
      const btn = e.target.closest('.option-btn');
      if (!btn) return;
      grid.querySelectorAll('.option-btn').forEach(b => b.classList.remove('selected'));
      btn.classList.add('selected');
      if (isRole) state.role = btn.dataset.value;
      else        state.level = btn.dataset.value;
    });
  });
}

// ── Word count live ────────────────────────────────────────────
function initWordCount() {
  const ta = document.getElementById('answer-input');
  const wc = document.getElementById('word-count');
  if (!ta || !wc) return;
  ta.addEventListener('input', () => {
    const words = ta.value.trim() ? ta.value.trim().split(/\s+/).length : 0;
    wc.textContent = `${words} word${words !== 1 ? 's' : ''}`;
  });
}

// ── Keyboard shortcut: Enter to submit ────────────────────────
function handleKeydown(e) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    submitAnswer();
  }
}

// ══════════════════════════════════════════════════════════════
//  START INTERVIEW
// ══════════════════════════════════════════════════════════════
async function startInterview() {
  const nameEl = document.getElementById('candidate-name');
  state.name  = (nameEl.value.trim() || 'Candidate');

  const btn = document.getElementById('start-btn');
  const txt = document.getElementById('start-btn-text');
  const spn = document.getElementById('start-spinner');
  btn.disabled = true; txt.classList.add('hidden'); spn.classList.remove('hidden');

  try {
    const res = await fetch(`${API}/api/session/start`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ role: state.role, level: state.level, name: state.name }),
    });
    if (!res.ok) throw new Error(await res.text());
    const data = await res.json();

    state.sessionId      = data.session_id;
    state.totalQuestions = data.total_questions;
    state.questionNumber = 1;

    // Populate sidebar
    document.getElementById('sb-name').textContent  = state.name;
    document.getElementById('sb-role').textContent  = state.role;
    document.getElementById('sb-level').textContent = capitalize(state.level);
    document.getElementById('q-total').textContent  = state.totalQuestions;
    updateProgress(0, state.totalQuestions);

    showScreen('screen-interview');
    clearMessages();

    // Welcome then first question
    addMessage('ai', data.greeting || `Welcome, ${state.name}!`);
    setTimeout(() => addMessage('ai', data.question, { isQuestion: true }), 600);

  } catch (err) {
    alert(`Failed to start interview: ${err.message}`);
  } finally {
    btn.disabled = false; txt.classList.remove('hidden'); spn.classList.add('hidden');
  }
}

// ══════════════════════════════════════════════════════════════
//  SUBMIT ANSWER
// ══════════════════════════════════════════════════════════════
async function submitAnswer() {
  if (state.isSubmitting) return;

  const ta = document.getElementById('answer-input');
  const answer = ta.value.trim();
  if (!answer) { ta.focus(); ta.style.borderColor = '#f87171'; setTimeout(() => ta.style.borderColor = '', 1200); return; }

  state.isSubmitting = true;
  setSubmitLoading(true);

  addMessage('user', answer);
  ta.value = '';
  document.getElementById('word-count').textContent = '0 words';

  const typing = addTypingIndicator();

  try {
    const res = await fetch(`${API}/api/session/${state.sessionId}/answer`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ answer }),
    });
    if (!res.ok) throw new Error(await res.text());
    const data = await res.json();

    typing.remove();

    // ── Security alert ────────────────────────────────────────
    if (!data.security.is_safe) {
      state.securityEvents++;
      updateSecurityBadge(data.security);
      addMessage('alert', `🛡️ Security Alert: ${data.security.threat_type} — ${data.security.action_taken}`);
    }

    // ── Sentiment update ──────────────────────────────────────
    updateSentimentMeters(data.sentiment, data.score);
    state.scores.push(data.score);
    state.sentiments.push(data.sentiment.compound_score);
    updateAvgScore();
    drawTrendChart('trend-canvas', state.scores, state.sentiments);

    // ── Evaluation bubble ─────────────────────────────────────
    const scoreClass = data.score >= 0.7 ? 'high' : data.score >= 0.45 ? 'mid' : 'low';
    const scoreLabel = `${Math.round(data.score * 100)}/100`;
    addMessage('eval',
      `${data.evaluation}\n\n💡 ${data.feedback}`,
      { score: data.score, scoreClass, scoreLabel }
    );

    // ── Strengths / improvements ──────────────────────────────
    if (data.strengths?.length || data.improvements?.length) {
      showStrengthsPanel(data.strengths || [], data.improvements || []);
    }

    // ── Progress ──────────────────────────────────────────────
    state.questionNumber = data.question_number + 1;
    updateProgress(data.question_number, state.totalQuestions);
    updateTopics([]);  // topics come via sidebar state

    // ── Next question or complete ─────────────────────────────
    if (data.is_complete || !data.next_question) {
      addMessage('ai', "✅ That wraps up our interview! I'm generating your comprehensive report now…");
      setTimeout(requestReport, 1800);
    } else {
      setTimeout(() => {
        addMessage('ai', data.next_question, { isQuestion: true });
        document.getElementById('answer-input').focus();
      }, 700);
    }

  } catch (err) {
    typing.remove();
    addMessage('alert', `⚠️ Error: ${err.message}. Please try again.`);
  } finally {
    state.isSubmitting = false;
    setSubmitLoading(false);
  }
}

// ══════════════════════════════════════════════════════════════
//  REPORT
// ══════════════════════════════════════════════════════════════
async function requestReport() {
  if (!state.sessionId) return;
  showScreen('screen-report');
  document.getElementById('rpt-subtitle').textContent = `Generating report for ${state.name}…`;

  try {
    const res = await fetch(`${API}/api/session/${state.sessionId}/report`);
    if (!res.ok) throw new Error(await res.text());
    const data = await res.json();
    renderReport(data);
  } catch (err) {
    document.getElementById('rpt-subtitle').textContent = `Error: ${err.message}`;
  }
}

function renderReport(data) {
  document.getElementById('rpt-subtitle').textContent =
    `${data.candidate_name} · ${data.role} · ${capitalize(data.level)}`;

  // Score ring
  const score100 = Math.round(data.average_score * 100);
  document.getElementById('rpt-score-val').textContent = score100;
  const ringEl = document.getElementById('rpt-ring');
  const circumference = 364.42;
  const offset = circumference - (circumference * data.average_score);
  setTimeout(() => { ringEl.style.strokeDashoffset = offset; }, 300);

  // Badges
  document.getElementById('rpt-perf-badge').textContent = data.overall_performance;
  document.getElementById('rpt-hire-rec').textContent   = `Recommendation: ${data.hiring_recommendation}`;

  // Feedback
  document.getElementById('rpt-feedback').textContent   = data.detailed_feedback;
  document.getElementById('rpt-next-steps').textContent = data.next_steps;

  // Strengths / improvements
  const sEl = document.getElementById('rpt-strengths');
  const iEl = document.getElementById('rpt-improvements');
  sEl.innerHTML = (data.strengths || []).map(s => `<li>${s}</li>`).join('');
  iEl.innerHTML = (data.areas_for_improvement || []).map(a => `<li>${a}</li>`).join('');

  // Topics
  const tEl = document.getElementById('rpt-topics');
  tEl.innerHTML = (data.topics_covered || []).map(t => `<span class="topic-badge">${t}</span>`).join('');

  // Meta
  document.getElementById('rpt-q-count').textContent     = data.total_questions;
  document.getElementById('rpt-sec-events').textContent  = data.security_events;
  document.getElementById('rpt-role-val').textContent    = (data.role || '').split(' ')[0];

  // Chart
  drawReportChart(data.score_trajectory || [], data.sentiment_trajectory || []);
}

function restartInterview() {
  state = {
    sessionId: null, name: 'Candidate', role: 'AI/ML Engineer', level: 'mid',
    questionNumber: 0, totalQuestions: 8, isSubmitting: false,
    scores: [], sentiments: [], securityEvents: 0,
  };
  showScreen('screen-setup');
}

// ══════════════════════════════════════════════════════════════
//  UI HELPERS
// ══════════════════════════════════════════════════════════════

function clearMessages() {
  document.getElementById('messages').innerHTML = '';
}

function addMessage(role, text, opts = {}) {
  const msgs = document.getElementById('messages');
  const div  = document.createElement('div');
  const now  = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

  const avatars = { ai: '🤖', user: '👤', eval: '📊', alert: '⚠️' };
  const avatar  = avatars[role] || '💬';

  let scoreHTML = '';
  if (opts.scoreClass) {
    scoreHTML = `<div><span class="score-chip ${opts.scoreClass}">⚡ ${opts.scoreLabel}</span></div>`;
  }

  // Preserve newlines
  const safeText = (text || '').replace(/</g,'&lt;').replace(/\n/g,'<br>');

  div.className = `msg ${role}${opts.isQuestion ? ' question' : ''}`;
  div.innerHTML = `
    <div class="msg-avatar">${avatar}</div>
    <div class="msg-content">
      <div class="msg-bubble">${safeText}</div>
      ${scoreHTML}
      <div class="msg-time">${now}</div>
    </div>`;

  msgs.appendChild(div);
  msgs.scrollTop = msgs.scrollHeight;
  return div;
}

function addTypingIndicator() {
  const msgs = document.getElementById('messages');
  const div  = document.createElement('div');
  div.className = 'msg ai typing-indicator';
  div.innerHTML = `
    <div class="msg-avatar">🤖</div>
    <div class="msg-content">
      <div class="msg-bubble">
        <div class="typing-dot"></div>
        <div class="typing-dot"></div>
        <div class="typing-dot"></div>
      </div>
    </div>`;
  msgs.appendChild(div);
  msgs.scrollTop = msgs.scrollHeight;
  return div;
}

function setSubmitLoading(loading) {
  const btn = document.getElementById('submit-btn');
  const txt = document.getElementById('submit-text');
  const spn = document.getElementById('submit-spinner');
  btn.disabled   = loading;
  loading ? txt.classList.add('hidden')    : txt.classList.remove('hidden');
  loading ? spn.classList.remove('hidden') : spn.classList.add('hidden');
}

// ── Progress ring ─────────────────────────────────────────────
function updateProgress(current, total) {
  document.getElementById('q-current').textContent = current;
  document.getElementById('q-total').textContent   = total;
  const circumference = 238.76;
  const offset = circumference - (circumference * (current / total));
  document.getElementById('progress-ring-fill').style.strokeDashoffset = offset;
}

// ── Sentiment meters ──────────────────────────────────────────
function updateSentimentMeters(s, score) {
  animateMeter('mf-confidence', s.confidence);
  animateMeter('mf-depth',      s.technical_depth);
  animateMeter('mf-clarity',    s.clarity);
  animateMeter('mf-quality',    score);

  document.getElementById('m-confidence').textContent = pct(s.confidence);
  document.getElementById('m-depth').textContent      = pct(s.technical_depth);
  document.getElementById('m-clarity').textContent    = pct(s.clarity);
  document.getElementById('m-quality').textContent    = pct(score);

  // Tone
  const toneEmojis = {
    'Confident & Enthusiastic': '😄',
    'Positive & Engaged':       '🙂',
    'Calm & Neutral':           '😐',
    'Uncertain':                '😟',
    'Stressed or Negative':     '😰',
    'Blocked':                  '🚫',
    'No Response':              '🤐',
  };
  document.getElementById('tone-icon').textContent  = toneEmojis[s.emotional_tone] || '😐';
  document.getElementById('tone-value').textContent = s.emotional_tone || '—';
  document.getElementById('detail-line').textContent = s.detail || '—';
}

function animateMeter(id, value) {
  const el = document.getElementById(id);
  if (el) el.style.width = `${Math.round(Math.min(1, Math.max(0, value)) * 100)}%`;
}

// ── Average score ─────────────────────────────────────────────
function updateAvgScore() {
  if (!state.scores.length) return;
  const avg = state.scores.reduce((a, b) => a + b, 0) / state.scores.length;
  document.getElementById('avg-score').textContent = Math.round(avg * 100);
}

// ── Topics sidebar ────────────────────────────────────────────
function updateTopics(newTopics) {
  // Topics are reflected in the sidebar from session state
  // Called with [] - sidebar reflects server-tracked topics via report
}

// ── Security badge ────────────────────────────────────────────
function updateSecurityBadge(sec) {
  const badge = document.getElementById('security-badge');
  const title = document.getElementById('security-title');
  const count = document.getElementById('security-events-count');

  badge.classList.remove('safe', 'threat', 'pii');
  if (sec.threat_type?.includes('PII')) {
    badge.classList.add('pii');
    title.textContent = 'PII Detected';
  } else if (!sec.is_safe) {
    badge.classList.add('threat');
    title.textContent = 'Threat Blocked';
  }
  count.textContent = `${state.securityEvents} event${state.securityEvents !== 1 ? 's' : ''} detected`;
}

// ── Strengths panel ───────────────────────────────────────────
function showStrengthsPanel(strengths, improvements) {
  const panel = document.getElementById('strength-section');
  const sEl   = document.getElementById('strengths-list');
  const iEl   = document.getElementById('improve-list');

  sEl.innerHTML = strengths.map(s => `<span class="tag">✓ ${s}</span>`).join('');
  iEl.innerHTML = improvements.map(i => `<span class="tag">→ ${i}</span>`).join('');
  panel.style.display = 'flex';
}

// ══════════════════════════════════════════════════════════════
//  CHARTS (Canvas-based, no external libs)
// ══════════════════════════════════════════════════════════════

function drawTrendChart(canvasId, scores, sentiments) {
  const canvas = document.getElementById(canvasId);
  if (!canvas || !scores.length) return;
  const ctx = canvas.getContext('2d');
  const W = canvas.width, H = canvas.height;
  ctx.clearRect(0, 0, W, H);

  // Grid lines
  ctx.strokeStyle = 'rgba(255,255,255,0.04)';
  ctx.lineWidth = 1;
  [0.25, 0.5, 0.75].forEach(y => {
    ctx.beginPath(); ctx.moveTo(0, H * (1 - y)); ctx.lineTo(W, H * (1 - y)); ctx.stroke();
  });

  function drawLine(data, color) {
    if (data.length < 1) return;
    const step = W / Math.max(data.length - 1, 1);
    ctx.strokeStyle = color; ctx.lineWidth = 2; ctx.lineJoin = 'round';
    ctx.beginPath();
    data.forEach((v, i) => {
      // Normalize: sentiments are -1 to 1, scores are 0 to 1
      const normalized = (typeof v === 'number') ? Math.min(1, Math.max(0, (v + 1) / 2)) : 0;
      const x = i * step;
      const y = H - (normalized * H * 0.85) - H * 0.075;
      i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
    });
    ctx.stroke();

    // Dots
    data.forEach((v, i) => {
      const normalized = Math.min(1, Math.max(0, (v + 1) / 2));
      const x = i * step;
      const y = H - (normalized * H * 0.85) - H * 0.075;
      ctx.fillStyle = color;
      ctx.beginPath(); ctx.arc(x, y, 3, 0, Math.PI * 2); ctx.fill();
    });
  }

  // Scores: already 0-1, remap to -1..1 convention via *2-1
  drawLine(scores.map(s => s * 2 - 1), '#818cf8');
  drawLine(sentiments, '#22d3ee');
}

function drawReportChart(scores, sentiments) {
  const canvas = document.getElementById('rpt-chart');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  const W = canvas.width, H = canvas.height;
  ctx.clearRect(0, 0, W, H);

  // Background
  ctx.fillStyle = 'rgba(255,255,255,0.02)';
  ctx.beginPath(); ctx.roundRect(0, 0, W, H, 8); ctx.fill();

  // Grid
  ctx.strokeStyle = 'rgba(255,255,255,0.05)';
  ctx.lineWidth = 1;
  [0.25, 0.5, 0.75, 1].forEach(y => {
    ctx.beginPath(); ctx.moveTo(10, H * (1 - y) + 10); ctx.lineTo(W - 10, H * (1 - y) + 10); ctx.stroke();
  });

  function drawLine(data, color) {
    if (!data.length) return;
    const step = (W - 20) / Math.max(data.length - 1, 1);
    const grad = ctx.createLinearGradient(0, 0, W, 0);
    grad.addColorStop(0, color); grad.addColorStop(1, color + 'aa');
    ctx.strokeStyle = grad; ctx.lineWidth = 2.5; ctx.lineJoin = 'round';
    ctx.beginPath();
    data.forEach((v, i) => {
      const normalized = Math.min(1, Math.max(0, (v + 1) / 2));
      const x = 10 + i * step;
      const y = H - 10 - (normalized * (H - 20) * 0.88);
      i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
    });
    ctx.stroke();
    data.forEach((v, i) => {
      const normalized = Math.min(1, Math.max(0, (v + 1) / 2));
      const x = 10 + i * step;
      const y = H - 10 - (normalized * (H - 20) * 0.88);
      ctx.fillStyle = color;
      ctx.beginPath(); ctx.arc(x, y, 4, 0, Math.PI * 2); ctx.fill();
      // Value label
      ctx.fillStyle = 'rgba(255,255,255,0.6)';
      ctx.font = '9px Inter'; ctx.textAlign = 'center';
      ctx.fillText(`${Math.round(v * 100 > 0 ? v * 100 : (v + 1) * 50)}`, x, y - 8);
    });
  }

  drawLine(scores.map(s => s * 2 - 1), '#818cf8');
  drawLine(sentiments, '#22d3ee');
}

// ── Utilities ─────────────────────────────────────────────────
function pct(v) { return `${Math.round((v || 0) * 100)}%`; }
function capitalize(s) { return s ? s.charAt(0).toUpperCase() + s.slice(1) : s; }

// ══════════════════════════════════════════════════════════════
//  BOOT
// ══════════════════════════════════════════════════════════════
document.addEventListener('DOMContentLoaded', () => {
  injectSVGDefs();
  spawnParticles();
  initOptionGrids();
  initWordCount();

  // Enter key on name field
  document.getElementById('candidate-name')?.addEventListener('keydown', e => {
    if (e.key === 'Enter') startInterview();
  });
});
