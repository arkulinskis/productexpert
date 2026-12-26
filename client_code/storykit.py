"""Story Bank rules (#stories): the questions behind the eight themes of a director's behavioural round, and plain
checks on a story. Pure Python, used by the browser and by server_code/Stories.py. No AI and no hidden score."""

THEMES = [
    ("stop", "Stopping something", "Tell me about a time you ended work that people cared about."),
    ("wrong", "Being wrong", "Tell me about a call you got wrong. When did you know?"),
    ("influence", "Without authority", "Tell me about changing the mind of someone who didn't report to you."),
    ("people", "Hard people decisions", "Tell me about someone on your team who wasn't doing well."),
    ("strategy", "Choosing a direction", "Tell me about a strategy you set, and what you gave up for it."),
    ("numbers", "The business", "Tell me about a decision you made with the finance numbers in front of you."),
    ("conflict", "Conflict at the top", "Tell me about a disagreement with an executive."),
    ("crisis", "When it broke", "Tell me about the worst week your product had."),
]
THEME = {t[0]: {"id": t[0], "name": t[1], "ask": t[2]} for t in THEMES}
FIELDS = [
    ("situation", "What was going on", "Two or three sentences. Who, when, what was at stake?"),
    ("action", "What you did", "Your part. The options you had, and the one you chose."),
    ("result", "What happened", "A number if you have one, and what it was before."),
    ("learned", "What you do differently now", "One thing you changed because of it."),
]
LIMITS = {"title": 100, "situation": 1500, "action": 2500, "result": 1200, "learned": 1200}
WORDS_A_MINUTE = 140   # an ordinary speaking pace; only used to estimate how long a story takes to tell
CRITERIA = ["I answered the question that was asked", "I said what I did, not only what the team did", "I gave the result, with a number or a clear before and after",
            "I said what I do differently now"]


def words(story):
    return sum(len((story.get(f[0]) or "").split()) for f in FIELDS)


def _count(text, targets):
    n = 0
    for raw in (text or "").lower().replace("\u2019", "'").split():
        w = raw.strip(".,;:!?()\"'")
        if w in targets or w.split("'")[0] in targets:
            n += 1
    return n


def checks(story):
    """[{ok, text}]: things a listener would notice. Each one is a plain count."""
    out = []
    empty = [f[1] for f in FIELDS if len((story.get(f[0]) or "").strip()) < 20]
    out.append({"ok": not empty, "text": "Every part is there." if not empty else "Still thin: %s." % ", ".join(x.lower() for x in empty)})
    i, we = _count(story.get("action"), ("i",)), _count(story.get("action"), ("we", "our", "us"))
    if i or we:
        out.append({"ok": i >= we, "text": "Your own part is clear: \u201cI\u201d %d, \u201cwe\u201d %d." % (i, we) if i >= we else
                    "\u201cWe\u201d comes up %d times and \u201cI\u201d %d. The panel is hiring you: say which part was yours." % (we, i)})
    digits = any(ch.isdigit() for ch in (story.get("result") or ""))
    if (story.get("result") or "").strip():
        out.append({"ok": digits, "text": "The result has a number." if digits else "The result has no number. Even \u201cfrom about ten a week to two\u201d helps."})
    n = words(story)
    secs = int(round(n * 60.0 / WORDS_A_MINUTE))
    if n:
        out.append({"ok": 45 <= secs <= 180, "text": "About %d:%02d aloud at an ordinary pace.%s" % (secs // 60, secs % 60, "" if 45 <= secs <= 180 else
                    " That's short: a follow-up will be needed for everything." if secs < 45 else " Aim for under three minutes and let them ask.")})
    return out


def markdown(stories):
    out = ["# My story bank", ""]
    for s in stories:
        out += ["## " + (s.get("title") or "Untitled"), "", "Answers: " + (", ".join(THEME[t]["name"] for t in s.get("themes") or [] if t in THEME) or "no theme yet"), ""]
        for key, label, _hint in FIELDS:
            out += ["**%s**" % label, "", s.get(key) or "", ""]
    return "\n".join(out)
