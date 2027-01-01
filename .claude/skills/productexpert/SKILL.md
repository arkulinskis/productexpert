---
name: productexpert
description: Context, workflow and recipes for Product Expert (folder productexpert), the user's Anvil app built as native Anvil Forms (Python + HTML templates, a layout, custom components, RepeatingPanels). Product Expert is a free, senior-level Director of Product training and certification site (10 programs, 40 modules with worked examples, drills, labs, case files, exams, verifiable certificates, study plans). Load this before any feature request, bug fix, restyle, content change or deploy for this app.
---

# Product Expert: working on the app

**What it is:** free training + certification that gets product managers ready to be a Director of Product. The user's
brief (2026-11-08): "deep research", "senior focused, not just what is scrum: all basics should fit neatly into a module,
the rest as advanced as you can get it". So Foundations module 1 (`core-toolkit`) holds every basic with the senior
critique; the other 39 modules are director-level. Core loop per module: read a sourced briefing -> drill (recall cards +
"Director's call?" judgements, Leitner boxes) -> leadership challenge with a rubric -> module complete; a program's final
exam issues a `PXP-...` certificate; Foundations + 4 specialist certificates = Director of Product (track id "fellow",
code DIR). Around it: 5 in-browser labs, the Library (~130 resources), 29 case files, week-by-week study plans. The
engine was ported from AI Expert (aiexpert, itself from C-Suite Coach); content, look, hero, labs, cases and Library are new.

**Where it lives:**
- Folder `C:\Users\arkvi\Documents\CLAUDE\productexpert\` = the git clone of **github.com/arkulinskis/productexpert**,
  branch `master`. "git" layout: the folder *is* the Anvil app. Anvil pulls master; pushing is the deploy. Live: https://productexpert.yourupskill.com.
- Made from `C:\Users\arkvi\Documents\CLAUDE\APP_MAKER\template-forms` (native Anvil Forms, Nov 2026). Anvil's own agent
  skills describe the same model: `client-forms`, `data-models`, `server-code`, `client-modules`, `anvil-yaml`
  (github.com/anvil-works/anvil-agent-references; see APP_MAKER/ANVIL_NOTES.md, "Native Anvil Forms").
- **README.md** lists every feature. Keep it up to date.

**The look (live since December 2026):** Swiss / International Modernist. White, black #111111 and one red #E30613, Inter
Tight, 0 radius, no shadows, ruled lines instead of boxes, a real dark mode (#0E0E0E). No second accent colour. (The first
look, "Strategy Memo" in cobalt and saffron, is gone; ignore it in old notes.) The landing is pinned to the light palette
through `.lpc-root`. The landing's authored moment is the Portfolio in 3D; the roadmap vs outcome tree board
(Components/BetBoard) sits in the comparison section. Loader preset "page". Free for now. Facts must be source-checked (same rule as
Marguru and AI Expert). Claude assumes details and builds; Claude deploys. Mobile-first (390 px). Light and dark.

## Workflow for any change

1. `git pull --ff-only` (Anvil commits "Edited ..." when the user changes something in the IDE; read those commits).
2. Edit: a page's template and Python side by side (`client_code/Pages/X/form_template.html` + `__init__.py`).
3. `python tools/check.py` (no -I) -> **ALL CHECKS PASSED**: Anvil's validator (`anvil validate`, type-checks every
   template and Python file against Anvil's API), JS syntax, asset hashes (`tools/assets.py`), server tests.
   Needs the Anvil CLI once: `npm install -g @anvil-works/anvil-cli`.
4. `python -I tools/ui_test.py` (Docker Desktop running) -> **ALL UI TESTS PASSED**: the folder runs as-is in the
   open-source Anvil App Server (container `productexpert-dev`) and headless Chrome walks tools/ui/flow.js, phone.js
   (true 390 px, no sideways scroll), admin.js and a11y.js (axe-core WCAG 2.2 AA on every page, light + dark, plus
   keyboard checks). Client edits show on reload; server edits need `--restart`. `--only a11y.js` runs one script.
   `--shots DIR` = screenshots of every page, desktop + phone, light + dark, guest + member: Read them.
5. Commit only your files as arkulinskis with the Co-Authored-By line; `git push origin master`.
   New tables/columns: tell the user to accept the **Schema Mismatch** alert ("The schema of the source code is correct").

## Architecture

```
anvil.yaml                 startup: module `startup`; db_schema; services; head_html (fonts, Prepsto, theme assets with ?v=)
client_code/
  startup.py               get_me, Privacy & Terms kit, router.start()
  router.py                PAGES (who may open each page), NAV (main menu), _form (page -> Form), go/href/replace
  state.py                 me(), call() (expected {"ok": False} -> toast + None), toast(), store, set_attr, dates
  auth.py                  sign in / up / reset / Continue with Google / sign out
  legal.py                 Privacy & Terms (installed from APP_MAKER/legal-kit; don't edit here)
  Layouts/Shell            header + account menu + footer + phone tab bar; slot "content"; refresh(page)
  Pages/                   Landing, Auth, Home (EXAMPLE), Profile, Admin (overview, feedback, users, demo data)
  Components/              custom components (Initials = the example); wrap any JS engine here
  Items/                   RepeatingPanel item templates: NavLink, ItemCard (EXAMPLE), FeedbackRow, UserRow
  Dialogs/                 dialog Forms for alert(): AddItem (EXAMPLE)
server_code/               common.py (C.*), Accounts, Admin, DemoData, Feedback, ExampleItems (EXAMPLE), SchemaCheck
theme/assets/              app.css (tokens + pages + the role layer), icons.css (generated), app-kit.js, theme.css
                           (loading spinner), icon.svg + PNGs (tools/make_icons.py)
tools/                     check.py, assets.py, build_icons.py, make_icons.py, ui_test.py + ui/, live/drive.mjs, testing/
```

## How things are done here

- **Page** = `client_code/Pages/X/` with `<anvil-form layout="Product_Expert.Layouts.Shell"><anvil-block slot="content">`
  and `class X(XTemplate)` taking `args=()` (the URL parts after `#x/`). Register it in router.py: `PAGES`, `_form`,
  and `NAV` if it belongs in the menu (max 4). Add its address to tools/ui/phone.js and its journey to flow.js.
- **The layout is reused between pages** (open_form keeps the Shell when the layout matches): anything in the Shell
  that depends on the user or the page goes in `Shell.refresh(page)`.
- **Navigation** = plain `<a href="#page">`; in code `router.go("page", arg)`; build links with `router.href`.
- **Static copy** = plain HTML in the template. **Text that changes** = a `Label` (role for the look).
- **Actions** = Anvil `Button` + `@handle("name", "click")`, roles `["btn", "btn-primary", "ic-plus"]`. Button roles
  are aliases of `.ui-btn` in app.css: `btn-primary`, `btn-ghost`, `btn-danger` + `btn-solid`, `btn-sm`, `btn-lg`,
  `btn-icon`, `btn-block`. Icons: role `ic-<name>` on Buttons/Links, `<i class="ic ic-<name>">` in HTML
  (names in app-kit.js `UI.ICONS`; add one there and run tools/build_icons.py).
- **Inputs** = TextBox / TextArea / DropDown / CheckBox (styled by app.css through `.ui input`, `.ui textarea`).
  Read `.text` / `.selected_value` / `.checked`; `pressed_enter` for Enter.
- **Plain HTML that changes** = `anvil:name="x"`, then `self.x.visible`, `self.x.classes["on"] = ...`,
  `self.x.style[...]`; attributes with `state.set_attr(self.x, "href", ...)`. Native clicks:
  `anvil:on-dom:click="self.x_click"` + `def x_click(self, event)`.
- **Lists** = `RepeatingPanel` + an `Items/` Form; never build repeated HTML strings. Bind fields in the item template
  (`bind:text="self.item['title']"`). Grid/flex CSS goes on the panel's items container: `.anvil-role-<role> > div`.
  Item -> page: `self.parent.raise_event("x-something", ...)` + `panel.add_event_handler("x-something", ...)`.
  Role `contents` lets a panel's items join the surrounding grid.
- **Dialogs** = a Form in `Dialogs/`, `alert(Form(...), buttons=[], role="app-dialog")`; it closes itself with
  `self.raise_event("x-close-alert", value=...)`. Yes/no: `confirm(text, title=..., buttons=[("Cancel", False), ("Delete", True)])`.
- **Toasts** = `state.toast(msg, "ok" | "error")` (Anvil Notification with roles).
- **Server calls** = `state.call("fn", ...)` for normal flows (expected `{"ok": False, "error"}` -> toast, returns None);
  a page that shows a friendly state instead (not found, private) calls `anvil.server.call` and checks `ok` itself.
  Server functions: `@anvil.server.callable(require_user=True)`, `C.require_user()` / `C.require_admin()`, ownership
  checks, return plain dicts (`C.ok(...)` / `C.fail("...")`), never other people's emails. Tables are `client: none`.
- **JavaScript** only for engines Python is too slow for (canvas, SVG drawing, WebGL, audio, maps, PDF): put it in
  `theme/assets/<name>.js`, load it in head_html (then `python tools/assets.py`), wrap it in one Python module
  (`from anvil.js import window`) and/or a `Components/` custom component. Little Hero Books is the worked example.

- **Accessibility (WCAG 2.2 AA, the legal bar; 2026-11-04)**: tools/ui/a11y.js runs axe-core on every page (light +
  dark, guest + member) and fails on serious problems; add new pages to its PUBLIC/MEMBER lists. The rules:
  - Text colours reach 4.5:1 on every surface: check new tokens (`--c-faint`, `--c-accent` used as text, status
    colours on their `-soft` fills). Text on good/bad/warn fills is `var(--c-on-status)` (white light, ink dark).
  - Every field has a name: wrap it in `<label class="ui-field"><span>Caption</span>...</label>`, or
    `state.set_control_attr(box, "aria-label", "...")` when the caption isn't a label (set it AFTER `.items` on a
    DropDown: Anvil rebuilds the select). Name/email/phone/password get `autocomplete` (set_control_attr).
  - The page's title Label is a heading: `state.heading(label, 1)` (one per page; Labels render as divs).
  - Toggle buttons say they're on: `.ui-seg` buttons get aria-pressed from the "on" class automatically (app-kit.js);
    elsewhere `state.set_control_attr(btn, "aria-pressed", ...)`. Never `role="tablist"` without real tabs.
  - Messages that appear are read out: roles msg-error/msg-note get role alert/status automatically; other changing
    Labels: `state.live(label)`. Hidden text just for screen readers: Label role `sr`.
  - When a click redraws a RepeatingPanel, keep the keyboard's place: give the item's button a `data-key` and call
    `state.refocus(panel, key)` after the event (PlanPlate's Items/Chip). Buttons have no `.focus()`: `state.focus(btn)`.
  - Images: content images get real alt text (photos: their caption); decorative ones `alt=""`; a Button icon image
    is set to alt="" automatically. Hidden anti-spam fields: `tabindex=-1`, `autocomplete=off`.

- **Design kit (2026-11-05)**: `APP_MAKER/design/README.md` is the bar for every visual change (craft floor, the
  "AI-made" tells, motion rules, worst-case data). app.css carries its CSS between `design-kit:start/end` (easing and
  duration tokens, browser surfaces, text wrapping, press feedback, gentle reduced motion): every transition uses
  `--ease-*` / `--dur-*`, no `ease-in`, no `transition: all`, no eyebrow labels, no gradient text. Checks:
  `python -I APP_MAKER/tools/design_check.py productexpert` (source; check.py prints its summary) and tools/ui/design.js
  (rendered, desktop + phone, inside ui_test.py; add new pages to its PUBLIC/MEMBER). Deliberate exceptions:
  `design-ok: <rule>` comment on the line.

## App recipes

- **New Dawn features (2026-12-26)**: Portfolio (rules in client_code/pfmodel.py, shared by browser and server: change them
  only there, then run the hand-worked quarters in test_server.py; server Portfolio.py plays members' runs and never sends
  the hidden truth of an untested bet), Landscape component (px-nd.js; label buttons are the keyboard way in), Story Bank
  (storykit.py rules, Stories.py), Second Reader (SecondReader.py; get_second_read must never send the owner's marks, the
  model answer or an email), CasePages.py (/casebook, /case/<id>). CSS for all of it, and for Home, is px-nd.css.
- **Round 2 features (2026-12-27)**: rules live in small pure client modules that the server imports too (talkkit, budgetkit, levelkit, pastekit, wordcheck):
  change them there and run test_server.py, which works the budget sums out a second time. Pages: Room, Talk, Budget, Level, Decisions, Teardown, Review,
  Notes, Practice. CSS prefix `jb-` at the end of px-nd.css. A TextBox of type "number" gives an int in the browser (the mock doesn't show it).
- **More teardowns**: add dicts to content_teardowns.py, one per Monday, only from sources you have opened; the date decides what is shown. Neutral words.
- **Written reviews** (Reviews.py): settings in app_settings "review"; _reserve writes that row first, which is what stops two people taking the last place.
  No webhook: Stripe is asked whenever the page or the admin list is opened. Never show a case to anyone but its author and an admin.
- **Hiring manager notes**: real people only. Never write an example.
- **Answers after writing**: Curriculum.challenge_public sends no model answer or rubric. reveal_challenge / reveal_exam
  send them after an answer is handed in; reveal_exam stores that answer and it is the one that counts; an Interview Day
  round left empty gets none. Keep it so in anything new.
- **Names**: C.typed_name / C.holder_name only. Never build a name from an email address.

- **Content** lives in server_code/content_*.py (one file per program; content_core.py = track id "core", the others
  export PACK). Module shape: id, title, minutes, fig, lab (optional), summary, briefing[], worked{title, setup,
  steps[], result}, do[], dont[], cases[], cards[(q, a, note)] (6), calls[(statement, is_director, why)] (4; True = a
  director would do this), challenge{id, title, fig, situation, ask, model, rubric[5]}, sources[]. Program ids: core,
  str, dsc, grw, biz, org, inf, frn, scl (content_scale.py), com (content_commercial.py). The original 32 modules get
  their worked example, 4th call (a4, appended so a1-a3 ids stay stable) and extra case files from
  content_worked.py (WORKED, EXTRA_CALLS, EXTRA_CASES), merged in Curriculum._add_track; the 8 new modules carry them
  inline. test_server.py checks counts (40 modules x 10 items, 50 challenges, a worked example everywhere), case ids,
  lab ids and sources. Course expansion round 2026-11-28: programs 9-10, worked examples, +112 drills, 7 cases.
- **Senior bar**: basics belong only in `core-toolkit`. New modules must be director-level: portfolio, org, money,
  evidence, influence. Challenges use concrete numbers and a model answer a VP would sign.
- **Case files**: content_cases.py (role = leadership area tag; tone exemplary/cautionary/mixed). Keep claims modest and
  sourced; say "reported" where sources differ.
- **Library**: content_library.py tuples (id, title, by, kind, cost, url, tracks incl. "start", why). Link originals only.
- **Labs**: Labs.LABS (server list) + theme/assets/px-labs.js (`PX.lab(el, id, onDone)`); pure maths in `PX.labTest`
  (test in Node: `global.window={}; require('./theme/assets/px-labs.js')`). Peek: ~23% false winners when peeking vs
  ~5% fixed. Tree: target 8,000 with 8 points. Cohort: beat the founder plan (6% paid growth) with paid <= 2% and QR >= 1.3.
  Price: range ~$7-21. Unit: base LTV:CAC 2.86, payback 12.0. A new lab: add both, a module `lab` field, the name in
  Pages/Module (lab_text), flow/a11y/design/phone entries and the --shots list.
- **Diagrams**: `PX.fig(name)` specs in px-kit.js FIGS (nodes on a 400x225 grid, kinds b/a/g); every module/challenge
  `fig` must exist there. TRACK_FIG in client_code/px.py maps programs to diagrams.
- **Plans**: Plan.py (ORDER per goal, WARMUP per background, MODULE_EXTRA minutes); stored on users.plan.
- **Director rule**: Curriculum.FELLOW_NEED (4) + Exams.maybe_fellow. Ranks: Learning.RANKS (Associate PM -> VP of Product).
- **Readiness Check** (2026-11-20): server_code/Check.py (ITEM_IDS = the 20 call items, two per program; 4 appended
  2026-11-28; BANDS floors written for 16 and scaled by _floor; old results show out of 2 x their programs), Pages/Check,
  Components/Radar (PX.radar in px-kit.js), Items/CheckTrack, table `checks`. get_check deals statements without
  verdicts and starts a run in the server session; reveal_check records the FIRST answer then returns the verdict;
  save_check scores only the recorded answers. Guests' codes sit in UI.store `check_code`; Home claims it once
  (claim_check, results under 2 days old). Changing ITEM_IDS changes what old codes mean: append, don't reorder.
- **Red Pen Studio** (2026-11-20): rules in client_code/redpen.py (pure Python, no re: Skulpt-safe; the server imports
  it too, and test_server.py copies it into the mock app). Studio.BRIEFS = practice briefs (challenge, the weak
  `start` draft, the `model`); the Slogan draft must grade D and both models A or B. Pages/Studio (#studio,
  /own/<kind>, /practice/<brief>, /doc/<id>), Items PenNote, RoadmapCard, StudioBrief, StudioDocRow; table
  `studio_docs`. Own mode never calls the server (drafts in UI.store `studio_own_<kind>`). Print uses a hidden
  RichText of the Markdown (`.sd-print`, named @page `studio`).
- **Interview Day** (2026-11-20): server_code/Loops.py (LOOPS: formats -> round pools of module challenges + personas,
  fictional), Pages/Loop (Anvil Timer, soft clock; round start time + draft in UI.store `loop_<id>_<i>_*`), Items
  LoopFormat, LoopRow, LoopDebrief, LoopScore; table `loops`. finish_loop records each round through
  Learning._record_attempt (split out of submit_challenge). Verdicts: Loops.verdict_for.
- **Feedback**: Prepsto link `au7urjq` (made 2026-11-14 after Prepsto's limit went from 60 to 100 links), in
  anvil.yaml, state.py, Shell and Library; listed in APP_MAKER/prepsto-links.json.

## Recipes

- **New table or column:** `db_schema` in anvil.yaml (same shape as the existing tables, `client: none`), then add it
  to server tests. Deploy, then the Schema Mismatch step. Personal data -> the legal kit (below).
- **New server function:** in a server module + tests in tools/testing/test_server.py (happy path, bad input,
  someone not allowed; public ones in `PUBLIC`).
- **Demo content:** DemoData.py (`is_demo=True`, `DEMO_TABLES`, children first).
- **Restyle:** tokens at the top of app.css (light and dark blocks), fonts in head_html, the spinner in theme.css
  (`python -I APP_MAKER/tools/loaders.py apply productexpert <preset>`), `LEGAL_THEME` in startup.py.
- **Icon:** edit theme/assets/icon.svg, `python -I tools/make_icons.py`, then `python tools/assets.py`.

## Gotchas

- The local App Server (1.18) lags hosted Anvil: no `HtmlComponent.attrs` (use state.set_attr), `Notification(role=)`
  raises (state.toast falls back), notifications are `.anvil-alert[data-notify]`, components are wrapped in
  `<anvil-dropzone>` (app.css: `display: contents`). app.css styles both. Test on hosted Anvil too for big changes.
- Anvil's alert() without `large=True` is a 300 px modal: our role `app-dialog` widens it.
- Headless Chrome: Anvil's service worker breaks reused profiles (drive.mjs bypasses it); phone width needs device
  emulation (`MOBILE=390,844`), windows can't go below ~500 px.
- `require_secure_passwords` rejects leaked passwords: tests use random ones.
- Heredocs in the Bash tool mangle quotes: write files with the Write tool.
- A script's `el.focus()` doesn't always match `:focus-visible`, so tests check focus rings through the CSS rules,
  not computed styles. Never put `outline: none` on `input:focus` without `:not([type=checkbox]):not([type=radio])`.
- Never write Anvil's theme-colour token pattern (percent, `color:`, name, percent) in theme.css.

## Privacy & Terms (legal kit)

From `C:/Users/arkvi/Documents/CLAUDE/APP_MAKER/legal-kit`: change `apps/productexpert.json`, then there
`python -I build.py productexpert && python -I install.py productexpert` (writes theme/assets/legal-kit.js,
client_code/legal.py, server_code/legal_server.py and the head_html tag), then `python tools/assets.py` and deploy.
Sign-up keeps the tick box (`legal.consent_field()` in Pages/Auth). Feedback = Prepsto only ("Submit feedback").
- Client and server modules share ONE Python package: a server module can't have the same name as a client
  package or module (server `Items.py` + client `Items/` = "Cannot resolve imported module"). The template's example
  server module is `ExampleItems.py` for that reason.

## Recorded lessons
`#audio` (Pages/Audio) and the bar on lesson pages (Components/RecordingBar) play the course read aloud, from the private Cloudflare bucket `yourupskill-voice`.
The paywall (server_code/Recordings.py) is ALWAYS up, also before a Stripe key exists: only the free sample plays without a purchase. App Secret `voice_key`.
Shared files: edit them in APP_MAKER/new-dawn/kit/voice and run `voice_rollout.py apply`, not here. `recordings_data.py` is generated. After changing course text: course-voice/run.py, media/voice/voice_r2.py upload, `voice_rollout.py data`.
Test: `python tools/testing/test_recordings.py`.

## First principles
`#principles` (Pages/Principles) and the strip on lesson pages (Components/PrincipleStrip): the few principles of this field, the rule sold in place of each, a sorting drill, and which principle every lesson trains.
Texts: APP_MAKER/principles/content/productexpert.json, never `content_principles.py` (generated). Shared files: APP_MAKER/principles/kit. Every text there is also recorded, so after a change follow the steps at the top of APP_MAKER/principles/rollout.py.
A new lesson needs a line under `pages`. Test: `python tools/testing/test_principles.py`.
