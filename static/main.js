import { W, H, COUNTER, SHELF, icon, person, backdrop, counter, windowView } from './art.js';

const $ = id => document.getElementById(id);
const g = $('scene').getContext('2d');
g.imageSmoothingEnabled = false;

let ws, S = null, playing = false, serverIdle = true, ready = false;
let queue = [], draining = false, skipVoice = false, pendingTalk = null, nextTimer = 0;
const gp = n => `${n.toLocaleString('en')} g`;

// ---- sound ---------------------------------------------------------------------
let ac, voiceBus, meter, meterData, current = null, muted = false;
function audio() {
  if (!ac) {
    ac = new AudioContext();
    voiceBus = ac.createGain(); meter = ac.createAnalyser(); meter.fftSize = 512; meterData = new Uint8Array(512);
    voiceBus.connect(meter); meter.connect(ac.destination);
  }
  if (ac.state === 'suspended') ac.resume();
  return ac;
}
function note(freq, at = 0, len = .12, type = 'square', vol = .05) {
  if (!ac || muted) return;
  const o = ac.createOscillator(), v = ac.createGain(), t = ac.currentTime + at;
  o.type = type; o.frequency.value = freq;
  v.gain.setValueAtTime(vol, t); v.gain.exponentialRampToValueAtTime(.0001, t + len);
  o.connect(v).connect(ac.destination); o.start(t); o.stop(t + len);
}
const sfx = {
  bell() { note(1320, 0, .5, 'triangle', .12); note(1760, .12, .7, 'triangle', .1); },
  coins() { for (let i = 0; i < 6; i++) note(1500 + Math.random() * 1400, i * .055, .09, 'square', .035); note(784, .3, .15); note(1047, .42, .3); },
  leave() { note(220, 0, .18, 'sawtooth', .05); note(165, .16, .3, 'sawtooth', .05); },
  tick() { note(620, 0, .04); }, on() { note(500, 0, .05); note(750, .05, .06); }, off() { note(750, 0, .05); note(500, .05, .06); },
};
function stopVoice() {
  skipVoice = true;
  if (current) { try { current.stop(); } catch { /* already ended */ } }
}

// ---- server messages: spoken lines hold back whatever comes after them -----------
function connect() {
  ws = new WebSocket(`ws://${location.host}/ws`);
  ws.binaryType = 'arraybuffer';
  ws.onmessage = e => {
    const m = JSON.parse(e.data);
    if (m.t === 'status') status(m);
    else if (m.t === 'toast') toast(m.text);
    else if (m.t === 'heard') { skipVoice = false; heard(m.text); }
    else if (m.t === 'idle') { serverIdle = true; flushTalk(); controls(); settle(); }
    else { queue.push(m); drain(); }
  };
  ws.onclose = e => {
    ready = false; controls(); serverIdle = true;
    if (e.reason === 'opened elsewhere') return toast('The shop was opened in another window.', 1e6);
    toast('Lost the shop server. Reconnecting...', 2500); setTimeout(connect, 2500);
  };
}
function send(t, more = {}) {
  if (ws.readyState !== 1 || !serverIdle) return false;
  serverIdle = false; ws.send(JSON.stringify({ t, ...more })); controls(); return true;
}
async function drain() {
  if (draining) return;
  draining = true;
  while (queue.length) {
    const m = queue.shift();
    try {
      if (m.t === 'state') { setState(m); if (!holding) skipVoice = false; }
      else if (m.t === 'speech') await speak(m);
      else if (m.t === 'result') await result(m);
      else if (m.t === 'report' && m.bankrupt) toast('The shop is closed for good.');
    } catch (e) { console.error(e); }
  }
  draining = false; controls(); settle();
}
function settle() {                       // once all is said and done, ring in the next customer
  clearTimeout(nextTimer);
  if (playing && ready && serverIdle && !draining && S?.phase === 'open' && !S.customer) nextTimer = setTimeout(() => send('next'), 900);
}

function status(m) {
  ready = m.ready;
  for (const li of $('boot').children) li.className = m.steps[li.dataset.k];
  $('bootError').textContent = m.error || '';
  $('continue').hidden = !m.has_save; $('continue').disabled = $('new').disabled = !ready;
  controls(); settle();
}

// ---- speech out ------------------------------------------------------------------
async function speak(m) {
  if (m.first) $('line').textContent = '';
  const before = $('line').textContent + (m.first ? '' : ' ');
  if (skipVoice) { $('line').textContent = before + m.text; return; }
  audio();
  const bytes = Uint8Array.from(atob(m.audio), c => c.charCodeAt(0));
  const buf = await ac.decodeAudioData(bytes.buffer), src = ac.createBufferSource(), pitch = S?.customer?.pitch || 1;
  src.buffer = buf; src.playbackRate.value = pitch; voiceBus.gain.value = muted ? 0 : 1; src.connect(voiceBus);
  const secs = buf.duration / pitch, t0 = performance.now();
  current = src;
  await new Promise(done => {
    let over = false;
    const end = () => { over = true; done(); };
    src.onended = end; setTimeout(end, secs * 1000 + 600);     // a suspended context never reports the end
    const type = () => {
      if (over) return;
      $('line').textContent = before + m.text.slice(0, Math.ceil(m.text.length * (performance.now() - t0) / (secs * 900)));
      requestAnimationFrame(type);
    };
    src.start(); type();
  });
  current = null; $('line').textContent = before + m.text;
}

// ---- speech in --------------------------------------------------------------------
let mic = null, micMeter, rec = null, holding = false, typedText = null;
async function openMic() {
  if (mic?.active) return true;
  try {
    mic = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
    micMeter = audio().createAnalyser(); micMeter.fftSize = 512; ac.createMediaStreamSource(mic).connect(micMeter);
    return true;
  } catch (e) {
    toast(e.name === 'NotAllowedError' ? 'Microphone blocked. Allow it in the browser, or type instead.' : 'No microphone found. You can type instead.', 5000);
    return false;
  }
}
const canTalk = () => playing && ready && S?.customer && !pendingTalk;
async function startTalk() {
  if (holding || !canTalk()) return;
  holding = true;
  stopVoice();
  if (!await openMic() || !holding) { holding = false; controls(); return; }
  const chunks = [], who = S?.customer?.name, t0 = performance.now();
  rec = new MediaRecorder(mic, { audioBitsPerSecond: 48000 });
  rec.ondataavailable = e => chunks.push(e.data);
  rec.onstop = async () => {
    rec = null;
    if (performance.now() - t0 < 350) { toast('Hold SPACE while you speak, then let go.'); return controls(); }
    pendingTalk = { who, data: await new Blob(chunks).arrayBuffer() };
    $('you').textContent = '...'; flushTalk(); controls();
  };
  rec.start(); sfx.on(); controls();
}
function stopTalk() {
  if (!holding) return;
  holding = false;
  if (rec?.state === 'recording') { const r = rec; setTimeout(() => r.state === 'recording' && r.stop(), 150); sfx.off(); }   // keep the last syllable
  controls();
}
function flushTalk() {                    // sent as soon as the customer's side is free to listen
  if (!pendingTalk || !serverIdle || ws.readyState !== 1) return;
  const { who, data, text } = pendingTalk; pendingTalk = null;
  if (S?.customer?.name !== who) { $('you').textContent = ''; return; }
  serverIdle = false;
  ws.send(text ? JSON.stringify({ t: 'text', text }) : data);
}
function heard(text) {
  $('you').textContent = text ? `You: ${text}` : '';
  if (!text) toast("They didn't catch that. Try again.");
}

// ---- interface ----------------------------------------------------------------------
let toastTimer, sure = 0;
function toast(text, ms = 3200) { $('toast').textContent = text; $('toast').classList.add('on'); clearTimeout(toastTimer); toastTimer = setTimeout(() => $('toast').classList.remove('on'), ms); }
function floatText(text, colour) { const f = $('float'); f.textContent = text; f.style.color = colour; f.classList.remove('on'); void f.offsetWidth; f.classList.add('on'); }
function el(tag, text, cls) { const e = document.createElement(tag); if (text != null) e.textContent = text; if (cls) e.className = cls; return e; }

function setState(s) {
  const fresh = s.customer && s.customer.name !== S?.customer?.name;
  S = s;
  if (fresh) { sfx.bell(); actor.arrive(s.customer); $('line').textContent = ''; $('you').textContent = ''; skipVoice = false; resetDismiss(); }
  if (!s.customer) actor.go();
  render();
}
function render() {
  const s = S, c = s.customer;
  $('top').hidden = !playing; $('gold').textContent = s.gold.toLocaleString('en');
  $('day').textContent = `Day ${s.day}`;
  $('served').textContent = s.phase === 'open' ? `Customer ${Math.min(s.served + 1, s.per_day)} of ${s.per_day}` : '';
  $('profit').textContent = `Today ${s.profit_today >= 0 ? '+' : ''}${gp(s.profit_today)}`;
  $('rent').textContent = `Rent tonight ${gp(s.rent)}`;
  $('card').hidden = !(playing && c); $('talk').hidden = !(playing && s.phase === 'open');
  $('who').replaceChildren(...(c ? [c.name, el('small', `${c.title} from ${c.home}`)] : [el('small', 'The shop is quiet for a moment...')]));
  if (!c) { $('line').textContent = ''; $('you').textContent = ''; }
  if (c) {
    const i = c.item, buy = c.side === 'buy', price = c.agreed ?? c.offer;
    const k = $('cardIcon').getContext('2d'); k.clearRect(0, 0, 18, 18); k.drawImage(icon(i.icon, i.colour), 0, 0);
    $('cardName').textContent = i.name; $('cardKind').textContent = c.missing ? 'wanted' : `${i.quality} ${i.category}`;
    $('cValue').textContent = gp(i.value); $('costRow').hidden = !buy || c.missing; if (buy) $('cCost').textContent = gp(i.cost);
    $('missing').hidden = !c.missing; $('offerLabel').parentElement.hidden = $('gainRow').hidden = c.missing;
    $('offerLabel').textContent = c.agreed != null ? 'Agreed' : buy ? 'They offer' : 'They want';
    $('cOffer').textContent = c.missing ? '' : gp(price);
    $('askRow').hidden = c.missing || c.asked == null || c.agreed != null; if (c.asked != null) $('cAsk').textContent = gp(c.asked);
    const gain = buy ? price - i.cost : i.value - price;
    $('gainRow').firstElementChild.textContent = buy ? 'Your profit' : gain >= 0 ? 'Below market' : 'Above market';
    $('cGain').textContent = buy ? `${gain >= 0 ? '+' : ''}${gp(gain)}` : gp(Math.abs(gain)); $('cGain').className = gain >= 0 ? 'up' : 'down';
    if (!sure) resetDismiss();
    const p = $('patience'); p.className = c.patience <= 2 ? 'low' : ''; p.setAttribute('aria-label', `Patience ${c.patience} of ${c.max_patience}`); p.title = 'Patience';
    p.replaceChildren(...Array.from({ length: c.max_patience }, (_, n) => el('i', null, n < c.patience ? 'on' : '')));
    $('deal').hidden = c.missing;
    $('deal').textContent = c.missing ? '' : `${buy ? 'Sell' : 'Buy'} for ${gp(price)} (E)`; $('deal').title = c.blocked || '';
  }
  $('morning').hidden = !(playing && (s.phase === 'morning' || s.phase === 'bankrupt'));
  if (!$('morning').hidden) morning();
  controls();
}
function morning() {
  const s = S, r = s.report, box = $('report'), dead = s.phase === 'bankrupt';
  box.replaceChildren();
  if (r.day) {
    box.append(el('h2', dead ? 'Bankrupt' : `Day ${r.day} is done`), el('p', `Profit ${gp(r.profit)}, rent ${gp(r.rent)} ${r.paid ? 'paid' : 'unpaid'}.`), ...r.notes.map(n => el('p', n)));
  }
  let best = 0; try { best = Number(localStorage.best) || 0; if (s.profit_total > best) localStorage.best = best = s.profit_total; } catch { /* private mode */ }
  $('mTitle').textContent = dead ? `${gp(s.profit_total)} earned over ${s.deals} deals` : `Morning of day ${s.day}`;
  $('news').textContent = dead ? `Best shop so far: ${gp(best)}` : s.news;
  $('cart').hidden = document.querySelector('.sheet h3').hidden = dead;
  $('open').textContent = dead ? 'Start again' : 'Open the shop';
  $('cart').replaceChildren(...(s.cart.length ? s.cart.map(i => {
    const b = el('button'), cv = el('canvas'); cv.width = cv.height = 18; cv.getContext('2d').drawImage(icon(i.icon, i.colour), 0, 0);
    b.append(cv, el('b', i.name), el('span', `Buy ${gp(i.cost)}`), el('small', `Market ${gp(i.value)}`));
    b.disabled = s.gold < i.cost || s.stock.length >= s.shelf; b.onclick = () => { if (send('cart', { uid: i.uid })) sfx.tick(); };
    return b;
  }) : [el('small', 'Sold out.')]));
}
function controls() {
  const c = S?.customer, can = !!canTalk();
  $('mic').disabled = !can && !holding; $('mic').classList.toggle('live', holding);
  $('micText').textContent = holding ? 'Listening... let go to send' : pendingTalk || (!serverIdle && c && !draining) ? 'They are thinking...' : 'Hold SPACE to talk';
  $('text').disabled = !can; $('deal').disabled = !c || !serverIdle || !!c.blocked; $('dismiss').disabled = !c || !serverIdle;
  $('open').disabled = !serverIdle;
}
async function result(m) {
  if (m.kind === 'deal') {
    sfx.coins();
    if (m.side === 'buy') floatText(`${m.profit >= 0 ? '+' : ''}${gp(m.profit)} profit`, m.profit >= 0 ? '#ffe08a' : '#ff9a86');
    else floatText(`Bought for ${gp(m.price)}`, '#bfe3f5');
  } else { sfx.leave(); toast(m.offended ? `${m.name} storms out in frustration!` : `${m.name} leaves without a deal.`); }
  actor.go(m.offended); await new Promise(r => setTimeout(r, 1300));
}

function resetDismiss() { clearTimeout(sure); sure = 0; $('dismiss').textContent = S?.customer?.missing ? 'Sorry, none today' : 'Turn away'; }
$('dismiss').onclick = () => {
  if (!sure && !S.customer.missing) { $('dismiss').textContent = 'Really turn them away?'; sure = setTimeout(resetDismiss, 2500); return; }
  resetDismiss(); stopVoice(); send('dismiss');
};
function shake() { if (!$('deal').disabled && !$('card').hidden) { stopVoice(); send('deal'); } }
$('deal').onclick = shake;
$('open').onclick = () => { audio(); sfx.tick(); send(S.phase === 'bankrupt' ? 'new' : 'open'); };
async function begin(t) { audio(); sfx.tick(); if (!send(t)) return; playing = true; $('title').hidden = true; openMic(); }
$('new').onclick = () => {
  if (!$('continue').hidden && $('new').dataset.sure !== '1') { $('new').dataset.sure = '1'; $('new').textContent = 'Replace the old shop?'; return; }
  begin('new');
};
$('continue').onclick = () => begin('continue');
$('typed').onsubmit = e => {
  e.preventDefault(); const text = $('text').value.trim(); $('text').value = ''; $('text').blur();
  if (text && canTalk()) { stopVoice(); $('you').textContent = `You: ${text}`; pendingTalk = { who: S.customer.name, text }; flushTalk(); controls(); }
};
$('mic').onpointerdown = e => { e.preventDefault(); startTalk(); };
addEventListener('pointerup', stopTalk); addEventListener('pointercancel', stopTalk); addEventListener('blur', stopTalk);
addEventListener('keydown', e => {
  if (e.target === $('text')) { if (e.key === 'Escape') $('text').blur(); return; }
  if (!playing || !S) return;
  if (e.code === 'Space' && S.customer) { e.preventDefault(); if (!e.repeat) startTalk(); }
  else if (e.key === 'Enter' && S.customer && document.activeElement === document.body) { e.preventDefault(); $('text').focus(); }
  else if (e.key.toLowerCase() === 'e' && !e.repeat) shake();
  else if (e.key.toLowerCase() === 'm' && !e.repeat) { muted = !muted; if (voiceBus) voiceBus.gain.value = muted ? 0 : 1; toast(muted ? 'Sound off' : 'Sound on', 1200); }
});
addEventListener('keyup', e => { if (e.code === 'Space') { if (holding) e.preventDefault(); stopTalk(); } });
document.addEventListener('click', e => { if (e.target.tagName === 'BUTTON') e.target.blur(); });   // so SPACE never re-presses a button

// ---- the shelf ------------------------------------------------------------------------
function shelfAt(e) {
  const b = $('scene').getBoundingClientRect(), x = (e.clientX - b.left) / b.width * W - SHELF.x, y = (e.clientY - b.top) / b.height * H - SHELF.y + 4;
  const cx = Math.floor(x / SHELF.cell), cy = Math.floor(y / SHELF.row);
  return cx >= 0 && cy >= 0 && cx < SHELF.cols && cy < 3 ? S?.stock[cy * SHELF.cols + cx] : null;
}
$('scene').onpointermove = e => {
  const i = playing && shelfAt(e), t = $('tip'); t.hidden = !i; $('scene').style.cursor = i && S.customer?.side === 'buy' ? 'pointer' : '';
  if (!i) return;
  t.textContent = `${i.name}\nMarket ${gp(i.value)}, paid ${gp(i.cost)}` + (S.customer?.side === 'buy' && S.customer.item.uid !== i.uid ? '\nClick to show it instead' : '');
  const b = $('stage').getBoundingClientRect(); t.style.left = `${e.clientX - b.left + 14}px`; t.style.top = `${e.clientY - b.top + 14}px`;
};
$('scene').onpointerleave = () => { $('tip').hidden = true; };
$('scene').onclick = e => {
  const i = playing && shelfAt(e);
  if (i && S.customer?.side === 'buy' && S.customer.item.uid !== i.uid) {
    if (!send('show', { uid: i.uid })) return toast('One moment, they are still thinking.', 1500);
    stopVoice(); sfx.tick(); $('you').textContent = `You bring out the ${i.name}.`; }
};

// ---- painting ----------------------------------------------------------------------------
const actor = {
  c: null, x: 0, speed: 1, mood: 0, goal: 0, img: null, key: '', leaving: false,
  arrive(c) { this.c = c; this.x = 257; this.goal = 206; this.leaving = false; this.speed = 1; this.key = ''; },
  go(fast) { if (this.c && !this.leaving) { this.leaving = true; this.goal = 257; this.speed = fast ? 2.6 : 1; } },
};
const wall = backdrop(), desk = counter();
let last = 0, talk = 0, blinkAt = 2000;
function frame(t) {
  requestAnimationFrame(frame);
  const dt = Math.min(50, t - last); last = t;
  g.drawImage(wall, 0, 0);
  const hour = !S || S.phase !== 'open' ? (S && playing ? 0 : 3.5) : S.served;
  windowView(g, hour, t);
  const stock = S?.stock || [], shown = S?.customer?.side === 'buy' ? S.customer.item.uid : -1;
  stock.forEach((i, n) => { if (i.uid !== shown) g.drawImage(icon(i.icon, i.colour), SHELF.x + 3 + (n % SHELF.cols) * SHELF.cell, SHELF.y + 2 + Math.floor(n / SHELF.cols) * SHELF.row); });

  if (meter && current) { meter.getByteTimeDomainData(meterData); let m = 0; for (const v of meterData) m = Math.max(m, Math.abs(v - 128)); talk += (Math.min(1, m / 55) - talk) * .5; } else talk *= .7;
  if (actor.c) {
    const step = dt * .055 * actor.speed, d = actor.goal - actor.x; actor.x += Math.abs(d) < step ? d : Math.sign(d) * step;
    const walking = Math.abs(d) > 1; if (S?.customer) actor.mood = S.customer.mood;
    if (t > blinkAt + 130) blinkAt = t + 1800 + Math.random() * 3000;
    const st = { talk: talk > .55 ? 1 : talk > .18 ? .3 : 0, blink: t > blinkAt, mood: actor.mood }, key = JSON.stringify(st) + actor.c.seed;
    if (key !== actor.key) { actor.img = person(actor.c, st); actor.key = key; }
    const near = 1 - Math.abs(actor.x - 206) / 51;
    g.globalAlpha = Math.min(1, near * 3 + .02);
    g.drawImage(actor.img, Math.round(actor.x - 48), 26 + (walking ? Math.round(Math.abs(Math.sin(t / 110)) * 2) : Math.round(Math.sin(t / 650) * .6 + .5)));
    g.globalAlpha = 1;
    if (actor.leaving && !walking) actor.c = null;
  }
  g.drawImage(desk, 0, 0);
  if (S?.customer && !S.customer.missing && !actor.leaving && Math.abs(actor.goal - actor.x) < 20) {
    const i = S.customer.item; g.fillStyle = '#7a1f35'; g.fillRect(146, COUNTER - 1, 34, 5); g.fillStyle = '#a8324a'; g.fillRect(146, COUNTER - 1, 34, 1);
    g.drawImage(icon(i.icon, i.colour), 154, COUNTER - 18);
  }
  const piles = Math.min(9, Math.floor(Math.log2((S?.gold || 0) / 25 + 1)));     // the till fills up as you prosper
  for (let p = 0; p < piles; p++) for (let k = 0; k < 2 + (p * 5) % 4; k++) { g.fillStyle = k % 2 ? '#d99a2e' : '#f2c14e'; g.fillRect(332 + p % 5 * 9, COUNTER - (p > 4 ? -5 : 1) - k * 2, 7, 2); }
  // candlelight
  const fl = Math.sin(t / 90) * .02 + Math.sin(t / 37) * .015, dark = hour >= 3 ? .3 : .12;
  g.fillStyle = `rgba(20,10,40,${dark})`; g.fillRect(0, 0, W, H);
  for (const [x, y] of [[130, 100], [287, 60]]) {
    g.fillStyle = '#5b6270'; g.fillRect(x - 3, y + 6, 6, 2); g.fillStyle = '#efe6cf'; g.fillRect(x - 1, y, 3, 6);
    g.fillStyle = '#ff9a3c'; g.fillRect(x - 1, y - 4, 3, 4); g.fillStyle = '#fff2b0'; g.fillRect(x, y - 3 - (Math.sin(t / 80 + x) > 0 ? 1 : 0), 1, 3);
    g.globalCompositeOperation = 'lighter';
    for (const [r, a] of [[52, .05], [34, .06], [18, .09]]) { g.fillStyle = `rgba(255,150,60,${a + fl})`; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); }
    g.globalCompositeOperation = 'source-over';
  }
  if (holding && micMeter) { micMeter.getByteTimeDomainData(meterData); let m = 0; for (const v of meterData) m = Math.max(m, Math.abs(v - 128)); $('level').style.transform = `scaleX(${Math.min(1, m / 70)})`; }
  else $('level').style.transform = 'scaleX(0)';
}
requestAnimationFrame(frame);
connect();
