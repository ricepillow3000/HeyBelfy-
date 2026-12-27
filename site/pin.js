const setMode = (mode) => {
  const bar = document.querySelector('meta[name=theme-color]');
  bar.dataset.light ??= bar.content;
  bar.content = bar.dataset[mode];
  document.documentElement.dataset.mode = mode;
  document.querySelector('.mode-switch')?.setAttribute('aria-label', mode === 'dark' ? 'light mode' : 'dark mode');
};
{
  const recall = () => {
    let saved = document.documentElement.dataset.mode;
    try { saved = localStorage.getItem('heybelfy-mode'); } catch {}
    setMode(saved === 'dark' ? 'dark' : 'light');
  };
  recall();
  addEventListener('storage', recall);
  addEventListener('pageshow', (e) => { if (e.persisted) recall(); });
}
{
  const root = document.documentElement;
  const coarse = matchMedia('(hover: none) and (pointer: coarse)');
  let width = 0;
  const pin = () => {
    const { clientWidth, clientHeight } = root;
    if (coarse.matches && clientWidth === width) return;
    width = clientWidth;
    root.style.setProperty('--vh', `${clientHeight}px`);
    root.dataset.phone = clientHeight >= 832 ? 'tall' : clientHeight > 752 ? 'mid' : 'short';
  };
  pin();
  addEventListener('resize', pin);
}
{
  const dots = () => document.documentElement.style.setProperty('--dot', `${Math.max(1, Math.floor(devicePixelRatio)) / devicePixelRatio}px`);
  dots();
  addEventListener('resize', dots);
}
