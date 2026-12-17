import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css } from './source.mjs';
import { blocks } from './source.mjs';
import { rulesIn } from './css.mjs';

test('the email error row sits right under the pills and above the privacy line, in both forms, so it is never pushed under the taskbar on a short laptop', () => {
  for (const form of html.match(/<form class="waitlist"[\s\S]*?<\/form>/g)) {
    assert.ok(form.indexOf('class="form-note"') > form.indexOf('class="join-row"'), 'after the pills');
    assert.ok(form.indexOf('class="form-note"') < form.indexOf('class="privacy"'), 'before the privacy line');
  }
});

test('on a short screen the hero tightens its top and its line gap so the pills and their error row end above the taskbar: 800 px tall laptops included', () => {
  const short = blocks(css, '@media (min-width:48rem){\n  :where(:root:not([data-h~="gt60"]))').join(' ');
  const rules = Object.fromEntries(rulesIn(short).map((r) => [r.sels.join(), r.decls]));
  assert.equal(rules['.hero'], undefined, 'the hero top is already 16px everywhere');
  assert.equal(rules[':where(:root:not([data-h~="gt60"])) .hero-copy .lede']['margin-bottom'], 'var(--s3)');
});
