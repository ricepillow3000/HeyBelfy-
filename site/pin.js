{
  const coarse = matchMedia('(hover: none) and (pointer: coarse)');
  const CUTS = ['ge30.01', 'ge35', 'ge44', 'ge47.01', 'ge48.01', 'ge52', 'ge58', 'gt43.99', 'gt46', 'gt47', 'gt48', 'gt49', 'gt60'];
  const root = document.documentElement;
  let pinned = [0, 0];
  const pin = () => {
    const { clientWidth: w, clientHeight: h } = root;
    if (!coarse.matches || w !== pinned[0]) pinned = [w, h];
    root.style.setProperty('--vh', `${pinned[1]}px`);
    root.dataset.h = CUTS.filter((c) => (c.startsWith('ge') ? pinned[1] >= parseFloat(c.slice(2)) * 16 : pinned[1] > parseFloat(c.slice(2)) * 16)).join(' ');
  };
  pin();
  addEventListener('resize', pin);
}
