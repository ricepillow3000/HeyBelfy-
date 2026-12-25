{
  const button = document.querySelector('.button-main');
  const note = document.querySelector('.form-note');
  const oops = (text) => {
    note.textContent = text;
    note.dataset.state = 'error';
    button.disabled = false;
  };
  button.addEventListener('click', async () => {
    button.disabled = true;
    try {
      const res = await fetch('/api/confirm', {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ token: location.hash.slice(1) }),
      });
      if (res.ok) location.replace('/?joined=1');
      else oops((await res.json()).error);
    } catch {
      oops("Hmm, that didn't go through. Try again in a minute? It's fine to press it twice.");
    }
  });
  button.hidden = false;
}
