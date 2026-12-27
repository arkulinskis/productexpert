"""Plain checks on a short message to people at work (hard conversations, the budget lab). Pure Python without imports, used
by the browser and the server. Each rule is a count or a word that is there or isn't: it can say what is missing, not whether
the message is good. No AI.

    checks(text, rules) -> [{"ok": bool, "text": str}]
    rule = {"kind": "any" | "avoid" | "date" | "length" | "digit" | "names", "words": (...), "low": n, "high": n, "yes": str, "no": str}
"""

DAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday", "today", "tomorrow", "tonight")
MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december",
          "jan", "feb", "mar", "apr", "jun", "jul", "aug", "sep", "sept", "oct", "nov", "dec")
EUPHEMISMS = ("rightsizing", "rightsize", "right-sizing", "downsizing", "synergy", "synergies", "streamline", "streamlining", "headwinds", "journey", "exciting",
              "excited", "opportunity", "family", "sunset", "sunsetting", "resources", "transition", "transitioning", "unfortunately")


def plain(text):
    """Lower case, straight apostrophes, everything else that isn't a letter or number becomes a space; padded."""
    out = []
    for ch in (text or "").lower().replace("\u2019", "'"):
        out.append(ch if ch.isalnum() or ch in "'-" else " ")
    return " " + " ".join("".join(out).split()) + " "


def count_words(text):
    return len((text or "").split())


def found(text, words):
    flat = plain(text)
    return [w for w in words if " " + w + " " in flat]


def has_date(text):
    """A weekday, or a month or 'the 14th' next to a number. 'may' alone is not a month."""
    parts = plain(text).split()
    for i, w in enumerate(parts):
        if w in DAYS:
            return True
        near = (parts[i - 1] if i else "") + " " + (parts[i + 1] if i + 1 < len(parts) else "")
        if w in MONTHS and any(ch.isdigit() for ch in near):
            return True
        if len(w) > 2 and w[:-2].isdigit() and w[-2:] in ("st", "nd", "rd", "th"):
            return True
    return False


def checks(text, rules):
    out = []
    for r in rules:
        kind = r["kind"]
        if kind == "any":
            good, hit = bool(found(text, r["words"])), ""
        elif kind == "names":
            missing = [w for w in r["words"] if not found(text, (w.lower(),))]
            good, hit = not missing, ", ".join(missing)
        elif kind == "avoid":
            bad = found(text, r["words"])
            good, hit = not bad, ", ".join("\u201c" + b + "\u201d" for b in bad[:4])
        elif kind == "date":
            good, hit = has_date(text), ""
        elif kind == "digit":
            good, hit = any(ch.isdigit() for ch in text or "") or bool(found(text, ("one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"))), ""
        else:
            n = count_words(text)
            good, hit = r["low"] <= n <= r["high"], str(n)
        line = r["yes"] if good else r["no"]
        out.append({"ok": good, "text": line.replace("{hit}", hit)})
    return out
