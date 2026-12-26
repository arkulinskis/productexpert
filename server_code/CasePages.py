"""The case files as plain web pages, for readers and search engines that don't run the app: /casebook lists them and
/case/<id> tells one, with its lesson, its sources and a link into the app (#cases/<id>). Same text as the app
(content_cases.py), nothing added. The addresses join the sitemap through SEO["sitemap_extra"]; seo_routes.py is generated
and stays as it is.
"""
import html
import json

import anvil
import anvil.server

from . import seo_routes
from .content_cases import CASES, CASE_BY_ID

TONES = {"exemplary": "Done right", "cautionary": "A warning", "mixed": "Mixed"}
CSS = """
:root { --bg: #fff; --ink: #111; --muted: #4b4b4b; --rule: #d1d5db; --red: #e30613; }
@media (prefers-color-scheme: dark) { :root { --bg: #0e0e0e; --ink: #f2f2f2; --muted: #b8b8b8; --rule: #3a3a3a; } }
* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--ink); font: 400 1.08rem/1.6 "Inter Tight", "Helvetica Neue", Helvetica, Arial, sans-serif; }
main { max-width: 1120px; margin: 0 auto; padding: 24px 24px 72px; }
header { border-bottom: 2px solid var(--ink); padding-bottom: 14px; display: flex; gap: 24px; flex-wrap: wrap; font-weight: 700; }
a { color: inherit; text-decoration-color: var(--red); text-decoration-thickness: 2px; text-underline-offset: 4px; }
a:focus-visible { outline: 3px solid var(--red); outline-offset: 3px; }
h1 { font-size: clamp(2.3rem, 6vw, 4.4rem); line-height: 1; letter-spacing: -.045em; font-weight: 900; margin: 34px 0 12px; border-top: 6px solid var(--red); padding-top: 20px; text-wrap: balance; }
h2 { font-size: 1.35rem; letter-spacing: -.02em; margin: 36px 0 8px; }
p { max-width: 66ch; margin: 0 0 16px; }
.where { color: var(--muted); }
.lesson { border-left: 6px solid var(--red); padding-left: 20px; font-size: 1.2rem; font-weight: 600; }
.go { display: inline-block; background: var(--red); color: #fff; padding: 14px 24px; font-weight: 700; text-decoration: none; margin-top: 12px; }
ul { list-style: none; margin: 24px 0 0; padding: 0; border-top: 2px solid var(--ink); }
li { border-bottom: 1px solid var(--rule); padding: 16px 0; }
li a { font-weight: 800; font-size: 1.2rem; }
li p { margin: 4px 0 0; color: var(--muted); }
.src li { padding: 8px 0; } .src li a { font-size: 1rem; font-weight: 500; }
nav { display: flex; justify-content: space-between; gap: 20px; margin-top: 44px; flex-wrap: wrap; }
"""


def e(text):
    return html.escape(str(text), quote=True)


def page(path, title, description, body, data):
    o = seo_routes.origin()
    ld = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    return """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s</title><meta name="description" content="%s"><link rel="canonical" href="%s">
<meta property="og:title" content="%s"><meta property="og:description" content="%s"><meta property="og:type" content="article"><meta property="og:url" content="%s">
<script type="application/ld+json">%s</script><style>%s</style></head>
<body><main><header><a href="/">Product Expert</a><a href="/casebook">All case files</a></header>%s</main></body></html>""" % (
        e(title), e(description), e(o + path), e(title), e(description), e(o + path), ld, CSS, body)


def casebook_html():
    o = seo_routes.origin()
    rows = "".join('<li><a href="/case/%s">%s: %s</a><p>%s</p></li>' % (e(c["id"]), e(c["company"]), e(c["title"]), e(c["summary"])) for c in CASES)
    body = ('<h1>What other product leaders decided</h1><p>%d publicly reported product decisions, good and bad, each with the lesson for '
            'a director of product and the sources it was checked against.</p><ul>%s</ul>' % (len(CASES), rows))
    data = {"@context": "https://schema.org", "@type": "ItemList", "name": "Product leadership case files",
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": "%s: %s" % (c["company"], c["title"]), "url": "%s/case/%s" % (o, c["id"])}
                                for i, c in enumerate(CASES)]}
    return page("/casebook", "Product leadership case files | Product Expert",
                "%d sourced product decisions and what a director of product can learn from each." % len(CASES), body, data)


def case_html(c):
    o, i = seo_routes.origin(), CASES.index(c)
    links = []
    if i:
        links.append('<a href="/case/%s">Before: %s</a>' % (e(CASES[i - 1]["id"]), e(CASES[i - 1]["company"])))
    if i + 1 < len(CASES):
        links.append('<a href="/case/%s">Next: %s</a>' % (e(CASES[i + 1]["id"]), e(CASES[i + 1]["company"])))
    body = ('<h1>%s</h1><p class="where">%s, %s. %s. %s</p>%s<h2>The lesson</h2><p class="lesson">%s</p>'
            '<p><a class="go" href="/#cases/%s">Practise with it in Product Expert</a></p>'
            '<h2>Sources</h2><ul class="src">%s</ul><p class="where">A summary of public reporting, written for teaching. Figures and quotations can differ between sources.</p><nav>%s</nav>') % (
        e(c["title"]), e(c["company"]), e(c["year"]), e(c["role"]), e(TONES.get(c["tone"], "Mixed")), "".join("<p>%s</p>" % e(p) for p in c["story"]), e(c["lesson"]), e(c["id"]),
        "".join('<li><a href="%s" rel="noopener">%s</a></li>' % (e(s[1]), e(s[0])) for s in c["sources"]), "".join(links))
    data = {"@context": "https://schema.org", "@type": "Article", "headline": "%s: %s" % (c["company"], c["title"]), "description": c["summary"],
            "url": "%s/case/%s" % (o, c["id"]), "publisher": {"@type": "Organization", "name": "Product Expert", "url": o}, "citation": [s[1] for s in c["sources"]]}
    return page("/case/" + c["id"], "%s: %s | Product Expert" % (c["company"], c["title"]), c["summary"], body, data)


def _add_to_sitemap():
    seo: dict = seo_routes.SEO
    extra = seo.setdefault("sitemap_extra", [])
    for path in ["/casebook"] + ["/case/%s" % c["id"] for c in CASES]:
        if path not in extra:
            extra.append(path)


_add_to_sitemap()


def _html(text, status=200):
    return anvil.server.HttpResponse(status, anvil.BlobMedia("text/html; charset=utf-8", text.encode("utf-8")),
                                     headers={"Cache-Control": "public, max-age=3600"})


if seo_routes.ROUTE:  # the Python 3.10+ server runtimes have it; older ones serve nothing here
    @seo_routes.ROUTE("/casebook")
    def casebook_route(**params):
        return _html(casebook_html())

    @seo_routes.ROUTE("/case/:case_id")
    def case_route(case_id, **params):
        c = CASE_BY_ID.get(case_id)
        if c is None:
            return _html(page("/casebook", "Case file not found | Product Expert", "This case file does not exist.",
                              '<h1>No such case file</h1><p><a href="/casebook">All case files</a></p>', {}), 404)
        return _html(case_html(c))
