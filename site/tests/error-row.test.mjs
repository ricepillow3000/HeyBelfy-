import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html } from './source.mjs';

test('the email error row sits right under the pills and above the privacy line, in both forms, so it is never pushed under the taskbar on a short laptop', () => {
  for (const form of html.match(/<form class="waitlist"[\s\S]*?<\/form>/g)) {
    assert.ok(form.indexOf('class="form-note"') > form.indexOf('class="join-row"'), 'after the pills');
    assert.ok(form.indexOf('class="form-note"') < form.indexOf('class="privacy"'), 'before the privacy line');
  }
});

