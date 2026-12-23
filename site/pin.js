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
