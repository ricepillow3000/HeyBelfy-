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
