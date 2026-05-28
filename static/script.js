/* Full front-end JS: SocketIO, Charts, Chat, Ambient, Breathing, Theme, Logs */

/* Socket IO */
const socket = io();

/* DOM refs */
const gsrVal = document.getElementById('gsrVal');
const bpmVal = document.getElementById('bpmVal');
const stressBar = document.getElementById('stressBar');
const stressLabel = document.getElementById('stressLabel');
const stressPercentLarge = document.getElementById('stressPercentLarge');
const liveLog = document.getElementById('liveLog');
const downloadBtn = document.getElementById('downloadLogs');
const clearLogsBtn = document.getElementById('clearLogs');

const startBreathBtn = document.getElementById('startBreathBtn');
const stopBreathBtn = document.getElementById('stopBreathBtn');
const breathingCircle = document.getElementById('breathing-circle');
const breathingText = document.getElementById('breathing-text');
const calmMusic = document.getElementById('calm-music');

const newJokeBtn = document.getElementById('newJokeBtn');

const chatBox = document.getElementById('chatBox');
const chatInput = document.getElementById('chatMessage');
const sendChat = document.getElementById('sendChat');
const clearChat = document.getElementById('clearChat');
const prompts = document.querySelectorAll('.prompt');

const ambientSelect = document.getElementById('ambientSelect');
const playAmbient = document.getElementById('playAmbient');
const pauseAmbient = document.getElementById('pauseAmbient');
const ambientAudio = document.getElementById('ambientAudio');
const volumeControl = document.getElementById('volumeControl');

const themeToggle = document.getElementById('themeToggle');

/* Session Summary Modal */
const sessionModal = document.getElementById("sessionModal");
const openSessionModal = document.getElementById("openSessionModal");
const closeModal = document.getElementById("closeModal");

/* ---------------- SESSION TRACKING ---------------- */
let sessionActive = false;
let sessionStartTime = null;
let sessionEndTime = null;
let sessionData = [];

/* ---------------- LOGGING ---------------- */
let frontendLogs = [];
function addLogLine(txt) {
  const ts = new Date().toLocaleString();
  frontendLogs.push({ timestamp: new Date().toISOString(), raw: txt });
  liveLog.textContent = frontendLogs.slice(-200).map(l => l.raw).join('\n');
}

/* ---------------- THEME ---------------- */
function applyTheme(isLight) {
  if (isLight) document.body.classList.add('light');
  else document.body.classList.remove('light');
  localStorage.setItem('prefersLight', isLight ? '1' : '0');
}
themeToggle.addEventListener('change', () => applyTheme(themeToggle.checked));
const saved = localStorage.getItem('prefersLight');
applyTheme(saved === '1');
if (saved === '1') themeToggle.checked = true;

/* ---------------- CHARTS ---------------- */
const stressCtx = document.getElementById('stressChart').getContext('2d');
const stressChart = new Chart(stressCtx, {
  type: 'line',
  data: { labels: [], datasets: [{ label: 'Stress Index', data: [], borderColor: '#2ec4ff', backgroundColor: 'rgba(46,196,255,0.08)', tension: 0.3, fill: true, pointRadius: 0 }] },
  options: { responsive: true, maintainAspectRatio: false, animation: false, scales: { x: { grid: { color: 'rgba(255,255,255,0.04)' }, ticks: { color: '#7b8794', maxTicksLimit: 8 } }, y: { beginAtZero: true, max: 100, grid: { color: 'rgba(255,255,255,0.04)' }, ticks: { color: '#7b8794', stepSize: 20 } } }, plugins: { legend: { display: false } } }
});

const sparkCtx = document.getElementById('liveSpark').getContext('2d');
const sparkChart = new Chart(sparkCtx, {
  type: 'line',
  data: { labels: [], datasets: [{ data: [], borderColor: '#6ef0c7', pointRadius: 0, tension: 0.3 }] },
  options: { responsive: true, maintainAspectRatio: false, animation: false, scales: { x: { display: false }, y: { display: false, min: 0, max: 2 } }, plugins: { legend: { display: false } } }
});

const weeklyCtx = document.getElementById('weeklyChart').getContext('2d');
const weeklyChart = new Chart(weeklyCtx, {
  type: 'line',
  data: { labels: [], datasets: [{ label: '48h Stress', data: [], borderColor: '#6ef0c7', backgroundColor: 'rgba(110,240,199,0.08)', tension: 0.3, fill: true, pointRadius: 0 }] },
  options: { responsive: true, maintainAspectRatio: false, animation: false, scales: { x: { ticks: { maxTicksLimit: 12, color: '#7b8794' } }, y: { beginAtZero: true, max: 100, grid: { color: 'rgba(255,255,255,0.04)' }, ticks: { color: '#7b8794', stepSize: 20 } } }, plugins: { legend: { display: false } } }
});

const hourlyCtx = document.getElementById('hourlyChart').getContext('2d');
const hourlyChart = new Chart(hourlyCtx, {
  type: 'bar',
  data: { labels: [], datasets: [{ label: 'Hourly Avg', data: [], backgroundColor: 'rgba(46,196,255,0.25)', borderRadius: 5, barThickness: 12 }] },
  options: { responsive: true, maintainAspectRatio: false, animation: false, scales: { x: { ticks: { color: '#7b8794', maxTicksLimit: 8 }, grid: { display: false } }, y: { beginAtZero: true, max: 100, ticks: { color: '#7b8794', stepSize: 20 }, grid: { color: 'rgba(255,255,255,0.05)' } } }, plugins: { legend: { display: false } } }
});

/* Glow color based on stress */
function setChartGlow(chart, stress) {
  let color = stress < 40 ? '#2ec4ff' : stress < 70 ? '#6ef0c7' : stress < 85 ? '#ffc857' : '#ff6b6b';
  const ds = chart.data.datasets[0];
  ds.borderColor = color;
  ds.backgroundColor = colorToRgba(color, 0.08);
  chart.update('none');
}
function colorToRgba(hex, alpha) {
  const h = hex.replace('#','');
  const bigint = parseInt(h,16);
  return `rgba(${(bigint>>16)&255},${(bigint>>8)&255},${bigint&255},${alpha})`;
}

/* ---------------- SOCKET DATA ---------------- */
socket.on('sensor_update', data => {
  const g = Number(data.gsr).toFixed(3);
  const b = Number(data.bpm).toFixed(1);
  const si = Number(data.stress_index);
  const ts = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  gsrVal.textContent = g;
  bpmVal.textContent = b + ' bpm';
  stressPercentLarge.textContent = si + '%';
  stressLabel.textContent = data.stress_level;
  stressBar.style.width = si + '%';
  document.getElementById('hlGsr').textContent = g;
  document.getElementById('hlBpm').textContent = b;
  addLogLine(`${ts} | GSR:${g} | BPM:${b} | Stress:${si}%`);

  stressChart.data.labels.push(ts);
  stressChart.data.datasets[0].data.push(si);
  if (stressChart.data.labels.length > 40) { stressChart.data.labels.shift(); stressChart.data.datasets[0].data.shift(); }
  setChartGlow(stressChart, si);

  sparkChart.data.labels.push('');
  sparkChart.data.datasets[0].data.push(Number(g));
  if (sparkChart.data.datasets[0].data.length > 60) { sparkChart.data.labels.shift(); sparkChart.data.datasets[0].data.shift(); }
  sparkChart.update('none');

  updateHourlySeries(si);

  if (sessionActive) sessionData.push(si);

  updateBreathingColor(si);
});

/* ---------------- HOURLY SERIES ---------------- */
let hourlyBuckets = [];
function updateHourlySeries(val) {
  const h = new Date().getHours();
  if (hourlyBuckets.length === 0 || hourlyBuckets[hourlyBuckets.length - 1].hour !== h) {
    hourlyBuckets.push({ hour: h, values: [val] });
    if (hourlyBuckets.length > 24) hourlyBuckets.shift();
  } else hourlyBuckets[hourlyBuckets.length - 1].values.push(val);

  const labels = hourlyBuckets.map(b => b.hour + ':00');
  const data = hourlyBuckets.map(b => Math.round(b.values.reduce((a, c) => a + c, 0) / b.values.length));
  hourlyChart.data.labels = labels;
  hourlyChart.data.datasets[0].data = data;
  hourlyChart.update('none');
}

/* ---------------- CHEERFUL ZONE ---------------- */
newJokeBtn.addEventListener('click', async () => {
  newJokeBtn.disabled = true; newJokeBtn.textContent = 'Loading...';
  try {
    const r = await fetch('/api/joke');
    const j = await r.json();
    document.getElementById('jokeText').textContent = j.joke || 'A quick pause helps.';
  } catch { document.getElementById('jokeText').textContent = 'Take a deep breath — you got this.'; }
  newJokeBtn.disabled = false; newJokeBtn.textContent = 'Cheer Me Up';
});

/* ---------------- CHATBOT ---------------- */
function addChat(msg, who = 'ai') {
  const d = document.createElement('div');
  d.className = 'chat-msg ' + (who === 'user' ? 'user' : 'ai');
  d.textContent = msg;
  chatBox.appendChild(d);
  chatBox.scrollTop = chatBox.scrollHeight;
}
function clearChatBox() { chatBox.innerHTML = ''; addChat("Hi — I can guide small practices. Try: 'Quick calming tip'"); }

sendChat.addEventListener('click', async () => {
  const q = chatInput.value.trim(); if (!q) return;
  addChat(q, 'user'); chatInput.value = ''; addChat('Thinking...', 'ai');
  try {
    const r = await fetch('/api/ai-tip', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ prompt: q }) });
    const j = await r.json();
    const ai = chatBox.querySelectorAll('.chat-msg.ai'); ai[ai.length - 1].textContent = j.text || j.error || 'No response.';
  } catch { const ai = chatBox.querySelectorAll('.chat-msg.ai'); ai[ai.length - 1].textContent = 'AI failed.'; }
});
prompts.forEach(btn => btn.addEventListener('click', (e) => {
  const q = e.target.textContent; addChat(q, 'user'); addChat('Thinking...', 'ai');
  fetch('/api/ai-tip', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ prompt: q }) })
    .then(r => r.json()).then(j => {
      const ai = chatBox.querySelectorAll('.chat-msg.ai');
      ai[ai.length - 1].textContent = j.text || 'No response.';
    });
}));
clearChat.addEventListener('click', clearChatBox);
/* ---------------- AMBIENT ---------------- */
ambientAudio.volume = 0.5;
playAmbient.addEventListener('click', () => {
  sessionActive = true;
  sessionStartTime = new Date();
  sessionData = [];
  ambientAudio.src = `/static/${ambientSelect.value}`;
  ambientAudio.play().catch(() => {});
});
pauseAmbient.addEventListener('click', () => {
  sessionActive = false;
  sessionEndTime = new Date();
  ambientAudio.pause();
});
volumeControl.addEventListener('input', () => ambientAudio.volume = Number(volumeControl.value));
volumeControl.addEventListener('input', () => ambientAudio.volume = Number(volumeControl.value));

/* ---------------- BREATHING ---------------- */
let breathing = false, breathTimer = null;
function updateBreathingColor(stressIndex) {
  breathingCircle.classList.remove('breath-low', 'breath-normal', 'breath-high', 'breath-veryhigh');
  if (stressIndex < 40) breathingCircle.classList.add('breath-low');
  else if (stressIndex < 70) breathingCircle.classList.add('breath-normal');
  else if (stressIndex < 85) breathingCircle.classList.add('breath-high');
  else breathingCircle.classList.add('breath-veryhigh');
}
startBreathBtn.addEventListener('click', () => {
  if (breathing) return;
  sessionActive = true;
  sessionStartTime = new Date();
  sessionData = [];
  breathing = true;
  breathingCircle.classList.add('breathing-active');
  breathingText.textContent = 'Inhale...';
  calmMusic.play().catch(() => {});
  breathTimer = setInterval(() => { breathingText.textContent = breathingText.textContent === 'Inhale...' ? 'Exhale...' : 'Inhale...'; }, 4000);
});
stopBreathBtn.addEventListener('click', () => {
  sessionActive = false;
  sessionEndTime = new Date();
  breathing = false;
  clearInterval(breathTimer);
  breathingCircle.classList.remove('breathing-active', 'breath-low', 'breath-normal', 'breath-high', 'breath-veryhigh');
  breathingText.textContent = 'Press Start to begin';
  calmMusic.pause(); calmMusic.currentTime = 0;
});

/* ---------------- SESSION SUMMARY MODAL ---------------- */
openSessionModal.addEventListener("click", () => {
  if (!sessionStartTime || sessionData.length === 0) {
    document.getElementById("sessionModalBody").innerHTML = `
      <p>No session data captured yet.</p>
      <p>Start a breathing or ambient relaxation session to generate summary.</p>
    `;
    sessionModal.style.display = "flex";
    return;
  }

  const durationMs = (sessionEndTime ? sessionEndTime : new Date()) - sessionStartTime;
  const minutes = Math.max(1, Math.round(durationMs / 60000));
  const avg = Math.round(sessionData.reduce((a,b)=>a+b,0) / sessionData.length);
  const peak = Math.max(...sessionData);
  const start = sessionData[0];
  const end = sessionData[sessionData.length - 1];
  const trend = end < start ? "Improved ↓" : end > start ? "Increased ↑" : "Stable →";

  document.getElementById("sessionModalBody").innerHTML = `
    <p><strong>Session Duration:</strong> ${minutes} min</p>
    <p><strong>Avg Stress:</strong> ${avg}%</p>
    <p><strong>Peak Stress:</strong> ${peak}%</p>
    <p><strong>Trend:</strong> ${trend}</p>
  `;

  sessionModal.style.display = "flex";
});
closeModal.addEventListener("click", () => sessionModal.style.display = "none");
window.addEventListener("click", (e) => { if(e.target === sessionModal) sessionModal.style.display = "none"; });

/* ---------------- LOGS ---------------- */
downloadBtn.addEventListener('click', () => { window.location.href = '/download_logs'; });
clearLogsBtn.addEventListener('click', () => { frontendLogs = []; liveLog.textContent = ''; });

/* ---------------- INIT ---------------- */
clearChatBox();
fetch('/api/joke').then(r => r.json()).then(j => document.getElementById('jokeText').textContent = j.joke || '').catch(() => {});