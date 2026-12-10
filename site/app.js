const form = document.querySelector('#waitlist-form');
const note = document.querySelector('#form-note');
const button = form.querySelector('button');

const show = (text, ok) => {
  note.textContent = text;
  note.dataset.state = ok ? 'ok' : 'error';
};

const params = new URLSearchParams(location.search);
if (params.get('joined') === '1') {
  show("You're on the list! We'll email you as we build her.", true);
}
if (params.get('error') === 'email') {
  show('That email does not look right. Can you check it and try again?', false);
}

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  button.disabled = true;
  note.textContent = 'Saving your spot on the list...';
  note.dataset.state = 'busy';
  try {
    const res = await fetch(form.action, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify(Object.fromEntries(new FormData(form))),
    });
    const data = await res.json();
    if (res.ok) {
      form.reset();
      show(data.message, true);
    } else {
      show(data.error, false);
    }
  } catch {
    show('Something went wrong. Please try again in a bit.', false);
  } finally {
    button.disabled = false;
  }
});

const keep = (v, lo, hi) => Math.min(Math.max(v, lo), hi);

const drag = (win) => {
  const handle = win.querySelector('.window-bar') || win;
  handle.addEventListener('pointerdown', (down) => {
    if (down.pointerType !== 'mouse' || down.button !== 0 || getComputedStyle(win).position !== 'absolute') return;
    const dx0 = parseFloat(win.style.getPropertyValue('--dx')) || 0;
    const dy0 = parseFloat(win.style.getPropertyValue('--dy')) || 0;
    const box = win.getBoundingClientRect();
    const desk = win.closest('.desk').getBoundingClientRect();
    handle.setPointerCapture(down.pointerId);
    win.classList.add('lifted');
    const move = (e) => {
      const dx = keep(dx0 + e.clientX - down.clientX, dx0 - box.left, dx0 + document.documentElement.clientWidth - box.right);
      const dy = keep(dy0 + e.clientY - down.clientY, dy0 + desk.top - box.top, dy0 + desk.bottom - box.bottom);
      win.style.setProperty('--dx', `${dx}px`);
      win.style.setProperty('--dy', `${dy}px`);
    };
    const end = () => {
      win.classList.remove('lifted');
      handle.removeEventListener('pointermove', move);
      handle.removeEventListener('pointerup', end);
      handle.removeEventListener('pointercancel', end);
      handle.removeEventListener('lostpointercapture', end);
    };
    handle.addEventListener('pointermove', move);
    handle.addEventListener('pointerup', end);
    handle.addEventListener('pointercancel', end);
    handle.addEventListener('lostpointercapture', end);
  });
};
document.querySelectorAll('.float').forEach(drag);

const page = document.documentElement;
const centre = (stick) => {
  const box = stick.getBoundingClientRect();
  return [box.left + box.width / 2 + scrollX, box.top + box.height / 2 + scrollY];
};
const settle = (stick, x, y) => {
  const box = stick.getBoundingClientRect();
  const art = stick.querySelector('canvas')?.getBoundingClientRect() ?? box;
  const cx = keep(x, box.width / 2 + box.left - art.left, page.clientWidth - box.width / 2 - (art.left + art.width - box.left - box.width));
  const cy = keep(y, box.height / 2 + box.top - art.top, page.scrollHeight - box.height / 2 - (art.top + art.height - box.top - box.height));
  stick.style.inset = `${cy - stick.offsetHeight / 2}px auto auto ${cx - stick.offsetWidth / 2}px`;
};
addEventListener('resize', () => {
  for (const stick of document.querySelectorAll('.stick[popover], canvas.scrap')) settle(stick, ...centre(stick));
});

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
    settle(stick, x, y);
    stick.classList.add('lifted');
    if (rig) rig.carried.value = true;
    globalThis.belfySound?.carry();
  };
  const end = (e) => {
    if (!hold || e.pointerId !== hold.id) return;
    if (hold.drag) {
      stick.classList.remove('lifted');
      ripped = false;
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
    hold = { id: down.pointerId, x: down.clientX, y: down.clientY, at: down, drag: null };
  });
  stick.addEventListener('pointermove', (e) => {
    if (!hold || e.pointerId !== hold.id) return;
    hold.at = e;
    if (hold.drag) settle(stick, e.clientX + scrollX - hold.drag[0], e.clientY + scrollY - hold.drag[1]);
    else if (Math.hypot(e.clientX - hold.x, e.clientY - hold.y) >= 8 && (e.pointerType !== 'touch' || Math.abs(e.clientX - hold.x) >= Math.abs(e.clientY - hold.y))) {
      if (!rig || ripped) lift(e);
      else if (!hold.tugged) {
        hold.tugged = true;
        rig.side.value = e.clientX < hold.x ? -1 : 1;
        globalThis.belfySound?.tug(rig.side.value);
        rig.tug.trigger();
      }
    }
  });
  for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) stick.addEventListener(type, end);
  stick.addEventListener('contextmenu', (e) => e.preventDefault());
  return (next) => {
    rig = next;
    return () => {
      ripped = true;
      if (hold && !hold.drag) lift(hold.at);
    };
  };
};
const clips = [...document.querySelectorAll('img.clip')].map((clip) => [clip, grab(clip.parentElement)]);

const hero = document.querySelector('.win-logo');
const heroLogo = hero.querySelector('.logo-body > svg');
if (matchMedia('(prefers-reduced-motion: no-preference)').matches) {
  const play = (anchor, canvas, options, ready) => {
    canvas.hidden = true;
    canvas.setAttribute('aria-hidden', 'true');
    anchor.after(canvas);
    const piece = new rive.Rive({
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
        ready?.(piece);
        fit();
        new ResizeObserver(fit).observe(canvas);
      },
    });
    return piece;
  };
  const riv = (url, use) => fetch(url).then((res) => res.ok && res.arrayBuffer()).then((buffer) => buffer && use(buffer), () => {});
  const startRive = () => {
    const player = document.createElement('script');
    player.src = 'vendor/rive/rive.js';
    player.onload = () => {
      rive.RuntimeLoader.setWasmUrl('vendor/rive/rive.wasm');
      rive.RuntimeLoader.setWasmFallbackUrl(null);
      play(heroLogo, document.createElement('canvas'), { src: 'rive/belfy.riv', stateMachine: 'Belfy' }, () => hero.classList.add('rive-on'));
      if (matchMedia('(min-width: 80rem)').matches) {
        riv('rive/desk.riv', (buffer) => {
          for (const svg of document.querySelectorAll('svg.toy')) {
            const scale = svg.width.baseVal.value / (svg.viewBox.baseVal.width * 4);
            const pad = 20 * scale;
            const name = svg.classList[1].slice(4).replace(/^./, (c) => c.toUpperCase());
            const canvas = document.createElement('canvas');
            canvas.className = svg.getAttribute('class');
            canvas.style.cssText = svg.getAttribute('style');
            canvas.style.width = `${svg.width.baseVal.value + pad * 2}px`;
            canvas.style.height = `${svg.height.baseVal.value + pad * 2}px`;
            canvas.style.margin = `${-pad}px`;
            play(svg, canvas, { buffer, artboard: name, stateMachine: name }, (toy) => {
              svg.classList.add('rive-on');
              drag(canvas);
              const held = toy.viewModelInstance.boolean('held');
              const spin = toy.viewModelInstance.number('spin');
              canvas.addEventListener('pointerdown', (down) => {
                if (down.button || held.value) return;
                held.value = true;
                const end = (up) => {
                  if (up.pointerId !== down.pointerId) return;
                  held.value = false;
                  if (spin) spin.value = up.clientX < down.clientX ? -1 : 1;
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
          });
        }
      });

      const water = document.querySelector('.ocean');
      riv('rive/sea.riv', (buffer) => {
        const wake = (canvas, piece, old) => {
          const poke = piece.viewModelInstance.trigger('poke');
          canvas.addEventListener('click', () => poke.trigger());
          old.classList.add('rive-on');
        };
        for (const svg of document.querySelectorAll('svg.px-seal')) {
          if (!svg.getClientRects().length) continue;
          const canvas = document.createElement('canvas');
          canvas.className = svg.getAttribute('class');
          canvas.style.cssText = svg.getAttribute('style');
          play(svg, canvas, { buffer, artboard: 'Seal', stateMachine: 'Seal' }, (seal) => {
            seal.viewModelInstance.number('blinkDelay').value = parseFloat(svg.style.getPropertyValue('--blink')) || 0;
            wake(canvas, seal, svg);
          });
        }
        const canvas = document.createElement('canvas');
        play(water.lastElementChild, canvas, { buffer, artboard: 'Ocean', stateMachine: 'Ocean' }, (ocean) => wake(canvas, ocean, water));
      });
    };
    document.head.append(player);
  };
  if (document.readyState === 'complete') startRive();
  else addEventListener('load', startRive);
}
