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

for (const win of document.querySelectorAll('.float')) {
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
}

const hero = document.querySelector('.win-logo');
const heroLogo = hero.querySelector('.logo-body > svg');
if (matchMedia('(prefers-reduced-motion: no-preference)').matches) {
  const startBelfy = () => {
    const player = document.createElement('script');
    player.src = 'vendor/rive/rive.js';
    player.onload = () => {
      rive.RuntimeLoader.setWasmUrl('vendor/rive/rive.wasm');
      rive.RuntimeLoader.setWasmFallbackUrl(null);
      const canvas = document.createElement('canvas');
      canvas.hidden = true;
      canvas.setAttribute('aria-hidden', 'true');
      heroLogo.after(canvas);
      const belfy = new rive.Rive({
        src: 'rive/belfy.riv',
        canvas,
        autoplay: true,
        autoBind: true,
        isTouchScrollEnabled: true,
        stateMachine: 'Belfy',
        onLoad: () => {
          canvas.hidden = false;
          hero.classList.add('rive-on');
          belfy.resizeDrawingSurfaceToCanvas();
          new ResizeObserver(() => belfy.resizeDrawingSurfaceToCanvas()).observe(canvas);
        },
      });
    };
    document.head.append(player);
  };
  if (document.readyState === 'complete') startBelfy();
  else addEventListener('load', startBelfy);
}
