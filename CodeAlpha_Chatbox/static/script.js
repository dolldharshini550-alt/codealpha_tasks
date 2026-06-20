// =============================================================
// TechOrbit — Frontend JavaScript
// Handles: space background generation, chat send/receive,
// typing animation, suggestions, themes, history, download,
// emoji reactions, local storage, and section navigation.
// =============================================================


// ── CONSTANTS & STATE ─────────────────────────────────────────
const STORAGE_KEY   = 'techorbit_history';   // localStorage key
let   conversationHistory = [];              // array of {q, a, time}
let   lastBotMessageEl    = null;            // tracks most recent bot card
let   reactionTargetEl    = null;            // which bot card gets a reaction
let   isLight             = false;           // current theme state


// ═══════════════════════════════════════════════════════════════
// SECTION 1 — SPACE BACKGROUND
// Renders twinkling stars and floating particles into the DOM.
// ═══════════════════════════════════════════════════════════════

function buildStars() {
  const container = document.getElementById('stars-container');
  const count     = window.innerWidth < 600 ? 80 : 160;

  for (let i = 0; i < count; i++) {
    const star = document.createElement('div');
    star.className = 'star';
    const size  = Math.random() * 2.5 + 0.5;
    const dur   = (Math.random() * 4 + 2).toFixed(1);
    const delay = (Math.random() * 6).toFixed(1);
    const op    = (Math.random() * 0.5 + 0.3).toFixed(2);

    star.style.cssText = `
      width:${size}px; height:${size}px;
      top:${Math.random() * 100}%;
      left:${Math.random() * 100}%;
      --duration:${dur}s;
      --delay:${delay}s;
      --max-opacity:${op};
    `;
    container.appendChild(star);
  }
}

function buildParticles() {
  const container = document.getElementById('particles-container');
  const colours   = ['#8b5cf6', '#ec4899', '#06b6d4', '#a78bfa', '#f9a8d4'];

  for (let i = 0; i < 25; i++) {
    const p   = document.createElement('div');
    p.className = 'particle';
    const size = Math.random() * 3 + 1;
    const dur  = (Math.random() * 15 + 10).toFixed(1);
    const dx   = ((Math.random() - 0.5) * 120).toFixed(0);

    p.style.cssText = `
      width:${size}px; height:${size}px;
      left:${Math.random() * 100}%;
      top:${Math.random() * 100 + 10}%;
      background:${colours[Math.floor(Math.random() * colours.length)]};
      --dx:${dx}px;
      animation-duration:${dur}s;
      animation-delay:${(Math.random() * dur).toFixed(1)}s;
    `;
    container.appendChild(p);
  }
}


// ═══════════════════════════════════════════════════════════════
// SECTION 2 — SUGGESTIONS
// Fetches 6 random FAQ questions from /suggestions and renders
// clickable chips below the chat messages area.
// ═══════════════════════════════════════════════════════════════

async function loadSuggestions() {
  try {
    const res  = await fetch('/suggestions');
    const data = await res.json();
    const wrap = document.getElementById('suggestions-chips');
    wrap.innerHTML = '';

    data.suggestions.forEach(q => {
      const chip = document.createElement('button');
      chip.className   = 'suggestion-chip';
      chip.textContent = q;
      chip.title       = q;
      chip.onclick     = () => askSample(q);
      wrap.appendChild(chip);
    });
  } catch (err) {
    console.warn('Could not load suggestions:', err);
  }
}

// Helper called by Topics section and suggestion chips
function askSample(question) {
  showSection('chat');
  document.getElementById('user-input').value = question;
  sendMessage();
}


// ═══════════════════════════════════════════════════════════════
// SECTION 3 — SENDING MESSAGES
// Reads the input, renders a user card, shows typing indicator,
// fetches the answer from /ask, and renders the bot card.
// ═══════════════════════════════════════════════════════════════

async function sendMessage() {
  const input    = document.getElementById('user-input');
  const question = input.value.trim();
  if (!question) return;

  // Hide welcome card on first message
  const welcome = document.getElementById('welcome-card');
  if (welcome) welcome.style.display = 'none';

  // Render user message card
  appendMessage('user', question);

  // Clear input
  input.value = '';
  input.style.height = 'auto';
  document.getElementById('char-count').textContent = '0';

  // Disable send while waiting
  const sendBtn = document.getElementById('send-btn');
  sendBtn.disabled = true;
  sendBtn.classList.add('loading');

  // Show animated typing indicator
  const typingEl = showTyping();

  try {
    const res  = await fetch('/ask', {
      method:  'POST',
      headers: { 'Content-Type': 'application/json' },
      body:    JSON.stringify({ question })
    });
    const data = await res.json();

    // Remove typing indicator
    typingEl.remove();

    // Render bot answer
    const answer = data.answer || 'Sorry, I could not process that.';
    lastBotMessageEl = appendMessage('bot', answer);

    // Save to conversation history (localStorage)
    const entry = { q: question, a: answer, time: formatTime(new Date()) };
    conversationHistory.push(entry);
    saveHistory();
    updateHistorySection();

    // Brief reaction panel hint
    showReactionPanel(lastBotMessageEl);

  } catch (err) {
    typingEl.remove();
    appendMessage('bot', '⚠ Could not reach the server. Make sure Flask is running on http://127.0.0.1:5000/');
  } finally {
    sendBtn.disabled = false;
    sendBtn.classList.remove('loading');
  }
}


// ── RENDER A MESSAGE CARD ──────────────────────────────────────
function appendMessage(role, text) {
  const container = document.getElementById('chat-messages');

  const row = document.createElement('div');
  row.className = `message-row ${role}`;

  // Avatar
  const avatar = document.createElement('div');
  avatar.className = role === 'bot' ? 'avatar bot-avatar' : 'avatar user-avatar';
  avatar.innerHTML = role === 'bot'
    ? '<i class="fas fa-satellite-dish"></i>'
    : '<i class="fas fa-user-astronaut"></i>';

  // Card
  const card = document.createElement('div');
  card.className = 'message-card';

  // Meta row (sender + timestamp)
  const meta = document.createElement('div');
  meta.className = 'message-meta';
  const sender = document.createElement('span');
  sender.className   = 'message-sender';
  sender.textContent = role === 'bot' ? 'TechOrbit AI' : 'You';
  const time = document.createElement('span');
  time.className   = 'message-time';
  time.textContent = formatTime(new Date());
  meta.appendChild(sender);
  meta.appendChild(time);

  // Body text
  const body = document.createElement('div');
  body.className = 'message-text';

  // Reactions container (bot only)
  const reactions = document.createElement('div');
  reactions.className = 'message-reactions';

  card.appendChild(meta);
  card.appendChild(body);
  if (role === 'bot') card.appendChild(reactions);
  row.appendChild(avatar);
  row.appendChild(card);
  container.appendChild(row);

  // Typewriter effect for bot; instant for user
  if (role === 'bot') {
    typeWriter(body, text);
  } else {
    body.textContent = text;
  }

  // Auto-scroll to bottom
  smoothScrollBottom(container);

  return card;   // return so we can attach reactions later
}


// ── TYPEWRITER EFFECT ──────────────────────────────────────────
// Reveals bot text character-by-character for a live-typing feel.
function typeWriter(el, text, speed = 14) {
  let i = 0;
  el.textContent = '';

  const interval = setInterval(() => {
    el.textContent += text[i];
    i++;
    if (i >= text.length) clearInterval(interval);
  }, speed);
}


// ── TYPING INDICATOR ──────────────────────────────────────────
function showTyping() {
  const container = document.getElementById('chat-messages');

  const wrap = document.createElement('div');
  wrap.className = 'typing-card';

  const avatar = document.createElement('div');
  avatar.className = 'avatar bot-avatar';
  avatar.innerHTML = '<i class="fas fa-satellite-dish"></i>';

  const dots = document.createElement('div');
  dots.className = 'typing-dots';
  dots.innerHTML = '<span></span><span></span><span></span>';

  wrap.appendChild(avatar);
  wrap.appendChild(dots);
  container.appendChild(wrap);

  smoothScrollBottom(container);
  return wrap;
}


// ── AUTO-SCROLL ────────────────────────────────────────────────
function smoothScrollBottom(el) {
  el.scrollTo({ top: el.scrollHeight, behavior: 'smooth' });
}


// ═══════════════════════════════════════════════════════════════
// SECTION 4 — INPUT HELPERS
// ═══════════════════════════════════════════════════════════════

// Send on Enter (Shift+Enter inserts newline)
function handleKeyDown(e) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    sendMessage();
  }
}

// Auto-grow textarea as user types
function autoResize(el) {
  el.style.height = 'auto';
  el.style.height = Math.min(el.scrollHeight, 120) + 'px';
  document.getElementById('char-count').textContent = el.value.length;
}


// ═══════════════════════════════════════════════════════════════
// SECTION 5 — THEME TOGGLE (Dark ↔ Light)
// ═══════════════════════════════════════════════════════════════

function toggleTheme() {
  isLight = !isLight;
  document.body.classList.toggle('light-mode', isLight);
  localStorage.setItem('techorbit_theme', isLight ? 'light' : 'dark');

  // Update icon & label in both sidebar and mobile bar
  const icon  = document.getElementById('theme-icon');
  const label = document.getElementById('theme-label');
  const mIcon = document.getElementById('mobile-theme-icon');

  if (isLight) {
    icon.className  = 'fas fa-moon';
    if (label) label.textContent = 'Dark Mode';
    if (mIcon) mIcon.className   = 'fas fa-moon';
  } else {
    icon.className  = 'fas fa-sun';
    if (label) label.textContent = 'Light Mode';
    if (mIcon) mIcon.className   = 'fas fa-sun';
  }
}

function restoreTheme() {
  const saved = localStorage.getItem('techorbit_theme');
  if (saved === 'light') toggleTheme();
}


// ═══════════════════════════════════════════════════════════════
// SECTION 6 — CLEAR CHAT
// ═══════════════════════════════════════════════════════════════

function clearChat() {
  const container = document.getElementById('chat-messages');
  container.innerHTML = '';

  // Rebuild welcome card
  const welcome = document.createElement('div');
  welcome.className = 'welcome-card';
  welcome.id        = 'welcome-card';
  welcome.innerHTML = `
    <div class="welcome-orbit-icon">
      <i class="fas fa-satellite-dish"></i>
      <div class="orbit-ring-sm ring-1"></div>
      <div class="orbit-ring-sm ring-2"></div>
    </div>
    <h2 class="welcome-title">Hello, Explorer! 👋</h2>
    <p class="welcome-desc">
      I'm <strong>TechOrbit</strong>, your AI-powered technical FAQ assistant.<br>
      Ask me anything about programming, DevOps, data structures, ML, and more.
    </p>
    <div class="topic-grid">
      <div class="topic-chip"><i class="fab fa-python"></i> Python & JS</div>
      <div class="topic-chip"><i class="fas fa-database"></i> Databases</div>
      <div class="topic-chip"><i class="fas fa-box"></i> Docker</div>
      <div class="topic-chip"><i class="fas fa-brain"></i> ML & AI</div>
      <div class="topic-chip"><i class="fas fa-code-branch"></i> Git & DevOps</div>
      <div class="topic-chip"><i class="fas fa-cloud"></i> Cloud</div>
    </div>
  `;
  container.appendChild(welcome);

  // Clear conversation history for download
  conversationHistory = [];
  saveHistory();
  updateHistorySection();
}


// ═══════════════════════════════════════════════════════════════
// SECTION 7 — DOWNLOAD CHAT AS TXT
// ═══════════════════════════════════════════════════════════════

function downloadChat() {
  if (conversationHistory.length === 0) {
    alert('Nothing to download yet! Ask some questions first.');
    return;
  }

  let text = '======================================\n';
  text    += '  TechOrbit — Chat Export\n';
  text    += `  Exported: ${new Date().toLocaleString()}\n`;
  text    += '======================================\n\n';

  conversationHistory.forEach((entry, i) => {
    text += `[${entry.time}] Q${i + 1}: ${entry.q}\n`;
    text += `Answer: ${entry.a}\n`;
    text += '--------------------------------------\n\n';
  });

  const blob = new Blob([text], { type: 'text/plain' });
  const url  = URL.createObjectURL(blob);
  const a    = document.createElement('a');
  a.href     = url;
  a.download = `techorbit-chat-${Date.now()}.txt`;
  a.click();
  URL.revokeObjectURL(url);
}


// ═══════════════════════════════════════════════════════════════
// SECTION 8 — LOCAL STORAGE (Persist conversation)
// ═══════════════════════════════════════════════════════════════

function saveHistory() {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(conversationHistory));
  } catch (e) { /* quota exceeded or private browsing */ }
}

function loadHistory() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) conversationHistory = JSON.parse(raw);
  } catch (e) { conversationHistory = []; }
  updateHistorySection();
}

function updateHistorySection() {
  const list = document.getElementById('history-list');
  list.innerHTML = '';

  if (conversationHistory.length === 0) {
    list.innerHTML = `
      <div class="empty-history">
        <i class="fas fa-satellite"></i>
        <p>No conversations yet.<br>Head to <strong>Chat</strong> and ask your first question!</p>
      </div>
    `;
    return;
  }

  // Newest first
  [...conversationHistory].reverse().forEach(entry => {
    const item = document.createElement('div');
    item.className = 'history-item';
    item.innerHTML = `
      <div class="history-q">❓ ${entry.q}</div>
      <div class="history-a">${entry.a}</div>
      <div class="history-t">🕐 ${entry.time}</div>
    `;
    // Click to re-ask
    item.onclick = () => { showSection('chat'); askSample(entry.q); };
    list.appendChild(item);
  });
}


// ═══════════════════════════════════════════════════════════════
// SECTION 9 — EMOJI REACTIONS
// Shows the floating panel briefly after each bot response.
// ═══════════════════════════════════════════════════════════════

let reactionTimer = null;

function showReactionPanel(cardEl) {
  reactionTargetEl = cardEl;
  const panel = document.getElementById('reaction-panel');
  panel.classList.add('visible');

  // Auto-hide after 6 seconds
  clearTimeout(reactionTimer);
  reactionTimer = setTimeout(() => {
    panel.classList.remove('visible');
  }, 6000);
}

function addReaction(emoji) {
  if (!reactionTargetEl) return;

  const container = reactionTargetEl.querySelector('.message-reactions');
  if (!container) return;

  // Check if this emoji badge already exists — increment count
  let existing = container.querySelector(`[data-emoji="${emoji}"]`);
  if (existing) {
    const count = parseInt(existing.dataset.count || '1') + 1;
    existing.dataset.count = count;
    existing.textContent   = `${emoji} ${count}`;
  } else {
    const badge = document.createElement('span');
    badge.className       = 'reaction-badge';
    badge.dataset.emoji   = emoji;
    badge.dataset.count   = '1';
    badge.textContent     = emoji;
    container.appendChild(badge);
  }

  // Hide panel
  document.getElementById('reaction-panel').classList.remove('visible');
}


// ═══════════════════════════════════════════════════════════════
// SECTION 10 — SECTION NAVIGATION (Chat / Topics / History)
// ═══════════════════════════════════════════════════════════════

function showSection(name) {
  // Hide all sections
  document.querySelectorAll('.section').forEach(s => s.classList.remove('active'));
  // Show target
  document.getElementById(`section-${name}`).classList.add('active');

  // Update nav button active state
  document.querySelectorAll('.nav-item').forEach(btn => {
    btn.classList.toggle('active', btn.textContent.toLowerCase().includes(name));
  });

  // Close mobile sidebar
  document.getElementById('sidebar').classList.remove('mobile-open');
}


// ═══════════════════════════════════════════════════════════════
// SECTION 11 — SIDEBAR TOGGLE (Mobile + Desktop collapse)
// ═══════════════════════════════════════════════════════════════

function toggleSidebar() {
  const sidebar = document.getElementById('sidebar');
  // Mobile: slide in/out
  if (window.innerWidth <= 768) {
    sidebar.classList.toggle('mobile-open');
  } else {
    // Desktop: collapse/expand
    sidebar.classList.toggle('collapsed');
  }
}


// ═══════════════════════════════════════════════════════════════
// SECTION 12 — UTILITIES
// ═══════════════════════════════════════════════════════════════

function formatTime(date) {
  return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}


// ═══════════════════════════════════════════════════════════════
// SECTION 13 — INIT (runs on page load)
// ═══════════════════════════════════════════════════════════════

document.addEventListener('DOMContentLoaded', () => {
  buildStars();        // Render star field
  buildParticles();    // Render floating particles
  loadSuggestions();   // Fetch quick-question chips from Flask
  restoreTheme();      // Apply saved theme preference
  loadHistory();       // Restore conversation history from localStorage
});