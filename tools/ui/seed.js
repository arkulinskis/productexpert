/* For screenshots of member pages: sign up a fresh account and add one item. Resolves to window.SEED.
   Extend it so every member page has something to show (the app's own main objects). */
(async function () {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  async function until(fn, what, ms) {
    const end = Date.now() + (ms || 30000);
    while (Date.now() < end) { try { const v = fn(); if (v) return v; } catch (e) {} await sleep(150); }
    throw new Error('timed out waiting for: ' + what);
  }
  const $ = (s) => document.querySelector(s), $$ = (s) => Array.from(document.querySelectorAll(s));
  function type(input, value) {
    input.focus(); input.value = value;
    input.dispatchEvent(new Event('input', { bubbles: true })); input.dispatchEvent(new Event('change', { bubbles: true }));
  }
  try {
    if (location.hash !== '#auth/signup') window.UI_READY = false;
    location.hash = '#auth/signup';
    await until(() => window.UI_READY && $$('.au-card input').length >= 3, 'sign-up');
    const inputs = $$('.au-card input[type=text], .au-card input[type=email], .au-card input[type=password]');
    type(inputs[0], 'Alexandria Montgomery-Okonkwo Vandersteenhuyzen'); type(inputs[1], 'shots' + Date.now() + '@example.com'); type(inputs[2], 'Hb-' + Math.random().toString(36).slice(2) + '-Kq7');
    const tick = $('.au-card input[type=checkbox]'); if (tick && !tick.checked) tick.click();
    $$('.anvil-role-btn-block button').find((b) => /Create account/.test(b.textContent)).click();
    await until(() => location.hash === '#home' && window.UI_READY, 'home', 60000);
    // worst-case data: a very long name (above), a plan, one module briefing read
    window.UI_READY = false; location.hash = '#plan';
    await until(() => window.UI_READY && $$('.pl-form .anvil-role-btn-primary button').length, 'plan page');
    $('.pl-form .anvil-role-btn-primary button').click();
    await until(() => $$('.pl-week').length >= 3, 'plan built', 30000);
    window.UI_READY = false; location.hash = '#module/core-toolkit';
    await until(() => window.UI_READY && $$('.md-steps .anvil-role-btn button').length, 'module');
    $('.md-steps .anvil-role-btn button').click();
    await sleep(2500);
    const button = (re, root) => Array.from((root || document).querySelectorAll('.anvil-role-btn button')).find((b) => re.test(b.textContent) && b.offsetParent);
    // a portfolio run with one quarter played
    window.UI_READY = false; location.hash = '#portfolio';
    await until(() => window.UI_READY && button(/^\s*Start\s*$/), 'the companies');
    button(/^\s*Start\s*$/).click();
    await until(() => /^#portfolio\/.+/.test(location.hash) && button(/Play quarter 1/), 'a new run');
    const run = location.hash;
    type($('.pf-why textarea'), 'Upkeep gets three more people, the marketplace waits until the first test is in.');
    button(/Play quarter 1/).click();
    await until(() => button(/Play quarter 2/), 'quarter 2');
    // a story
    window.UI_READY = false; location.hash = '#stories';
    await until(() => window.UI_READY && button(/Write a story/), 'the Story Bank');
    button(/Write a story/).click();
    await until(() => $('.sy-edit input[type=text]') && $('.sy-edit').offsetParent, 'the story editor');
    type($('.sy-edit input[type=text]'), 'The migration we stopped after nine months');
    const boxes = $$('.sy-edit textarea');
    type(boxes[0], 'Two teams had moved a third of the customers and support tickets had doubled.');
    type(boxes[1], 'I stopped it, moved six people back and told the board why on the same day.');
    type(boxes[2], 'Tickets fell from 900 to 410 a month and the second team shipped the billing change.');
    const theme = $('.sy-edit input[type=checkbox]'); if (theme) theme.click();
    button(/^\s*Save\s*$/).click();
    await until(() => $('.sy-main') && $('.sy-main').offsetParent && /migration we stopped/.test($('.sy-main').textContent), 'the story saved');
    // a written answer and a second reader's link
    window.UI_READY = false; location.hash = '#challenge/ch-core-toolkit';
    await until(() => window.UI_READY && $$('textarea').some((t) => t.offsetParent), 'a challenge');
    type($$('textarea').find((t) => t.offsetParent), 'I would show the team that points and features shipped say nothing about renewals, stop two of the five projects this week, and tell the board what we stopped and why.');
    button(/Submit and compare/i).click();
    await until(() => button(/Record my score/i), 'the criteria');
    $$('input[type=checkbox]').filter((c) => c.offsetParent).slice(0, 2).forEach((c) => c.click());
    button(/Record my score/i).click();
    await until(() => $('.ch-att'), 'the attempt');
    $('.ch-att').open = true; await sleep(200);
    button(/second reader/i, $('.ch-att')).click();
    await until(() => button(/Make the link/), 'the link dialog');
    button(/Make the link/).click();
    const link = await until(() => { const i = $('.rl-dlg input[type=text]'); return i && i.offsetParent && i.value; }, 'the link');
    button(/^\s*Done\s*$/).click();
    window.UI_READY = false; location.hash = '#home';
    await until(() => window.UI_READY && $('.hm-top h1'), 'home again');
    window.SEED = { home: '#home', run: run, second: '#' + link.split('#')[1] };
    return window.SEED;
  } catch (e) {
    return { error: String(e && e.message || e) };
  }
})();
