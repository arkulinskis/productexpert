# Product Expert

**Product Expert** is a free, senior-level training and certification site for product managers preparing to become a
**Director of Product**. Every basic (Scrum, Kanban, stories, specs, roadmaps, scoring models, funnels, MVPs) is packed
into one module; the other 39 modules go deep on what directors are judged on: strategy and moats, continuous discovery
and trustworthy experiments, metric trees, retention and growth accounting, pricing, positioning and launches, enterprise
and unit economics, org design, hiring and coaching managers, operating cadence, boards and CEOs, conflict and
transformation, AI products, platforms, regulation and technical trade-offs, product operations, AI-native teams,
international expansion, acquisitions, API products, sales-led product, price experiments and board roadmaps. It
teaches through short sourced briefings, step-by-step worked examples (one per module),
spaced-repetition drills, "Director's call?" judgement calls, written leadership scenarios, in-browser labs, real case
files and self-assessed final exams with verifiable certificates. Built on [Anvil](https://anvil.works) as native Anvil
Forms (Python + HTML templates, a layout, custom components, RepeatingPanels).

- **App repo:** github.com/arkulinskis/productexpert (branch `master`). Anvil pulls `master`.
- **Live:** https://productexpert.yourupskill.com
- **Sibling:** AI Expert (aiexpert). The learning engine (Learning/Exams/Credentials, Drill/Rubric components, labs
  frame, plans) was ported from it; content, look, hero, labs, cases and Library are new.

## What it does

**For everyone (no account needed):**
- **Landing page** (`#landing`): the hero is the Portfolio's invoicing company in 3D, a labelled example: pick one of three simple
  plans and play it quarter by quarter. Then the ways to practise, a before/after board (drag handle, keyboard too: the same
  quarter as a feature roadmap and as an outcome tree), a "strong senior PM vs director of product" table, how learning
  works, the 10 programs, the 5 labs, 3 case files, the sample certificate with a credential lookup, the Honour Roll and an honest FAQ
  (free, not accredited, no promotion promise).
- **Programs** (`#tracks`, `#tracks/<id>`): 10 programs x 4 modules + a capstone each (40 modules, 400 drills,
  50 challenges; programs 9 and 10 added 2026-11-28):
  1. *Product Leadership Foundations* (core): the whole PM toolkit in one sitting; judgement and leverage; decision
     quality under uncertainty; writing that drives decisions.
  2. *Product Strategy* (str): good vs bad strategy; moats (7 Powers, network effects); disruption, jobs and aggregation;
     portfolios, horizons and honest roadmaps.
  3. *Discovery & Evidence* (dsc): continuous discovery; assumption testing and evidence strength; experimentation
     without fooling yourself; product-market fit measured honestly.
  4. *Metrics, Growth & Monetization* (grw): north stars and metric trees; retention and growth accounting; growth loops
     and PLG; pricing and packaging.
  5. *Business & Go-to-Market* (biz): positioning; launches and GTM motions; enterprise product leadership; unit economics
     and the P&L.
  6. *Building the Product Org* (org): org design and team topologies; hiring, levels and performance; coaching PMs and
     managing managers; operating cadence (planning, OKRs, reviews).
  7. *Executive Influence* (inf): stakeholders and managing up; the CEO, the exec team and the board; conflict and
     negotiation; leading change and transformation.
  8. *Frontier Product Leadership* (frn): leading AI products (evals, error analysis, human control); platforms, APIs and
     marketplaces; trust, ethics and regulation (GDPR, EU AI Act, dark patterns, accessibility); technical leverage
     (debt, DORA, SLOs).
  9. *Product at Scale* (scl): product operations; the AI-native product team (policy, prototypes, outcome measures);
     going international (i18n vs l10n, market entry, localisation beyond translation); acquisitions and product
     integration (build/buy/partner, diligence, integrate/connect/standalone).
  10. *Commercial Product Leadership* (com): API products and developer platforms (versioning, deprecation, API
     pricing); product in a sales-led company (commitment policy, deal desk, win/loss); pricing experiments and price
     changes; roadmaps for boards and investors (Now / Next / Later at several altitudes).
  Foundations + any four specialist certificates earns the **Director of Product** credential.
- **Module briefings** (`#module/<id>`): the briefing, a numbered worked example (a fictional scenario walked through
  step by step, `worked` in the content; Items/WorkedStep), Do / Avoid, case files, sources, further reading from the
  Library, and a link to the module's lab where there is one. Each module drills 6 recall cards + 4 Director's calls.
- **Labs** (`#labs`, `#labs/<id>`), all in the browser (theme/assets/px-labs.js):
  - *Peeking simulator*: 200 A/A tests; daily peeking gives about 23% false winners, a fixed horizon or a sequential
    boundary brings it back near 5%.
  - *Metric tree builder*: weekly active teams from 5,000 toward 8,000 in 12 months with an 8-point effort budget across
    sign-ups (costly), activation, retention, invites and resurrection; a sensitivity table shows which lever compounds.
  - *Cohort and growth accounting lab*: shape the retention curve, acquisition and resurrection; beat the founder's
    buy-growth plan at month 24 with acquisition growth of 2% a month or less and a quick ratio of at least 1.3.
  - *Van Westendorp pricing lab*: 120 simulated answers to the four questions; read the curves, reveal the acceptable
    range (about $7-21), pick a price.
  - *Unit economics lab*: a self-serve segment vs mid-market; LTV, LTV:CAC, payback; reach 3:1 and payback under 12
    months.
- **The Library** (`#library`, `#library/<program>`): about 130 hand-picked resources (books, articles, papers, courses,
  talks, tools, standards and laws), each linking to the original, filterable by program, kind, free only, and searchable.
- **Case files** (`#cases`, `#cases/<id>`): 29 sourced cases (Sonos app relaunch, Unity Runtime Fee, Netflix Qwikster,
  Amazon Fire Phone, Google+, Quibi, Windows 8, Tropicana, New Coke, Slack, Superhuman, Bing's headline test,
  Booking.com, Threads, Adobe Creative Cloud, Shape Up, the "Spotify model", Airbnb and founder mode, Facebook News Feed,
  Klarna, CrowdStrike, Southwest, and since 2026-11-28 Reddit's API pricing, Microsoft-Nokia, Adobe-Figma, Airbnb
  leaving China, Amazon's 2000 price test, Netflix paid sharing, Shopify's AI memo), filterable by kind.
- **Verify a credential** (`#verify/<code>`) and **certificate pages** (`#certificate/<code>`), plus the Honour Roll.
- **The Portfolio** (`#portfolio`, `#portfolio/try`, `#portfolio/<id>`, 2026-12-26): you direct an invented company for 6 to
  10 quarters. Move people between upkeep, today's product, three untested bets and a platform; write who gets less and
  why; play the quarter. The 3D landscape (PX.landscape in theme/assets/px-nd.js) shows people as figures, work as floors
  and debt as broken ground; every number is also in plain text beside it. The debrief plays the same world with three
  simple plans, and again with four people more or fewer on each piece of work, so you see what you starved and what it
  cost; then you mark your own notes. The rules are one module, client_code/pfmodel.py, used by browser and server. It is
  a simplified model and says so. Visitors play the first company without an account (kept in their browser, and saved to
  the account after sign-up). The second and third company belong to Lifetime access.
- **Case files as plain pages** (`/casebook`, `/case/<id>`, 2026-12-26): server_code/CasePages.py, in the sitemap.
- **Director Readiness Check** (`#check`, 2026-11-20): 20 "would a director do this?" statements, two per program, keys
  1 / 2; each answer reveals the verdict and the why. Result: score, band, a 10-spoke radar (weak programs in saffron),
  the modules that close the gaps, Build my plan and Share. `#check/<code>` shows a result to anyone, without names.
  Answers are recorded on the server before each reveal and rescored there, so a tampered request can't fake a perfect score.
  Results saved before 2026-11-28 (16 statements, 8 programs) still show out of 16 with their 8 spokes.
- **Red Pen Studio** (`#studio`, 2026-11-20): rule-based margin notes (no AI) on a strategy one-pager (diagnosis,
  policy, actions, will not, measures, risks) or an outcome roadmap (Now / Next / Later: problem, bet, evidence,
  measure), a 0-100 score and an A-D grade, every note sourced (Rumelt, Porter, Roger Martin, outcome roadmaps).
  Practice briefs ("The Slogan Strategy", "All Core, No Future") start from the company's weak draft; members save and
  then see the model answer (+10 XP for the first B). "My own" mode stays in the browser: nothing is sent. .md download
  and print.

**For members:**
- **Story Bank** (`#stories`, 2026-12-26): your own work as short stories (what was going on, what you did, what happened,
  what you do differently), a map of eight interview themes with no story yet, notes on what a listener would notice
  (client_code/storykit.py, plain rules, no AI), a spoken practice clock and a .md download. Four stories are free.
- **Second Reader** (`#second`, `#second/<code>`, 2026-12-26): send one written answer through a link. The reader needs no
  account and sees the case, the answer and the criteria; not your marks, the model answer or your email, and your name only
  if you tick it. Links can be switched off or deleted. One open link is free.
- **Practice** (`#practice`): every way to practise, sorted by what you need today. The account menu has this one link.
- **Interview room** (`#room`, 2026-12-27): 24 director interview questions (strategy, people, conflict; eight themes), one at a time with a soft clock, written or said aloud
  (nothing is recorded). What a panel listens for comes from the server after the answer; the member ticks what they said, and is shown
  which of their own stories fits. A guest can practise; a member's answers are kept.
- **Hard conversations** (`#talk/dana`, `#talk/rivals`, `#talk/ending`): someone struggling, two leads who want the same area, a product that ends.
  Seven turns, three things to say each time, and the other person reacts by written rules (client_code/talkkit.py). No AI. Then you write the
  message that follows. Practice, not HR or legal advice.
- **Budget and headcount lab** (`#budget`): take 20% ($1.8 million) out of a made-up product line and tell the team. The sums and every consequence follow
  rules shown on the page (client_code/budgetkit.py, checked again on the server).
- **Level map** (`#level`): eight questions about what you decide today beside a director's scope, how it was worked out, and three modules to read first.
- **Decision journal** (`#decisions`, members): what you decided, what you expect, how sure you are. It can be corrected for a day; after 60 days the page
  (and Home) asks what happened. No emails. Ten decisions are free.
- **Weekly teardown** (`#teardown`, plain pages `/teardown` and `/teardown/<id>`): one public product decision a week with sources, chosen by date.
  Members comment and report; three reports hide a comment until an admin has looked. Written up to the week of 8 February 2027 (server_code/content_teardowns.py).
- **One-pager check** (`#studio/paste`): paste a strategy, see which of ten things are on the page. Plain rules, on the device; nothing is stored unless you save it.
- **Written review** (`#review`): one case read by the person who runs the app. Off until Admin > Written reviews has places, a price, delivery days and refund words.
  Without the Stripe key it only collects interest. The last place can't be sold twice.
- **Hiring manager notes** (`#notes`): hidden until an admin has entered a real person with proof of their permission.
- **Dashboard** (`#home`): one next step beside your latest portfolio run, then rank (Associate PM → VP of Product) and XP, streak, drills due, this week of the study plan,
  exams ready, continue where you left off, every program's progress, credentials, case of the day, Honour Roll.
- **Study plan** (`#plan`): background (PM 3+ years, senior/group PM, design/eng/data leader, founder/GM), goal (become
  a director, lead my org better, prepare for senior interviews) and hours a week (3/5/8/12); every module and final exam
  scheduled week by week with dates; warm-up reading per background.
- **Drills** (`#study/review`, `#study/<module>`): recall cards and "Director's call?" judgements, Leitner boxes 0-6;
  keys Space / 1 / 2.
- **Challenges** (`#challenge/<id>`): a leadership scenario per module with real numbers; write your decision and hand it in; only then does the server send
  the model answer and the rubric. Compare, tick the rubric (70% to pass).
- **Module completion** = briefing read + every drill learned + challenge ≥ 70%.
- **Final examination** (`#exam/<program>`): honour code, a typed name, 12 recall items (80%) + the capstone (70%; the first answer
  handed in counts); pass → certificate
  `PXP-<CODE>-<YEAR>-<6 chars>`; Director of Product is issued automatically with Foundations + 4 specialist certificates.
- **Labs** record a member's first completion (+15 XP). **Reading list**: Save any Library resource.
- **Credentials** (`#credentials`), **Profile** (name on certificates, job title, Honour Roll opt-in, theme, password).
- **Interview Day** (`#loop`, 2026-11-20): a timed four-round mock director loop in three formats (scale-up, startup,
  enterprise): strategy case 20 min, metrics 12, people 12, CEO 8, each asked by a fictional interviewer, with a soft
  timer that turns saffron near the end. The debrief shows the model answer and rubric of each round you answered; the verdict runs from
  Strong hire to No hire yet with per-round scores and minutes and the weakest round's module. Each written round is
  saved as an attempt under its challenge. The dashboard shows the latest readiness score and loop verdict.

**For admins** (`#admin`; your admin email (App Secret `admin_emails`) becomes admin on first sign-in): overview, credentials (search,
revoke/reinstate), feedback inbox (older messages), users, written reviews, reported comments, hiring managers (with the question sheet), demo data (six fictional product leaders with progress and
certificates, marked as sample records).

**Lifetime access** ($39 once; off until the App Secret `stripe_secret_key` is set, see server_code/lifetime_config.py): the
second and third Portfolio company, a full Story Bank, more open Second Reader links and a journal beyond ten decisions. Programs, drills, labs, cases,
exams and certificates stay free, and accounts made before the sale starts keep everything.

**Names**: a name others can see is always one the person typed, never made from an email address (common.typed_name).

## Setting it up in Anvil (once)

1. Anvil editor: **Create app → Clone from GitHub**, paste `https://github.com/arkulinskis/productexpert`.
2. Check the **Users** service (email + password, Continue with Google, sign-up on).
3. Accept the **Schema Mismatch** alert with **"The schema of the source code is correct"**.
4. Run it, sign up with the admin email first, then **Publish**.

<!-- libraries:start -->
## Libraries and outside services

What this project uses besides its own code. Generated by `APP_MAKER/tools/libraries.py`; to change it, edit `APP_MAKER/libraries/catalog.py` and re-run the script.

| Name | How it gets in | Used here for |
|---|---|---|
| [YouTube embeds](https://developers.google.com/youtube/player_parameters) | Outside web service | Plays a YouTube video inside the page (the privacy-friendlier youtube-nocookie address). |
| [Google Fonts](https://fonts.google.com) | Loaded from a CDN | JetBrains Mono, Newsreader, Onest |

**Built into the browser:** localStorage, Clipboard.

**Anvil platform:** Anvil, Anvil Data Tables, Anvil JS bridge (anvil.js), Anvil Secrets, Anvil Users, Anvil Email, Anvil Google service, Anvil HTTP, Anvil timezones (anvil.tz), Anvil Media.

**Build and test tools (not shipped):** axe-core, Node.js, Headless Chrome (DevTools Protocol), PyYAML.

<!-- libraries:end -->

## Working on it

See `.claude/skills/productexpert/SKILL.md`. In short:

```
python tools/check.py                    # Anvil's validator, JS syntax, asset hashes, server tests -> ALL CHECKS PASSED
python -I tools/ui_test.py               # the real app in the Anvil App Server (Docker) driven by headless Chrome
python -I tools/ui_test.py --shots DIR   # + screenshots of every page (desktop/phone, light/dark, guest/member)
git push origin master                   # deploy
```

## Project layout

```
client_code/    startup.py, router.py, state.py, auth.py, legal.py, px.py (helpers over the JS engines)
                Layouts/Shell; Pages: Landing, Auth, Home, Tracks, Module, Study, Challenge, Exam, Credentials, Certificate,
                Verify, Cases, Library, Labs, Plan, Portfolio, Stories, Second, Practice, Room, Talk, Budget, Level, Decisions, Teardown, Review, Notes, Profile, Admin; Components: Hero, Landscape, BetBoard, LabStage, Drill, Rubric,
                Certificate, Seal, Ring, Bar; Items/* (cards and rows); Dialogs/LinkBox
server_code/    content_core.py (Foundations), content_strategy/discovery/growth/business/org/influence/frontier.py
                (the programs), content_cases.py (case files), content_library.py (the Library), Curriculum.py,
                Learning.py, Exams.py, Credentials.py, Labs.py, Plan.py, Accounts.py, Admin.py, DemoData.py, Feedback.py,
                common.py, SchemaCheck.py
                Portfolio.py, Stories.py, SecondReader.py, CasePages.py, Lifetime.py,
                Room.py + content_room.py, Talks.py, BudgetLab.py, Levels.py, Decisions.py, Teardowns.py + content_teardowns.py, Reviews.py, ManagerNotes.py, Practice.py
theme/assets/   app.css (tokens + pages + role layer), px-nd.css + px-nd.js (Portfolio, Story Bank, Second Reader, Home; the 3D), px-kit.js (diagrams, bet board hero, stamp, certificate, ring,
                confetti), px-labs.js (the five labs), app-kit.js, icons.css (generated), theme.css (spinner), icon.svg + PNGs
tools/          check.py, assets.py, build_icons.py, make_icons.py, ui_test.py + ui/ (flow, phone, admin, exam, a11y, design, seed)
```

## Content rules

- Every factual claim is tied to a source listed in the module or case file (checked Nov 2026). Where reports disagree,
  the text says "about" or "reported", or leaves the number out. Where practitioners disagree (founder mode, OKRs,
  the Spotify model), the briefing says so.
- Regulation moves: the EU AI Act dates reflect the 2026 provisional Digital Omnibus agreement and are flagged as such;
  re-check before changing them.
- The Library links only to originals (authors, publishers, journals, official sites). Paid books are marked Paid and
  linked to the publisher or author; nothing is hosted.
- Lab numbers are fictional and labelled as simulations.
