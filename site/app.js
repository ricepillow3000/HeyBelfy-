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

const drag = (win) => {
  const handle = win.querySelector('.window-bar') || win;
  handle.addEventListener('pointerdown', (down) => {
    if (down.pointerType !== 'mouse' || down.button !== 0 || getComputedStyle(win).position !== 'absolute') return;
    const dx0 = parseFloat(win.style.getPropertyValue('--dx')) || 0;
    const dy0 = parseFloat(win.style.getPropertyValue('--dy')) || 0;
    const box = win.getBoundingClientRect();
    const desk = win.closest('.desk').getBoundingClientRect();
    const keep = (v, lo, hi) => Math.min(Math.max(v, lo), hi);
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
      ...options,
      onLoad: () => {
        const fit = () => {
          canvas.width = Math.round(canvas.offsetWidth * devicePixelRatio);
          canvas.height = Math.round(canvas.offsetHeight * devicePixelRatio);
          piece.resizeToCanvas();
        };
        canvas.hidden = false;
        fit();
        new ResizeObserver(fit).observe(canvas);
        ready(piece);
      },
    });
  };
  const startRive = () => {
    const player = document.createElement('script');
    player.src = 'vendor/rive/rive.js';
    player.onload = () => {
      rive.RuntimeLoader.setWasmUrl('vendor/rive/rive.wasm');
      rive.RuntimeLoader.setWasmFallbackUrl(null);
      play(heroLogo, document.createElement('canvas'), { src: 'rive/belfy.riv', stateMachine: 'Belfy' }, () => hero.classList.add('rive-on'));
      if (matchMedia('(min-width: 80rem)').matches) {
        fetch('rive/desk.riv').then((res) => res.arrayBuffer()).then((buffer) => {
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
    };
    document.head.append(player);
  };
  if (document.readyState === 'complete') startRive();
  else addEventListener('load', startRive);
}
