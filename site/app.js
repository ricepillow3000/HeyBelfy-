const JOINED = 'heybelfy-joined';
const joinedDay = () => {
  try {
    const saved = localStorage.getItem(JOINED);
    const day = new Date(Date.parse(saved));
    const age = Date.now() - day.getTime();
    if (/^\d{4}-\d\d-\d\dT/.test(saved) && age >= 0 && age <= 30 * 86_400_000) return day;
    if (saved !== null) localStorage.removeItem(JOINED);
  } catch {}
  return null;
};

const timeMachine = document.querySelector('.time-machine');
const mountain = document.querySelector('.mountain');

const SENT_NOTE = 'almost there! tap the link in your inbox or spam. none? try tomorrow.';
const JOINED_NOTE = "you're in. 1. joined. 2. news only. 3. tap the time machine.";
const AGAIN_NOTE = "you're on the list! the same email only counts once.";
const thanks = () => (joinedDay() ? AGAIN_NOTE : JOINED_NOTE);
const BAD = "Hmm, that email doesn't look quite right. Is the @ or the dot missing?";
const SENT_BACK = new Map([
  ['email', { text: BAD, fix: true }],
  ['domain', { text: "Hmm, the part after the @ can't get mail. Is it spelled right?", fix: true }],
  ['other', { text: "Hmm, we can't use that one. Got another email you check?", fix: true }],
  ['check', { text: "Hmm, we couldn't check that email just now. Give it a minute and try again?" }],
  ['busy', { text: "Whoa, that's a lot of tries in a row. Your email didn't save, so give it a minute and try again." }],
  ['stuck', { text: "Hmm, something's stuck on our side. Give it a minute and try again?" }],
  ['soon', { text: "Hmm, we just tried that one. Give it a minute and try again?" }],
  ['google', { text: "Hmm, Google didn't say yes. Want to type your email instead?" }],
  ['crowd', { text: "That's a lot of emails from one spot today. Try again tomorrow?" }],
  ['quota', { text: "We're all out of emails today. Try again another day?" }],
]);
const params = new URLSearchParams(location.search);
for (const form of document.querySelectorAll('.waitlist')) {
  const note = form.querySelector('.form-note');
  const button = form.querySelector('button');
  const email = form.email;
  const write = (text, state) => {
    note.textContent = text;
    note.dataset.state = state;
  };
  const show = (text, ok, scroll = false) => {
    write(text, ok ? 'ok' : 'error');
    if (scroll) note.scrollIntoView({ block: 'nearest' });
  };
  const reject = () => email.setAttribute('aria-invalid', 'true');
  email.addEventListener('input', () => {
    if (!email.validity.valid || note.dataset.state !== 'error') return;
    note.textContent = '';
    delete note.dataset.state;
    email.removeAttribute('aria-invalid');
  });
  if (params.get('sent') === '1') show(SENT_NOTE, true, true);
  if (params.get('joined') === '1') show(thanks(), true, true);
  const sentBack = SENT_BACK.get(params.get('error'));
  if (sentBack) show(sentBack.text, false, true);
  if (sentBack?.fix) reject();

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    if (!email.validity.valid) {
      show(BAD, false, true);
      reject();
      email.focus();
      return;
    }
    email.removeAttribute('aria-invalid');
    button.disabled = true;
    write('Checking your email...', 'busy');
    try {
      const res = await fetch(form.action, {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify(Object.fromEntries(new FormData(form))),
      });
      const data = await res.json();
      if (res.ok) {
        form.reset();
        show(SENT_NOTE, true, true);
      } else {
        show(data.error || "Hmm, that didn't go through. Try again in a minute? It's fine to send it twice.", false, true);
        if (res.status === 400) {
          reject();
          email.focus();
        }
      }
    } catch {
      show("Hmm, that didn't go through. Try again in a minute? It's fine to send it twice.", false, true);
    } finally {
      button.disabled = false;
    }
  });
}
if (['sent', 'joined', 'error'].some((k) => params.has(k))) history.replaceState(null, '', location.pathname + location.hash);

const start = document.querySelector('.start');
const menu = document.querySelector('#start-menu');
const open = (on, back) => {
  menu.hidden = !on;
  start.setAttribute('aria-expanded', on);
  if (back) start.focus();
};
start.addEventListener('click', () => open(menu.hidden));
for (const part of [start, menu]) {
  part.addEventListener('focusout', (e) => {
    if (e.relatedTarget && !e.relatedTarget.closest('.start, .start-menu')) open(false);
  });
}
const founder = document.querySelector('.win-founder');
const desk = matchMedia('(min-width: 80rem) and (min-height: 35rem)');
const modeSwitch = document.querySelector('.mode-switch');
if (typeof setMode === 'function') {
  setMode(document.documentElement.dataset.mode);
  modeSwitch.hidden = false;
  modeSwitch.addEventListener('click', () => {
    const mode = document.documentElement.dataset.mode === 'dark' ? 'light' : 'dark';
    setMode(mode);
    try { localStorage.setItem('heybelfy-mode', mode); } catch {}
  });
}
const gallery = document.querySelector('#updates');
const showGallery = () => {
  if (gallery.open) return;
  if (!menu.hidden) open(false, true);
  const cut = matchMedia('(max-width: 47.99rem)').matches ? 'tall' : 'wide';
  for (const film of gallery.querySelectorAll('video:not([src])')) film.poster = `${film.dataset.film}-${film.dataset.cut ?? cut}.webp`;
  gallery.showModal();
};
gallery.addEventListener('close', () => {
  for (const film of gallery.querySelectorAll('video')) film.pause();
  if (location.hash === '#updates') history.replaceState(null, '', location.pathname + location.search);
});
gallery.addEventListener('click', async (e) => {
  const go = e.target.closest('.play');
  if (!go || go.ariaBusy === 'true') return;
  const film = go.previousElementSibling;
  const label = go.lastElementChild;
  go.ariaBusy = 'true';
  label.textContent = 'loading...';
  try {
    const res = await fetch(film.poster.replace('.webp', '.mp4'));
    if (!res.ok) throw res;
    film.src = URL.createObjectURL(await res.blob());
    film.controls = true;
    if (document.activeElement === go) film.focus();
    go.hidden = true;
    if (gallery.open && !film.closest('[role="tabpanel"]').hidden) await film.play();
  } catch (err) {
    if (err.name === 'NotAllowedError') return;
    go.hidden = false;
    go.ariaBusy = 'false';
    label.textContent = 'try again';
  }
});
const unfold = (target) => {
  if (target === gallery) showGallery();
  else if (gallery.open) gallery.close();
  if (target !== founder.parentElement && !founder.contains(target)) return target;
  if (!desk.matches) return target === founder.parentElement ? founder : target;
  founder.classList.add('open');
  relay();
  return founder;
};
const land = (target) => {
  const spot = (target.matches('h1, h2, h3, input') ? target : target.querySelector('h1, h2, h3')) ?? target;
  if (!spot.matches('input')) spot.tabIndex = -1;
  spot.focus({ preventScroll: true });
  (target.getClientRects().length ? target : spot).scrollIntoView();
};
const jump = (e, link) => {
  if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
  e.preventDefault();
  land(unfold(document.querySelector(link.hash)));
  history.pushState(null, '', link.hash);
};
const arrive = (e) => {
  const target = document.getElementById(location.hash.slice(1));
  const stop = unfold(target);
  if (e?.type === 'load' && document.activeElement?.matches?.('input')) return;
  if (stop && (stop === founder || stop === gallery || !stop.getClientRects().length)) land(stop);
};
addEventListener('popstate', arrive);

const capsuleLine = document.querySelector('.capsule-line');
timeMachine.addEventListener('click', (e) => {
  if (timeMachine.moved && e.detail) return;
  if (timeMachine.getAttribute('aria-pressed') === 'true') {
    capsuleLine.textContent = '';
    timeMachine.setAttribute('aria-pressed', 'false');
    return;
  }
  const day = joinedDay();
  capsuleLine.textContent = !day
    ? "Join the list and I'll keep the day you joined."
    : `You joined on ${day.getDate()} ${'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ')[day.getMonth()]} ${day.getFullYear()} at ${day.getHours() % 12 || 12}:${String(day.getMinutes()).padStart(2, '0')} ${day.getHours() < 12 ? 'AM' : 'PM'}`;
  timeMachine.setAttribute('aria-pressed', 'true');
  capsuleLine.scrollIntoView({ block: 'nearest' });
});

const keep = (v, lo, hi) => Math.min(Math.max(v, lo), hi);

const offset = (win) => [parseFloat(win.style.getPropertyValue('--dx')) || 0, parseFloat(win.style.getPropertyValue('--dy')) || 0];
const room = (lo, hi) => [Math.min(0, lo), Math.max(0, hi)];
const place = (win, [dx0, dy0], [ddx, ddy], box, desk, clear = () => true) => {
  const [left, right] = room(desk.left - box.left, desk.right - box.right);
  const [up, down] = room(desk.top - box.top, desk.bottom - box.bottom);
  const dx = keep(dx0 + ddx, dx0 + left, dx0 + right);
  const dy = keep(dy0 + ddy, dy0 + up, dy0 + down);
  const [cx, cy] = offset(win);
  const spot = [[dx, dy], [dx, cy], [cx, dy]].find(([x, y]) => clear(box, x - dx0, y - dy0));
  if (!spot) return;
  win.style.setProperty('--dx', `${spot[0]}px`);
  win.style.setProperty('--dy', `${spot[1]}px`);
};

const drag = (win, clear) => {
  win.addEventListener('pointerdown', (down) => {
    if (down.button !== 0 || win.active != null) return;
    win.active = down.pointerId;
    const from = offset(win);
    const box = win.getBoundingClientRect();
    const desk = win.closest('.hero, .tile-body').getBoundingClientRect();
    const start = [down.clientX, down.clientY];
    win.setPointerCapture(down.pointerId);
    win.classList.add('lifted');
    win.moved = false;
    const move = (e) => {
      if (e.pointerId !== down.pointerId) return;
      const [x, y] = [e.clientX, e.clientY];
      win.moved ||= Math.hypot(x - start[0], y - start[1]) > 4;
      place(win, from, [x - start[0], y - start[1]], box, desk, clear);
    };
    const end = (e) => {
      if (e.pointerId !== down.pointerId) return;
      win.active = null;
      win.classList.remove('lifted');
      win.removeEventListener('pointermove', move);
      win.removeEventListener('pointerup', end);
      win.removeEventListener('pointercancel', end);
      win.removeEventListener('lostpointercapture', end);
    };
    win.addEventListener('pointermove', move);
    win.addEventListener('pointerup', end);
    win.addEventListener('pointercancel', end);
    win.addEventListener('lostpointercapture', end);
  });
};

const finite = (el, names) => el.getAnimations({ subtree: true }).filter((a) => a.animationName && a.timeline === document.timeline && a.effect.getComputedTiming().iterations < Infinity && (!names || [].concat(names).includes(a.animationName)));
const ACTS = ['nudge', 'hello', 'lookout', 'cheer'];
const OWNED = { ringing: ['wake', 'dawn', 'flash', 'shake', 'beep'] };
const started = new WeakMap();
const pulse = (el, name, keyframes = OWNED[name]) => {
  const running = finite(el, keyframes);
  if (running.length) return [...new Set([...(started.get(el) ?? []), ...running])].forEach((a) => { a.currentTime = 0; });
  if (el.classList.contains(name)) return;
  el.classList.add(name);
  started.set(el, finite(el, keyframes));
  Promise.allSettled(started.get(el).map((a) => a.finished)).then(() => el.classList.remove(name));
};
addEventListener('click', (e) => {
  if (!menu.hidden && !e.target.closest('.start, .start-menu')) open(false);
  const toy = e.target.closest('.prop, .time-machine, .mountain, .px-seal, .toy, .gif');
  if (toy && !toy.moved) pulse(toy, ...(toy.matches('.toy-bin') ? ['wobble', 'wobble'] : toy.matches('.toy-pc') ? ['flicker', 'screen-blink'] : ['hop', 'hop']));
  if (toy) toy.moved = false;
  const px = e.target.closest('.belfy-px');
  if (px) {
    pulse(px, 'squish', 'squish');
    for (const act of px.getAnimations()) if (act.playState === 'finished' && ACTS.includes(act.animationName)) act.currentTime = 0;
  }
  const link = e.target.closest('a[href^="#"]');
  if (link) jump(e, link);
  const shut = e.target.closest('.bar-btn');
  if (shut) {
    founder.classList.remove('open');
    for (const tune of tunes) if (tune.playing) tune.player.pause();
    history.replaceState(null, '', location.pathname + location.search);
    relight();
    document.querySelector(`.task[href="#${shut.parentElement.id}"]`).focus();
  }
});
document.querySelectorAll('.toy-folder').forEach((folder) => {
  const photo = document.getElementById(folder.getAttribute('aria-controls'));
  folder.addEventListener('click', (e) => {
    if (folder.moved && e.detail) return;
    photo.showModal();
  });
  photo.addEventListener('close', () => folder.focus());
});
document.querySelectorAll('dialog').forEach((photo) => {
  photo.querySelector('.bevel').addEventListener('click', () => photo.close());
  photo.addEventListener('click', (e) => { if (e.target === photo && e.detail < 2) photo.close(); });
});

const plant = () => {
  mountain.classList.add('planted');
  mountain.setAttribute('aria-pressed', true);
};
addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && !menu.hidden) open(false, true);
});
const TEXT = '.hero-copy > *, .stage, .time-machine, .hero .toy';
const covers = (box, sx = 0, sy = 0) => [...document.querySelectorAll(TEXT)].filter((el) => {
  const text = el.getBoundingClientRect();
  return box.left + sx < text.right && box.right + sx > text.left && box.top + sy < text.bottom && box.bottom + sy > text.top;
});
const emptyDesk = (box, sx, sy) => covers(box, sx, sy).every((el) => covers(box).includes(el));
const STEPS = { ArrowLeft: [-16, 0], ArrowRight: [16, 0], ArrowUp: [0, -16], ArrowDown: [0, 16] };
const movable = (piece) => {
  drag(piece, emptyDesk);
  piece.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      piece.click();
      return;
    }
    if (!STEPS[e.key]) return;
    e.preventDefault();
    place(piece, offset(piece), STEPS[e.key], piece.getBoundingClientRect(), piece.closest('.hero, .tile-body').getBoundingClientRect(), emptyDesk);
  });
};
movable(mountain);
mountain.addEventListener('click', (e) => {
  const dragged = mountain.moved && e.detail !== 0;
  if (dragged) return;
  plant();
});
mountain.addEventListener('pointerup', () => {
  if (mountain.moved) pulse(mountain, 'dropped', 'puff');
});

const bubble = document.querySelector('.win-logo');
const mood = document.querySelector('.mood');
const flags = { hover: false, down: false };
let model = null;
let pout = false;
let held = 0;
let awake = false;
let glad = false;
let wake = () => {};
const feel = () => {
  const word = awake ? 'awake' : glad ? 'glad' : flags.down && (pout || !model) ? 'worried' : flags.hover || flags.down ? 'curious' : 'happy';
  mood.textContent = word;
  bubble.dataset.mood = word;
};
const mark = (name, on) => {
  awake = false;
  glad = false;
  flags[name] = on;
  if (name === 'down' && !on) {
    pout = false;
    held = 0;
  }
  if (model) model[name].value = on;
  feel();
  wake();
};
const calm = () => {
  mark('down', false);
  mark('hover', false);
};
const cheer = () => {
  glad = true;
  feel();
  pulse(bubble, 'poked', 'poke');
};
if (params.get('joined') === '1') {
  if (!joinedDay()) try { localStorage.setItem(JOINED, new Date().toISOString()); } catch {}
  pulse(timeMachine, 'hop', 'hop');
  cheer();
}
const pressing = (e) => e.key === 'Enter' || e.key === ' ';
bubble.addEventListener('pointerenter', () => mark('hover', true));
bubble.addEventListener('pointerleave', calm);
const rubber = (d, cap) => cap * Math.tanh(d / cap);
const grip = { id: null, x: 0, y: 0, dragged: false };
const vars = (o) => { for (const k in o) bubble.style.setProperty(k, o[k]); };
const aim = (e) => {
  const box = bubble.getBoundingClientRect();
  const at = (v, from, size) => Math.max(-1, Math.min(1, ((v - from) / size) * 2 - 1));
  vars({ '--px': at(e.clientX, box.left, box.width), '--py': at(e.clientY, box.top, box.height) });
};
const reach = (dx, dy) => {
  const cap = innerWidth < 600 ? 28 : 40;
  const far = Math.hypot(dx, dy);
  const give = far ? rubber(far, cap) / far : 0;
  vars({ '--tx': `${dx * give}px`, '--ty': `${dy * give}px`, '--pa': `${Math.atan2(dy, dx)}rad`, '--ps': rubber(far, cap) / cap * 0.12 });
};
const letGo = (e) => {
  if (e.pointerId !== grip.id) return;
  grip.id = null;
  bubble.classList.remove('pulling');
  vars({ '--tx': '0px', '--ty': '0px', '--ps': 0 });
  mark('down', false);
};
bubble.addEventListener('pointerdown', (e) => {
  if (e.button !== 0 || grip.id !== null) return;
  Object.assign(grip, { id: e.pointerId, x: e.clientX, y: e.clientY, dragged: false });
  bubble.setPointerCapture(e.pointerId);
  bubble.classList.add('pulling');
  aim(e);
  mark('down', true);
});
bubble.addEventListener('pointermove', (e) => {
  if (e.pointerId !== grip.id) return;
  const [dx, dy] = [e.clientX - grip.x, e.clientY - grip.y];
  grip.dragged ||= Math.hypot(dx, dy) > 6;
  reach(dx, dy);
});
for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) bubble.addEventListener(type, letGo);
bubble.addEventListener('focus', () => mark('hover', true));
bubble.addEventListener('blur', calm);
bubble.addEventListener('keydown', (e) => {
  if (!pressing(e)) return;
  if (e.repeat) e.preventDefault();
  else {
    grip.dragged = false;
    vars({ '--px': 0, '--py': 0 });
    mark('down', true);
  }
});
bubble.addEventListener('keyup', (e) => {
  if (!pressing(e)) return;
  mark('down', false);
});
bubble.addEventListener('click', () => {
  if (grip.dragged) {
    grip.dragged = false;
    return;
  }
  pulse(bubble, 'poked', 'poke');
});
const scene = document.querySelector('.ring-scene');
document.querySelector('.ring-btn').addEventListener('click', () => {
  const calm = !matchMedia('(prefers-reduced-motion: no-preference)').matches;
  if (calm) scene.classList.toggle('woke');
  pulse(scene, 'ringing');
  pulse(bubble, 'poked', 'poke');
  awake = calm ? scene.classList.contains('woke') : true;
  feel();
  const ringing = finite(scene, OWNED.ringing);
  if (ringing.length) Promise.allSettled(ringing.map((a) => a.finished)).then(() => {
    awake = false;
    feel();
  });
});

const page = document.documentElement;
const TILT = 3;
const artOf = (stick) => {
  const canvas = stick.querySelector('canvas');
  return (canvas && !canvas.hidden ? canvas : stick).getBoundingClientRect();
};
const lay = (stick, x, y) => {
  const box = stick.getBoundingClientRect();
  const art = artOf(stick);
  const cx = keep(x, box.width / 2 + Math.max(0, box.left - art.left), page.clientWidth - TILT - box.width / 2 - Math.max(0, art.left + art.width - box.left - box.width));
  const cy = keep(y, box.height / 2 + Math.max(0, box.top - art.top), page.scrollHeight - box.height / 2 - Math.max(0, art.top + art.height - box.top - box.height));
  stick.style.inset = `${cy - stick.offsetHeight / 2}px auto auto ${cx - stick.offsetWidth / 2}px`;
};
const centre = (stick) => {
  const box = stick.getBoundingClientRect();
  return [box.left + box.width / 2 + scrollX, box.top + box.height / 2 + scrollY];
};
const PROTECT = '.win-founder, div.letter, .byline, h1, h2, h3, .lede, input, main .glossy, .join-row a, .google, .made-by, .nav-join, .privacy, .time-machine, .mountain';
const GAP = 8;
const layoutBox = (el) => {
  let left = 0;
  let top = 0;
  for (let n = el; n; n = n.offsetParent) {
    left += n.offsetLeft;
    top += n.offsetTop;
  }
  return { left: left - scrollX - GAP, top: top - scrollY - GAP, right: left - scrollX + el.offsetWidth + GAP, bottom: top - scrollY + el.offsetHeight + GAP, width: el.offsetWidth + 2 * GAP, height: el.offsetHeight + 2 * GAP };
};
const hitOf = (stick) => {
  const box = artOf(stick);
  const hit = [...document.querySelectorAll(PROTECT)].filter((el) => el.offsetWidth).map(layoutBox).filter((t) => box.right > t.left && box.left < t.right && box.bottom > t.top && box.top < t.bottom).sort((a, b) => b.width * b.height - a.width * a.height)[0];
  return [box, hit];
};
const awayFromText = (stick) => {
  const art = artOf(stick);
  const boxes = [...document.querySelectorAll(PROTECT)].filter((el) => el.offsetWidth).map(layoutBox);
  const free = (dx, dy) => art.left + dx >= 0 && art.right + dx <= page.clientWidth && art.top + scrollY + dy >= 0 && art.bottom + scrollY + dy <= page.scrollHeight
    && !boxes.some((t) => art.right + dx > t.left + 0.5 && art.left + dx < t.right - 0.5 && art.bottom + dy > t.top + 0.5 && art.top + dy < t.bottom - 0.5);
  const xs = [0, -art.left, page.clientWidth - art.right, ...boxes.flatMap((t) => [t.left - art.right, t.right - art.left])];
  const ys = [0, -art.top - scrollY, page.scrollHeight - scrollY - art.bottom, ...boxes.flatMap((t) => [t.top - art.bottom, t.bottom - art.top])];
  const [dx, dy] = xs.flatMap((x) => ys.map((y) => [x, y])).filter(([x, y]) => free(x, y)).sort((a, b) => Math.abs(a[0]) + Math.abs(a[1]) - Math.abs(b[0]) - Math.abs(b[1]))[0] ?? [0, 0];
  if (!dx && !dy) return;
  const [x, y] = centre(stick);
  lay(stick, x + dx, y + dy);
};
const grab = (stick) => {
  let rig = null;
  let hold = null;
  let ripped = false;
  const lift = (at) => {
    const [x, y] = centre(stick);
    if (!stick.popover) {
      stick.popover = 'manual';
      stick.showPopover();
    }
    hold.drag = [at.clientX + scrollX - x, at.clientY + scrollY - y];
    lay(stick, x, y);
    stick.classList.add('lifted');
    if (rig) rig.carried.value = true;
  };
  const end = (e) => {
    if (!hold || e.pointerId !== hold.id) return;
    if (hold.drag) {
      stick.classList.remove('lifted');
      stick.moved = true;
      ripped = false;
      awayFromText(stick);
      if (rig) {
        rig.carried.value = false;
        rig.retape.trigger();
      }
    }
    hold = null;
  };
  stick.addEventListener('pointerdown', (down) => {
    if (down.button || hold) return;
    stick.setPointerCapture(down.pointerId);
    hold = { id: down.pointerId, at: down, start: [down.clientX, down.clientY], drag: null };
  });
  stick.addEventListener('pointermove', (e) => {
    if (!hold || e.pointerId !== hold.id) return;
    hold.at = e;
    const [x, y] = [e.clientX, e.clientY];
    if (hold.drag) lay(stick, e.clientX + scrollX - hold.drag[0], e.clientY + scrollY - hold.drag[1]);
    else if (Math.hypot(x - hold.start[0], y - hold.start[1]) >= 8 && (e.pointerType !== 'touch' || Math.abs(x - hold.start[0]) >= Math.abs(y - hold.start[1]))) {
      if (!rig || ripped) lift(e);
      else if (!hold.tugged) {
        hold.tugged = true;
        rig.side.value = x < hold.start[0] ? -1 : 1;
        rig.tug.trigger();
      }
    }
  });
  for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) stick.addEventListener(type, end);
  stick.addEventListener('contextmenu', (e) => e.preventDefault());
  stick.addEventListener('click', () => {
    if (!stick.moved) pulse(stick, 'hop', 'hop');
    stick.moved = false;
  });
  stick.addEventListener('keydown', (e) => {
    if (!STEPS[e.key]) return;
    e.preventDefault();
    const [x, y] = centre(stick);
    const touching = !!hitOf(stick)[1];
    if (!stick.popover) {
      stick.popover = 'manual';
      stick.showPopover();
    }
    lay(stick, x + STEPS[e.key][0], y + STEPS[e.key][1]);
    if (!touching) awayFromText(stick);
  });
  return (next) => {
    rig = next;
    return () => {
      ripped = true;
      if (hold && !hold.drag) lift(hold.at);
    };
  };
};
const clips = [...document.querySelectorAll('img.clip')].map((clip) => [clip, grab(clip.parentElement)]);
const relay = () => {
  const moved = [...document.querySelectorAll('.stick[popover], canvas.scrap')].filter((stick) => stick.getClientRects().length).map((stick) => [stick, ...centre(stick)]);
  for (const [stick] of moved) stick.style.inset = '0px auto auto 0px';
  for (const spot of moved) lay(...spot);
};
addEventListener('resize', () => {
  relay();
  for (const piece of document.querySelectorAll('.mountain')) {
    if (!piece.getClientRects().length) continue;
    const box = piece.getBoundingClientRect();
    const desk = piece.closest('.hero, .tile-body').getBoundingClientRect();
    const [dx, dy] = offset(piece);
    piece.style.setProperty('--dx', `${dx + keep(0, -box.left, document.documentElement.clientWidth - box.right)}px`);
    piece.style.setProperty('--dy', `${dy + keep(0, desk.top - box.top, desk.bottom - box.bottom)}px`);
    if (covers(piece.getBoundingClientRect()).length) ['--dx', '--dy'].forEach((name) => piece.style.removeProperty(name));
  }
});

const clock = document.querySelector('.tray-clock');
const setClock = () => {
  const now = new Date();
  clock.dateTime = `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}`;
  clock.textContent = now.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' });
};
const minutes = new DocumentTimeline();
const tick = () => {
  setClock();
  const now = new Date();
  const wait = new Animation(new KeyframeEffect(clock, [], 60000 - now.getSeconds() * 1000 - now.getMilliseconds()), minutes);
  wait.finished.then(tick);
  wait.play();
};
tick();
document.addEventListener('visibilitychange', setClock);

const still = matchMedia('(prefers-reduced-motion: reduce)');
const seal = bubble.querySelector('.logo-body > svg');

const crowded = (gif) => {
  const box = gif.getBoundingClientRect();
  const hero = gif.closest('.hero, .tile-body').getBoundingClientRect();
  if (box.left < hero.left - 0.5 || box.right > hero.right + 0.5 || box.top < hero.top - 0.5 || box.bottom > hero.bottom + 0.5) return true;
  const lines = [...document.querySelectorAll('.hero h1, .hero .lede')].flatMap((el) => {
    const range = document.createRange();
    range.selectNodeContents(el);
    return [...range.getClientRects()];
  });
  const others = [...document.querySelectorAll('.hero .waitlist')].filter((el) => el !== gif && el.offsetWidth).map((el) => el.getBoundingClientRect());
  return [...lines, ...others].some((o) => box.right > o.left && box.left < o.right && box.bottom > o.top && box.top < o.bottom);
};
const PIECES = '.hero .toy, .hero .time-machine, .px-seal';
const tidy = () => {
  const moved = () => [...document.querySelectorAll(PIECES)].filter((piece) => piece.style.getPropertyValue('--dx') || piece.style.getPropertyValue('--dy'));
  for (let bad = moved().find(crowded); bad; bad = moved().find(crowded)) ['--dx', '--dy'].forEach((name) => bad.style.removeProperty(name));
};
const wander = (piece) => {
  let home = [];
  drag(piece);
  piece.addEventListener('pointerdown', (e) => { if (e.pointerId === piece.active) home = offset(piece); });
  for (const type of ['pointerup', 'pointercancel']) {
    piece.addEventListener(type, (e) => {
      if (e.pointerId !== piece.active) return;
      if (piece.moved && crowded(piece)) {
        piece.style.setProperty('--dx', `${home[0]}px`);
        piece.style.setProperty('--dy', `${home[1]}px`);
      }
      tidy();
    });
  }
  piece.addEventListener('keydown', (e) => {
    if (!STEPS[e.key]) return;
    e.preventDefault();
    const was = offset(piece);
    place(piece, was, STEPS[e.key], piece.getBoundingClientRect(), piece.closest('.hero, .tile-body').getBoundingClientRect());
    if (crowded(piece)) {
      piece.style.setProperty('--dx', `${was[0]}px`);
      piece.style.setProperty('--dy', `${was[1]}px`);
    }
    tidy();
  });
};
document.querySelectorAll(PIECES).forEach(wander);
let gifsSeen = false;
const film = (video) => {
  if (!video.requestVideoFrameCallback) return;
  const screen = Object.assign(document.createElement('canvas'), { width: video.width, height: video.height });
  const paint = () => {
    if (!video.isConnected) return screen.remove();
    screen.getContext('2d').drawImage(video, 0, 0, screen.width, screen.height);
    video.requestVideoFrameCallback(paint);
  };
  video.requestVideoFrameCallback(() => {
    video.after(screen);
    video.hidden = true;
    video.play().catch(() => {});
    paint();
  });
};
const roll = () => document.querySelectorAll('.gif').forEach((gif) => {
  const frame = gif.firstElementChild;
  if (still.matches) return frame.frame && gif.replaceChildren(frame.frame);
  if (frame.frame || !gif.offsetWidth || !gifsSeen) return;
  const video = Object.assign(document.createElement('video'), { poster: frame.src, width: frame.width, height: frame.height, muted: true, loop: true, playsInline: true, autoplay: true, frame });
  for (const [type, ext] of [['video/webm', 'webm'], ['video/mp4', 'mp4']]) video.append(Object.assign(document.createElement('source'), { src: `${gif.dataset.video}.${ext}`, type }));
  frame.replaceWith(video);
  film(video);
});
still.addEventListener('change', roll);
addEventListener('resize', roll);
addEventListener('resize', tidy);
if (matchMedia('(prefers-reduced-motion: no-preference)').matches) {
  page.classList.add('js-reveal');
  const seen = new IntersectionObserver((entries) => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      entry.target.classList.add('in');
      seen.unobserve(entry.target);
      Promise.allSettled(finite(entry.target, ['wipe', 'zoom']).map((a) => a.finished)).then(() => entry.target.classList.add('opened'));
    }
  }, { rootMargin: '0px 0px -10% 0px' });
  document.querySelectorAll('.reveal').forEach((el) => seen.observe(el));
  const pieces = new Map();
  const shown = new Set();
  const resting = new Set();
  const rest = (canvas) => pieces.get(canvas)?.[shown.has(canvas) && !document.hidden && !resting.has(canvas) && !still.matches ? 'play' : 'pause']();
  const idle = (canvas, piece, wakers) => {
    let spent = 0;
    piece.on(rive.EventType.Advance, (e) => {
      spent += e.data;
      if (spent < 2.5) return;
      resting.add(canvas);
      piece.pause();
    });
    const wake = () => {
      spent = 0;
      if (resting.delete(canvas)) rest(canvas);
    };
    for (const type of ['pointerenter', 'pointermove', 'pointerdown', 'pointerup', 'pointercancel', 'lostpointercapture']) {
      for (const target of wakers) target.addEventListener(type, wake);
    }
    return wake;
  };
  const watching = new IntersectionObserver((entries) => {
    for (const entry of entries) {
      shown[entry.isIntersecting ? 'add' : 'delete'](entry.target);
      rest(entry.target);
    }
  });
  document.addEventListener('visibilitychange', () => pieces.forEach((_, canvas) => rest(canvas)));
  still.addEventListener('change', () => pieces.forEach((_, canvas) => rest(canvas)));
  const play = (anchor, canvas, options, ready, wakers = [canvas]) => {
    canvas.hidden = true;
    canvas.setAttribute('aria-hidden', 'true');
    anchor.after(canvas);
    let piece;
    try {
      piece = new rive.Rive({
        canvas,
        autoplay: true,
        autoBind: true,
        isTouchScrollEnabled: true,
        useOffscreenRenderer: true,
        ...options,
        onLoad: () => {
          const fit = () => {
            const pad = getComputedStyle(canvas);
            const width = Math.round((canvas.offsetWidth - (parseFloat(pad.paddingLeft) || 0) * 2) * devicePixelRatio);
            const height = Math.round((canvas.offsetHeight - (parseFloat(pad.paddingTop) || 0) * 2) * devicePixelRatio);
            if (canvas.width === width && canvas.height === height) return;
            canvas.width = width;
            canvas.height = height;
            piece.resizeToCanvas();
            piece.drawFrame();
          };
          canvas.hidden = false;
          pieces.set(canvas, piece);
          watching.observe(canvas);
          ready?.(piece, canvas, wakers && idle(canvas, piece, wakers));
          fit();
          new ResizeObserver(fit).observe(canvas);
        },
      });
    } catch {
      canvas.remove();
    }
    return piece;
  };
  const riv = (url, use, fail = () => {}) => fetch(url).then((res) => res.ok && res.arrayBuffer()).then((buffer) => (buffer ? use(buffer) : fail()), fail);
  const rooms = () => {
    riv('rive/room.riv', (buffer) => {
      play(timeMachine.firstElementChild, document.createElement('canvas'), { buffer, artboard: 'TimeMachine', stateMachine: 'TimeMachine', autoBind: false }, (piece) => {
        const { hover, travel } = Object.fromEntries(piece.stateMachineInputs('TimeMachine').map((input) => [input.name, input]));
        timeMachine.classList.add('rive-on');
        timeMachine.addEventListener('pointerenter', () => { hover.value = true; });
        timeMachine.addEventListener('pointerleave', () => { hover.value = false; });
        timeMachine.addEventListener('click', () => travel.fire());
      }, null);
      for (const px of document.querySelectorAll('.belfy-px')) play(px.firstElementChild, document.createElement('canvas'), { buffer, artboard: 'Belfy', stateMachine: 'Belfy', autoBind: false }, (piece) => {
        const [poke] = piece.stateMachineInputs('Belfy');
        px.classList.add('rive-on');
        px.addEventListener('click', () => poke.fire());
      }, null);
    });
  };
  const decor = () => {
    const scraps = [];
    if (matchMedia('(min-width: 64rem)').matches) riv('rive/clippings.riv', (buffer) => {
      for (const [clip, arm] of clips) {
        const stick = clip.parentElement;
        const name = clip.getAttribute('src').slice(9, -4).replace(/(^|-)./g, (m) => m.slice(-1).toUpperCase());
        const canvas = document.createElement('canvas');
        play(clip, canvas, { buffer, artboard: name, stateMachine: 'Clipping', drawingOptions: 'alwaysDraw' }, (piece) => {
          const { maxX: w, maxY: h } = piece.bounds;
          Object.assign(canvas.style, {
            width: `${(w / 332) * 100}%`,
            aspectRatio: `${w} / ${h}`,
            translate: `${((-(w - 332) / 2) / w) * 100}% ${(-70 / h) * 100}%`,
          });
          stick.classList.add('rive-on');
          relay();
          const model = piece.viewModelInstance;
          const rip = arm({ tug: model.trigger('tug'), retape: model.trigger('retape'), carried: model.boolean('carried'), side: model.number('side') });
          piece.on(rive.EventType.RiveEvent, (e) => {
            if (e.data.name !== 'ripped') return;
            const box = canvas.getBoundingClientRect();
            const k = canvas.offsetWidth / w;
            const rotate = getComputedStyle(stick).rotate;
            const turn = ((parseFloat(rotate) || 0) * Math.PI) / 180;
            const [vx, vy] = [(211 - w / 2) * k, (50 - h / 2) * k];
            const scrap = document.createElement('canvas');
            scrap.className = 'scrap';
            Object.assign(scrap.style, {
              inset: `${box.top + box.height / 2 + scrollY + vx * Math.sin(turn) + vy * Math.cos(turn) - 28 * k}px auto auto ${box.left + box.width / 2 + scrollX + vx * Math.cos(turn) - vy * Math.sin(turn) - 60 * k}px`,
              width: `${120 * k}px`,
              height: `${56 * k}px`,
              rotate,
            });
            scraps.push([play(document.body.lastElementChild, scrap, { buffer, artboard: 'Scrap', stateMachine: 'Scrap', autoBind: false }), scrap]);
            if (scraps.length > 6) {
              const [old, oldCanvas] = scraps.shift();
              old.cleanup();
              oldCanvas.remove();
            }
            rip();
          });
        }, [stick]);
      }
    });

    riv('rive/sea.riv', (buffer) => {
      for (const svg of document.querySelectorAll('svg.px-seal')) {
        if (!svg.getClientRects().length) continue;
        const canvas = document.createElement('canvas');
        canvas.className = svg.getAttribute('class');
        canvas.style.cssText = svg.getAttribute('style') ?? '';
        play(svg, canvas, { buffer, artboard: 'Seal', stateMachine: 'Seal' }, (seal) => {
          seal.viewModelInstance.number('blinkDelay').value = parseFloat(svg.style.getPropertyValue('--blink')) || 0;
          const poke = seal.viewModelInstance.trigger('poke');
          canvas.addEventListener('click', () => poke.trigger());
          wander(canvas);
          svg.classList.add('rive-on');
        });
      }
    });
  };
  const startRive = () => {
    if (typeof OffscreenCanvas === 'function' && !new OffscreenCanvas(1, 1).getContext('webgl2')) return;
    const player = document.createElement('script');
    player.src = 'vendor/rive/rive.js';
    player.onload = () => {
      rive.RuntimeLoader.setWasmUrl('vendor/rive/rive.wasm');
      rive.RuntimeLoader.setWasmFallbackUrl(null);
      decor();
      rooms();
      play(seal, document.createElement('canvas'), { src: 'rive/belfy.riv', stateMachine: 'Belfy' }, (belfy, canvas, wakeUp) => {
        wake = wakeUp;
        bubble.classList.add('rive-on');
        const inputs = belfy.viewModelInstance;
        model = { hover: inputs.boolean('hover'), down: inputs.boolean('down') };
        const sync = () => {
          flags.hover = model.hover.value;
          flags.down = model.down.value;
          feel();
        };
        model.hover.on(sync);
        model.down.on(sync);
        model.hover.value = flags.hover;
        model.down.value = flags.down;
        const eyes = belfy.artboard.node('HoverBlink');
        const turn = belfy.artboard.node('Face').rotation;
        const aim = [0, 0];
        const gaze = [0, 0];
        const look = (x, y) => {
          const box = bubble.getBoundingClientRect();
          const sx = Math.tanh((x - box.left - box.width * 0.37) / 250) * 4;
          const sy = Math.tanh((y - box.top - box.height * 0.65) / 250) * 3;
          aim[0] = sx * Math.cos(turn) + sy * Math.sin(turn);
          aim[1] = sy * Math.cos(turn) - sx * Math.sin(turn);
        };
        const field = document.querySelector('#email').getBoundingClientRect();
        look(field.left + field.width / 2, field.top + field.height / 2);
        addEventListener('pointermove', (e) => {
          look(e.clientX, e.clientY);
          wake();
        });
        belfy.on(rive.EventType.Advance, (e) => {
          held = flags.down ? held + e.data : 0;
          if (held >= 1.2 && !pout) {
            pout = true;
            feel();
          }
          gaze[0] += (aim[0] - gaze[0]) * 0.25;
          gaze[1] += (aim[1] - gaze[1]) * 0.25;
          eyes.x = gaze[0];
          eyes.y = gaze[1];
        });
      });
    };
    document.head.append(player);
  };
  if (document.readyState === 'complete') startRive();
  else addEventListener('load', startRive);
}
addEventListener('load', arrive);

const SONG_NOTE = 'This plays from Spotify, which may set its own cookies. Tap again to play.';
const SONG_LOADING = 'Loading the song...';
const SONG_FAILED = "Spotify didn't load. Tap to try again.";
const tunes = [...document.querySelectorAll('.song')].map((song) => {
  const byline = song.closest('.byline');
  return { song, note: byline.querySelector('.song-note'), bar: byline.querySelector('.song-bar') };
});
let songApi;
let songAgreed = false;
let songScript;
const makeSongPlayer = (tune) => {
  tune.bar.hidden = false;
  songApi.createController(tune.bar.firstElementChild, { uri: tune.song.dataset.uri, width: '100%', height: 80 }, (controller) => {
    tune.player = controller;
    controller.addListener('ready', () => {
      tune.note.textContent = '';
      tune.song.removeAttribute('aria-busy');
      if (tune.bar.getClientRects().length) controller.play();
    });
    controller.addListener('playback_update', (e) => {
      tune.playing = !e.data.isPaused;
      tune.song.setAttribute('aria-pressed', String(tune.playing));
      if (tune.playing) for (const t of tunes) if (t !== tune && t.playing) t.player.pause();
    });
  });
};
const loadSongApi = (src) => {
  globalThis.onSpotifyIframeApiReady = (api) => {
    songApi = api;
    for (const tune of tunes) if (tune.asked) makeSongPlayer(tune);
  };
  songScript = document.createElement('script');
  songScript.src = src;
  songScript.async = true;
  songScript.addEventListener('error', () => {
    songScript.remove();
    songScript = undefined;
    for (const tune of tunes) {
      if (!tune.asked) continue;
      tune.asked = false;
      tune.song.removeAttribute('aria-busy');
      tune.note.textContent = SONG_FAILED;
    }
  });
  document.head.append(songScript);
};
for (const tune of tunes) tune.song.addEventListener('click', () => {
  if (tune.player) return tune.player.togglePlay();
  if (!songAgreed) {
    songAgreed = true;
    tune.note.textContent = SONG_NOTE;
    return;
  }
  if (tune.asked) return;
  tune.asked = true;
  tune.note.textContent = SONG_LOADING;
  tune.song.setAttribute('aria-busy', 'true');
  if (songApi) makeSongPlayer(tune);
  else if (!songScript) loadSongApi(tune.song.dataset.api);
});

for (const list of document.querySelectorAll('[role="tablist"]')) {
  const tabs = [...list.querySelectorAll('[role="tab"]')];
  const pick = (tab) => tabs.forEach((each) => {
    const on = each === tab;
    each.setAttribute('aria-selected', String(on));
    each.tabIndex = on ? 0 : -1;
    const panel = document.getElementById(each.getAttribute('aria-controls'));
    panel.hidden = !on;
    panel.parentElement.scrollTop = 0;
    if (!on) panel.querySelector('video')?.pause();
  });
  tabs.forEach((tab, i) => {
    tab.addEventListener('click', () => pick(tab));
    tab.addEventListener('keydown', (e) => {
      const step = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
      if (!step) return;
      const next = tabs[(i + step + tabs.length) % tabs.length];
      pick(next);
      next.focus();
    });
  });
}
const welcome = document.querySelector('.welcome');
const windows = [welcome, ...document.querySelectorAll('.tile, .window:not(dialog)')];
const tasks = new Map([...document.querySelectorAll('.task')].map((task) => [document.querySelector(task.hash).parentElement, task]));
const onScreen = new Map();
const tucked = () => (!desk.matches ? welcome : founder.classList.contains('open') ? null : founder);
let picked = welcome;
const relight = () => {
  if (picked === tucked()) picked = null;
  const [biggest] = [...onScreen].reduce((best, next) => (next[0] !== tucked() && next[1] > best[1] ? next : best), [null, 0]);
  const front = picked ?? (desk.matches ? biggest ?? welcome : founder);
  windows.forEach((w) => w.classList.toggle('inactive', w !== front));
  tasks.forEach((task, w) => task.setAttribute('aria-current', String(w === front)));
};
relight();
const inView = new IntersectionObserver((entries) => {
  for (const entry of entries) {
    const area = entry.isIntersecting ? Math.max(1, entry.intersectionRect.width * entry.intersectionRect.height) : 0;
    onScreen.set(entry.target, area);
    if (entry.target === picked && !area) picked = null;
    if (area && !gifsSeen && entry.target.querySelector('.gif')) {
      gifsSeen = true;
      roll();
    }
  }
  relight();
}, { threshold: Array.from({ length: 21 }, (_, i) => i / 20) });
windows.forEach((win) => inView.observe(win));
for (const type of ['pointerdown', 'focusin']) addEventListener(type, (e) => {
  const win = e.target.closest('.tile, .window, .welcome');
  if (!windows.includes(win)) return;
  picked = win;
  relight();
});
desk.addEventListener('change', () => {
  if (picked === founder || onScreen.get(founder) || founder.parentElement.contains(document.activeElement)) unfold(founder);
  relight();
});
