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

const nokia = document.querySelector('.nokia');
const mountain = document.querySelector('.mountain');
const release = (slot) => {
  slot.removeAttribute('data-from');
  nokia.setAttribute('aria-pressed', 'false');
  mountain.setAttribute('aria-pressed', 'false');
};

const BAD = 'That email does not look right. Can you check it and try again?';
const params = new URLSearchParams(location.search);
for (const form of document.querySelectorAll('.waitlist')) {
  const note = form.querySelector('.form-note');
  const button = form.querySelector('button');
  const email = form.email;
  const write = (text, state) => {
    if (note.dataset.from) release(note);
    note.textContent = text;
    note.dataset.state = state;
  };
  const show = (text, ok, scroll = false) => {
    write(text, ok ? 'ok' : 'error');
    if (scroll) note.scrollIntoView({ block: 'nearest' });
  };
  const reject = () => email.setAttribute('aria-invalid', 'true');
  if (params.get('joined') === '1') show("You're on the list! We'll email you as we build her.", true);
  if (params.get('error') === 'email') {
    show(BAD, false);
    reject();
  }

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
    write('Saving your spot on the list...', 'busy');
    try {
      const res = await fetch(form.action, {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify(Object.fromEntries(new FormData(form))),
      });
      const data = await res.json();
      if (res.ok) {
        const trapped = Boolean(form.website.value);
        form.reset();
        if (!trapped && !joinedDay()) try { localStorage.setItem(JOINED, new Date().toISOString()); } catch {}
        show(data.message || "You're on the list! We'll email you as we build her.", true, true);
      } else {
        show(data.error || 'Something went wrong. Please try again in a bit.', false, true);
        if (res.status === 400) {
          reject();
          email.focus();
        }
      }
    } catch {
      show('Something went wrong. Please try again in a bit.', false, true);
    } finally {
      button.disabled = false;
    }
  });
}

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
const jump = (e, link) => {
  if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
  e.preventDefault();
  const target = document.querySelector(link.hash);
  const spot = (target.matches('h1, h2, h3, input') ? target : target.querySelector('h1, h2, h3')) ?? target;
  if (!spot.matches('input')) spot.tabIndex = -1;
  spot.focus({ preventScroll: true });
  target.scrollIntoView();
  history.pushState(null, '', link.hash);
};

const capsule = document.querySelector('.nokia-note');
const onPhone = () => getComputedStyle(capsule).display === 'none';
const clearNote = (slot) => {
  slot.textContent = '';
  slot.removeAttribute('data-state');
  release(slot);
};
matchMedia('(min-width:80rem),(min-width:64rem) and (min-height:48.01rem)').addEventListener?.('change', (e) => {
  const slot = document.getElementById('note-hero');
  if (e.matches && slot.dataset.state === 'capsule') clearNote(slot);
  if (!e.matches) {
    capsule.toggleAttribute('data-open', false);
    nokia.setAttribute('aria-pressed', 'false');
  }
});
const slotNote = (who, text) => {
  const slot = document.getElementById('note-hero');
  if (slot.dataset.state && slot.dataset.state !== 'capsule') return;
  if (slot.dataset.from === who && slot.dataset.state === 'capsule') {
    clearNote(slot);
    return;
  }
  slot.textContent = text;
  slot.dataset.state = 'capsule';
  slot.dataset.from = who;
  slot.scrollIntoView({ block: 'nearest' });
  nokia.setAttribute('aria-pressed', String(who === 'nokia'));
  mountain.setAttribute('aria-pressed', String(who === 'matter'));
};
nokia.addEventListener('click', () => {
  const day = joinedDay();
  capsule.textContent = !day
    ? "Join the list and I'll keep the day you joined."
    : `You joined on ${day.getDate()} ${'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ')[day.getMonth()]} ${day.getFullYear()}`;
  if (onPhone()) slotNote('nokia', capsule.textContent);
  else nokia.setAttribute('aria-pressed', String(capsule.toggleAttribute('data-open')));
});

const keep = (v, lo, hi) => Math.min(Math.max(v, lo), hi);

const offset = (win) => [parseFloat(win.style.getPropertyValue('--dx')) || 0, parseFloat(win.style.getPropertyValue('--dy')) || 0];
const room = (lo, hi) => [Math.min(0, lo), Math.max(0, hi)];
const place = (win, [dx0, dy0], [ddx, ddy], box, desk, clear = () => true) => {
  const [left, right] = room(-box.left, document.documentElement.clientWidth - box.right);
  const [up, down] = room(desk.top - box.top, desk.bottom - box.bottom);
  const dx = keep(dx0 + ddx, dx0 + left, dx0 + right);
  const dy = keep(dy0 + ddy, dy0 + up, dy0 + down);
  const [cx, cy] = offset(win);
  const spot = [[dx, dy], [dx, cy], [cx, dy]].find(([x, y]) => clear(box, x - dx0, y - dy0));
  if (!spot) return;
  win.style.setProperty('--dx', `${spot[0]}px`);
  win.style.setProperty('--dy', `${spot[1]}px`);
};

const point = (e) => (bend && !redirected.has(e) ? drawnAt(e.clientX, e.clientY) : [e.clientX, e.clientY]);

const drag = (win, clear) => {
  win.addEventListener('pointerdown', (down) => {
    if (down.button !== 0) return;
    const from = offset(win);
    const box = win.getBoundingClientRect();
    const desk = win.closest('.hero').getBoundingClientRect();
    const start = point(down);
    win.setPointerCapture(down.pointerId);
    win.classList.add('lifted');
    win.moved = false;
    const move = (e) => {
      const [x, y] = point(e);
      win.moved ||= Math.hypot(x - start[0], y - start[1]) > 4;
      place(win, from, [x - start[0], y - start[1]], box, desk, clear);
    };
    const end = () => {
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
const OWNED = { ringing: ['wake', 'flash', 'shake', 'beep', 'bubble-pop', 'hush'] };
const pulse = (el, name, keyframes = OWNED[name]) => {
  const running = finite(el, keyframes);
  if (running.length) return running.forEach((a) => { a.currentTime = 0; });
  if (el.classList.contains(name)) return;
  el.classList.add(name);
  Promise.allSettled(finite(el).map((a) => a.finished)).then(() => el.classList.remove(name));
};
addEventListener('click', (e) => {
  if (!menu.hidden && !e.target.closest('.start, .start-menu')) open(false);
  const toy = e.target.closest('.prop, .nokia, .mountain');
  if (toy && !toy.moved) pulse(toy, 'hop', 'hop');
  if (toy) toy.moved = false;
  const px = e.target.closest('.belfy-px');
  if (px) pulse(px, 'squish', 'squish');
  const link = e.target.closest('a[href^="#"]');
  if (link) jump(e, link);
});

const sticker = document.querySelector('.word-note');
const plant = () => {
  sticker.hidden = false;
  mountain.classList.add('planted');
  mountain.setAttribute('aria-pressed', true);
};
let typed = '';
addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && !menu.hidden) open(false, true);
  if (e.key.length !== 1 || e.ctrlKey || e.metaKey || e.altKey || e.target.closest?.('input, textarea')) return;
  typed = (typed + e.key.toLowerCase()).slice(-10);
  if (typed === 'matterhorn') plant();
});
const TEXT = '.hero-copy > *, .stage, .nokia, .nokia-note, .word-note';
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
    place(piece, offset(piece), STEPS[e.key], piece.getBoundingClientRect(), piece.closest('.hero').getBoundingClientRect(), emptyDesk);
  });
};
movable(mountain);
document.querySelectorAll('svg.float').forEach(movable);
mountain.addEventListener('click', (e) => {
  const dragged = mountain.moved && e.detail !== 0;
  if (dragged) return;
  if (!onPhone()) return plant();
  mountain.classList.add('planted');
  slotNote('matter', sticker.querySelector('span').textContent);
});
mountain.addEventListener('pointerup', () => {
  if (mountain.moved) pulse(mountain, 'dropped');
});
sticker.addEventListener('click', (e) => { if (e.target.closest('button')) sticker.hidden = true; });

const bubble = document.querySelector('.win-logo');
const mood = document.querySelector('.mood');
const flags = { hover: false, down: false };
let model = null;
let pout = false;
let held = 0;
let awake = false;
let wake = () => {};
const feel = () => {
  const word = awake ? 'awake' : flags.down && (pout || !model) ? 'worried' : flags.hover || flags.down ? 'curious' : 'happy';
  mood.textContent = word;
  bubble.dataset.mood = word;
};
const mark = (name, on) => {
  awake = false;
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
const pressing = (e) => e.key === 'Enter' || e.key === ' ';
const tell = (name) => bubble.dispatchEvent(new CustomEvent(name, { bubbles: true }));
bubble.addEventListener('pointerenter', () => mark('hover', true));
bubble.addEventListener('pointerleave', calm);
bubble.addEventListener('pointerdown', (e) => { if (e.button === 0) mark('down', true); });
for (const type of ['pointerup', 'pointercancel']) bubble.addEventListener(type, () => mark('down', false));
bubble.addEventListener('focus', () => mark('hover', true));
bubble.addEventListener('blur', calm);
bubble.addEventListener('keydown', (e) => {
  if (!pressing(e)) return;
  if (e.repeat) e.preventDefault();
  else {
    mark('down', true);
    tell('belfy-press');
  }
});
bubble.addEventListener('keyup', (e) => {
  if (!pressing(e)) return;
  mark('down', false);
  tell('belfy-let-go');
});
bubble.addEventListener('click', () => pulse(bubble, 'poked', 'poke'));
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
let near = false;
addEventListener('pointermove', (e) => {
  const box = bubble.getBoundingClientRect();
  const reach = Math.hypot(e.clientX - box.left - box.width / 2, e.clientY - box.top - box.height / 2);
  if (!near && reach < box.width * 0.75) {
    near = true;
    globalThis.belfySound?.hum();
  } else if (near && reach > box.width * 0.95) near = false;
});

for (const spot of document.querySelectorAll('.spot')) {
  spot.addEventListener('click', () => {
    if (spot.dataset.reveal) {
      const piece = document.getElementById(spot.dataset.reveal);
      piece.hidden = !piece.hidden;
      spot.setAttribute('aria-pressed', !piece.hidden);
    }
    if (spot.dataset.pulse) pulse(spot.parentElement, spot.dataset.pulse);
  });
}

const page = document.documentElement;
const lay = (stick, x, y) => {
  const box = stick.getBoundingClientRect();
  const art = stick.querySelector('canvas')?.getBoundingClientRect() ?? box;
  const cx = keep(x, box.width / 2 + box.left - art.left, page.clientWidth - box.width / 2 - (art.left + art.width - box.left - box.width));
  const cy = keep(y, box.height / 2 + box.top - art.top, page.scrollHeight - box.height / 2 - (art.top + art.height - box.top - box.height));
  stick.style.inset = `${cy - stick.offsetHeight / 2}px auto auto ${cx - stick.offsetWidth / 2}px`;
};
const centre = (stick) => {
  const box = stick.getBoundingClientRect();
  return [box.left + box.width / 2 + scrollX, box.top + box.height / 2 + scrollY];
};
const PROTECT = '.win-founder, div.letter, .byline, h1, h2, h3, .lede, input, .glossy, .tile-copy p, .privacy, .nokia, .mountain';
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
  const box = (stick.querySelector('canvas') ?? stick).getBoundingClientRect();
  const hit = [...document.querySelectorAll(PROTECT)].filter((el) => el.offsetWidth).map(layoutBox).filter((t) => box.right > t.left && box.left < t.right && box.bottom > t.top && box.top < t.bottom).sort((a, b) => b.width * b.height - a.width * a.height)[0];
  return [box, hit];
};
const awayFromText = (stick) => {
  for (let pass = 0; pass < 12; pass++) {
    const [box, hit] = hitOf(stick);
    if (!hit) return;
    const [x, y] = centre(stick);
    const inside = ([dx, dy]) => box.left + dx >= 0 && box.right + dx <= page.clientWidth && box.top + scrollY + dy >= 0 && box.bottom + scrollY + dy <= page.scrollHeight;
    const ways = [[-(box.right - hit.left), 0], [hit.right - box.left, 0], [0, -(box.bottom - hit.top)], [0, hit.bottom - box.top]].sort((a, b) => Math.abs(a[0] + a[1]) - Math.abs(b[0] + b[1]));
    const push = ways.find(inside) ?? ways[0];
    lay(stick, x + push[0], y + push[1]);
  }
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
    globalThis.belfySound?.carry();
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
      globalThis.belfySound?.retape();
    }
    hold = null;
  };
  stick.addEventListener('pointerdown', (down) => {
    if (down.button || hold) return;
    stick.setPointerCapture(down.pointerId);
    hold = { id: down.pointerId, at: down, start: point(down), drag: null };
  });
  stick.addEventListener('pointermove', (e) => {
    if (!hold || e.pointerId !== hold.id) return;
    hold.at = e;
    const [x, y] = point(e);
    if (hold.drag) lay(stick, e.clientX + scrollX - hold.drag[0], e.clientY + scrollY - hold.drag[1]);
    else if (Math.hypot(x - hold.start[0], y - hold.start[1]) >= 8 && (e.pointerType !== 'touch' || Math.abs(x - hold.start[0]) >= Math.abs(y - hold.start[1]))) {
      if (!rig || ripped) lift(e);
      else if (!hold.tugged) {
        hold.tugged = true;
        rig.side.value = x < hold.start[0] ? -1 : 1;
        globalThis.belfySound?.tug(rig.side.value);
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
addEventListener('resize', () => {
  for (const stick of document.querySelectorAll('.stick[popover], canvas.scrap')) lay(stick, ...centre(stick));
});

let bend = null;
if (matchMedia('(prefers-reduced-motion: no-preference)').matches && globalThis.CSS?.supports('backdrop-filter', 'url(#barrel)')) {
  const glass = document.querySelector('.crt');
  const map = document.querySelector('#barrel feImage');
  const shift = document.querySelector('#barrel feDisplacementMap');
  new ResizeObserver(() => {
    const { width, height } = glass.getBoundingClientRect();
    const scale = Math.round(Math.min(48, 18 + Math.max(0, width - 375) * 30 / 1065));
    map.setAttribute('width', width);
    map.setAttribute('height', height);
    shift.setAttribute('scale', scale);
    bend = { width, height, scale };
    page.classList.add('warp');
  }).observe(glass);
}
const drawnAt = (x, y) => {
  const nx = x / bend.width * 2 - 1;
  const ny = y / bend.height * 2 - 1;
  const t = Math.max(0, (Math.hypot(nx, ny) / Math.SQRT2 - 0.62) / 0.38);
  const grow = t * t * (3 - 2 * t) * bend.scale / 2;
  return [x - nx * grow, y - ny * grow];
};
const redirected = new WeakSet();
let pressed = null;
let pressedBox = null;
for (const type of ['pointercancel', 'keydown', 'contextmenu']) document.addEventListener(type, () => { pressed = null; }, true);
for (const type of ['pointerdown', 'pointerup', 'click']) {
  document.addEventListener(type, (e) => {
    const skip = !bend || e.button || redirected.has(e) || (type === 'click' && (!e.pointerType || (e.detail === 0 && !pressed)));
    if (skip) {
      if (type === 'click' && !redirected.has(e)) pressed = null;
      return;
    }
    const [x, y] = drawnAt(e.clientX, e.clientY);
    const under = document.elementFromPoint(x, y);
    const inside = pressedBox && x >= pressedBox.left && x <= pressedBox.right && y >= pressedBox.top && y <= pressedBox.bottom;
    let shared = under;
    while (type === 'click' && pressed && shared && !shared.contains?.(pressed)) shared = shared.parentElement;
    const slides = pressed?.closest?.('button, a, input, textarea, select, summary, [role=button]') && !pressed.closest('.nokia, .mountain, .float, .stick, canvas');
    const keep = pressed && (!slides || inside);
    const there = type === 'pointerdown' || !pressed ? under : keep ? pressed : shared;
    if (type === 'pointerdown') {
      pressed = there ?? null;
      pressedBox = there?.getBoundingClientRect();
    }
    else if (type === 'click') pressed = null;
    if (!there || there === e.target) return;
    e.preventDefault();
    e.stopPropagation();
    const copy = new e.constructor(type, { bubbles: true, cancelable: true, composed: true, clientX: x, clientY: y, detail: e.detail, button: e.button, buttons: e.buttons, pointerId: e.pointerId, pointerType: e.pointerType, isPrimary: e.isPrimary, shiftKey: e.shiftKey, ctrlKey: e.ctrlKey, altKey: e.altKey, metaKey: e.metaKey });
    redirected.add(copy);
    if (type === 'pointerdown') (there.closest?.('button, a, input, textarea, select') ?? there).focus?.();
    there.dispatchEvent(copy);
  }, true);
}
const seal = bubble.querySelector('.logo-body > svg');
if (matchMedia('(prefers-reduced-motion: no-preference)').matches) {
  page.classList.add('js-reveal');
  const seen = new IntersectionObserver((entries) => {
    for (const entry of entries) {
      for (const el of entry.target.querySelectorAll('.reveal')) el.classList.toggle('in', entry.intersectionRatio >= 0.03);
    }
  }, { rootMargin: '0px 0px -10% 0px', threshold: [0, 0.03] });
  new Set([...document.querySelectorAll('.reveal')].map((el) => el.parentElement)).forEach((holder) => seen.observe(holder));
  const pieces = new Map();
  const shown = new Set();
  const resting = new Set();
  const rest = (canvas) => pieces.get(canvas)?.[shown.has(canvas) && !document.hidden && !resting.has(canvas) ? 'play' : 'pause']();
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
    for (const type of ['pointerenter', 'pointermove', 'pointerdown']) {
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
            const width = Math.round(canvas.offsetWidth * devicePixelRatio);
            const height = Math.round(canvas.offsetHeight * devicePixelRatio);
            if (canvas.width === width && canvas.height === height) return;
            canvas.width = width;
            canvas.height = height;
            piece.resizeToCanvas();
          };
          canvas.hidden = false;
          pieces.set(canvas, piece);
          watching.observe(canvas);
          ready?.(piece, canvas, idle(canvas, piece, wakers));
          fit();
          new ResizeObserver(fit).observe(canvas);
        },
      });
    } catch {
      canvas.remove();
    }
    return piece;
  };
  const retire = (piece, canvas) => {
    piece.cleanup();
    pieces.delete(canvas);
    watching.unobserve(canvas);
    shown.delete(canvas);
    canvas.remove();
  };
  const riv = (url, use, fail = () => {}) => fetch(url).then((res) => res.ok && res.arrayBuffer()).then((buffer) => (buffer ? use(buffer) : fail()), fail);
  const reveal = () => {
    page.classList.remove('booting');
    decor();
  };
  const bootTime = (name) => parseFloat(getComputedStyle(page).getPropertyValue(name));
  const dark = () => page.classList.contains('booting') && getComputedStyle(document.body).visibility === 'hidden' && bootTime('--boot-cap') - (document.body.getAnimations().find((a) => a.animationName === 'unhide')?.currentTime ?? 0) >= bootTime('--boot-need');
  for (const type of ['pointerdown', 'keydown', 'wheel', 'touchstart']) addEventListener(type, reveal, { once: true, passive: true });
  let started = false;
  const decor = () => {
    if (started) return;
    started = true;
    if (matchMedia('(min-width: 80rem)').matches) {
      riv('rive/desk.riv', (buffer) => {
        for (const svg of document.querySelectorAll('svg.toy')) {
          const scale = svg.width.baseVal.value / (svg.viewBox.baseVal.width * 4);
          const pad = 20 * scale;
          const name = svg.classList[1].slice(4).replace(/^./, (c) => c.toUpperCase());
          const canvas = document.createElement('canvas');
          canvas.className = svg.getAttribute('class');
          canvas.style.cssText = svg.getAttribute('style') ?? '';
          canvas.style.width = `${svg.width.baseVal.value + pad * 2}px`;
          canvas.style.height = `${svg.height.baseVal.value + pad * 2}px`;
          canvas.style.margin = `${-pad}px`;
          play(svg, canvas, { buffer, artboard: name, stateMachine: name }, (toy) => {
            svg.classList.add('rive-on');
            movable(canvas);
            for (const name of ['role', 'tabindex', 'aria-label']) canvas.setAttribute(name, svg.getAttribute(name));
            canvas.removeAttribute('aria-hidden');
            const held = toy.viewModelInstance.boolean('held');
            const spin = toy.viewModelInstance.number('spin');
            canvas.addEventListener('pointerdown', (down) => {
              if (down.button || held.value) return;
              held.value = true;
              const end = (up) => {
                if (up.pointerId !== down.pointerId) return;
                held.value = false;
                if (spin) spin.value = point(up)[0] < point(down)[0] ? -1 : 1;
                for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) canvas.removeEventListener(type, end);
              };
              for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) canvas.addEventListener(type, end);
            });
          });
        }
      });
    }

    const scraps = [];
    riv('rive/clippings.riv', (buffer) => {
      for (const [clip, arm] of clips) {
        const stick = clip.parentElement;
        const name = clip.getAttribute('src').slice(9, -4).replace(/(^|-)./g, (m) => m.slice(-1).toUpperCase());
        const canvas = document.createElement('canvas');
        play(clip, canvas, { buffer, artboard: name, stateMachine: 'Clipping' }, (piece) => {
          const { maxX: w, maxY: h } = piece.bounds;
          Object.assign(canvas.style, {
            width: `${(w / 332) * 100}%`,
            aspectRatio: `${w} / ${h}`,
            translate: `${((-(w - 332) / 2) / w) * 100}% ${(-70 / h) * 100}%`,
          });
          stick.classList.add('rive-on');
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
            globalThis.belfySound?.rip();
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
          svg.classList.add('rive-on');
        });
      }
    });
  };
  const startRive = () => {
    if (typeof OffscreenCanvas === 'function' && !new OffscreenCanvas(1, 1).getContext('webgl2')) return reveal();
    const player = document.createElement('script');
    player.src = 'vendor/rive/rive.js';
    player.onerror = reveal;
    player.onload = () => {
      rive.RuntimeLoader.setWasmUrl('vendor/rive/rive.wasm');
      rive.RuntimeLoader.setWasmFallbackUrl(null);
      riv('rive/crt.riv', (buffer) => {
        if (!dark()) return reveal();
        const glass = document.createElement('canvas');
        glass.className = 'crt-boot';
        if (!play(document.body.lastElementChild, glass, { buffer, artboard: 'PowerOn', stateMachine: 'PowerOn', layout: new rive.Layout({ fit: rive.Fit.Fill }), onLoadError: reveal }, (piece) => {
          if (!dark()) return reveal(), retire(piece, glass);
          const probe = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
          let shown = false;
          piece.on(rive.EventType.Advance, () => {
            if (shown) return;
            probe.clearRect(0, 0, 1, 1);
            probe.drawImage(glass, 0, 0, 1, 1);
            if (probe.getImageData(0, 0, 1, 1).data[3]) shown = true, reveal();
          });
          piece.viewModelInstance.trigger('done').on(() => Promise.resolve().then(() => retire(piece, glass)));
        }, [])) reveal();
      }, reveal);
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
        addEventListener('pointermove', (e) => {
          const box = bubble.getBoundingClientRect();
          const sx = Math.tanh((e.clientX - box.left - box.width * 0.37) / 250) * 4;
          const sy = Math.tanh((e.clientY - box.top - box.height * 0.65) / 250) * 3;
          aim[0] = sx * Math.cos(turn) + sy * Math.sin(turn);
          aim[1] = sy * Math.cos(turn) - sx * Math.sin(turn);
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
