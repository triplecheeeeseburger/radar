#!/usr/bin/env python3
"""Dan's Radar — static site builder.

Reads data/links.json, writes:
  index.html            current (latest) week, ranked
  archive/index.html    list of all past weeks
  archive/<week>.html   snapshot per past week

Design system mirrors danberte.com (Libre Baskerville + DM Sans,
hairline rules, item-row lists). No dependencies beyond stdlib.
"""
import json, html, datetime, pathlib, collections
from zoneinfo import ZoneInfo

SITE_TZ = ZoneInfo("America/Los_Angeles")  # radar.danberte.com runs on SF-local weeks

ROOT = pathlib.Path(__file__).parent
DATA = json.loads((ROOT / "data" / "links.json").read_text())
SITE = DATA["site"]

CSS = """
*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
:root {
  --black: #0d0d0d; --gray: #6b6b6b; --mid: #999; --rule: #e0e0e0; --bg-subtle: #f6f5f2;
  --serif: 'Libre Baskerville', Georgia, serif; --sans: 'DM Sans', system-ui, sans-serif;
  --mono: 'SF Mono','Fira Code','Courier New',monospace;
  --featured: #FF6A00; --featured-tint: rgba(255,106,0,0.06);
}
html { scroll-behavior: smooth; }
body { background: #fff; color: var(--black); font-family: var(--sans); font-size: 15px; line-height: 1.6; -webkit-font-smoothing: antialiased; }
nav { position: fixed; top: 0; left: 0; right: 0; z-index: 100; display: flex; align-items: center; justify-content: space-between; padding: 16px 52px; background: rgba(255,255,255,0.95); backdrop-filter: blur(16px); border-bottom: 1px solid var(--rule); }
.nav-name { font-family: var(--serif); font-size: 15px; letter-spacing: 0.01em; text-decoration: none; color: var(--black); }
nav ul { list-style: none; display: flex; gap: 28px; }
nav ul a { font-size: 11px; font-weight: 500; letter-spacing: 0.1em; text-transform: uppercase; text-decoration: none; color: var(--gray); transition: color 0.18s; }
nav ul a:hover { color: var(--black); }
main { max-width: 900px; margin: 0 auto; padding: 0 48px; }
section { padding: 64px 0; border-bottom: 1px solid var(--rule); }
section:last-child { border-bottom: none; }
.section-label { font-size: 10px; font-weight: 500; letter-spacing: 0.16em; text-transform: uppercase; color: var(--mid); margin-bottom: 36px; }
.masthead { padding-top: 140px; }
.hero-name { font-family: var(--serif); font-size: clamp(34px, 4.6vw, 52px); font-weight: 700; line-height: 1.05; letter-spacing: -0.025em; margin-bottom: 10px; animation: fadeUp 0.6s ease both; }
.hero-title { font-family: var(--serif); font-style: italic; font-size: 15px; color: var(--gray); line-height: 1.6; max-width: 640px; animation: fadeUp 0.6s 0.09s ease both; }
.week-label { font-size: 11px; font-weight: 500; letter-spacing: 0.16em; text-transform: uppercase; color: var(--black); animation: fadeUp 0.6s ease both; }
.tldr-label { font-size: 10px; font-weight: 500; letter-spacing: 0.16em; text-transform: uppercase; color: var(--mid); margin-top: 40px; animation: fadeUp 0.6s 0.09s ease both; }
.tldr { font-family: var(--serif); font-size: 14.5px; line-height: 1.85; color: #2d2d2d; max-width: 720px; margin-top: 14px; animation: fadeUp 0.6s 0.15s ease both; }
.tldr strong { font-weight: 700; font-synthesis: weight; color: var(--black); }
.md-download { margin-top: 18px; animation: fadeUp 0.6s 0.2s ease both; }
.md-download a { font-family: var(--sans); font-size: 11px; font-weight: 500; letter-spacing: 0.04em; color: var(--gray); text-decoration: none; border-bottom: 1px solid var(--rule); padding-bottom: 2px; transition: color 0.15s ease, border-color 0.15s ease; }
.md-download a:hover { color: var(--black); border-color: var(--black); }
.item-list { display: flex; flex-direction: column; }
.entry { display: grid; grid-template-columns: 34px 1fr auto; align-items: baseline; gap: 18px; padding: 17px 0; border-bottom: 1px solid var(--rule); text-decoration: none; color: inherit; }
.entry:first-child { border-top: 1px solid var(--rule); }
.rank { font-family: var(--mono); font-size: 12px; color: var(--mid); }
.entry-title { font-family: var(--serif); font-size: 15px; line-height: 1.5; }
.entry-blurb { display: block; font-size: 12.5px; color: var(--gray); font-style: italic; margin-top: 5px; line-height: 1.65; font-family: var(--sans); }
.entry-title, .entry-blurb { overflow-wrap: anywhere; }
.entry-take { display: block; font-size: 12.5px; color: var(--black); margin-top: 6px; line-height: 1.65; font-family: var(--sans); }
.take-label { font-weight: 600; text-transform: uppercase; font-size: 10px; letter-spacing: 0.06em; color: var(--mid); margin-right: 6px; }
.entry-topics { display: block; margin-top: 7px; }
.topic-pill { display: inline-block; font-size: 9.5px; font-weight: 500; letter-spacing: 0.1em; text-transform: uppercase; color: var(--gray); border: 1px solid var(--rule); border-radius: 3px; padding: 2px 7px; margin-right: 5px; background: #fafafa; }
.topic-pill.sample { color: #b06000; border-color: #e1dcc4; background: #fdf6ea; }
.entry-meta { text-align: right; white-space: nowrap; }
.entry-meta .src { display: block; font-size: 11px; color: var(--mid); }
.score { display: block; font-family: var(--mono); font-size: 13px; color: var(--black); margin-top: 4px; }
.score.pending { color: var(--mid); }
.related-note { display: block; font-size: 11px; color: var(--mid); margin-top: 5px; }
.entry.featured { border: 2px solid var(--featured); border-radius: 6px; background: var(--featured-tint); padding: 17px 16px; margin: 0 0 10px; }
.featured-label { display: block; margin-bottom: 7px; }
.featured-label .topic-pill { color: var(--featured); border-color: var(--featured); background: transparent; font-weight: 600; }
.week-row { display: grid; grid-template-columns: 1fr auto; align-items: baseline; gap: 20px; padding: 14px 0; border-bottom: 1px solid var(--rule); text-decoration: none; color: inherit; }
.week-row:first-child { border-top: 1px solid var(--rule); }
.week-title { font-family: var(--serif); font-size: 14px; }
.week-note { display: block; font-size: 11.5px; color: var(--gray); font-style: italic; margin-top: 2px; }
.week-meta { font-size: 11px; color: var(--mid); white-space: nowrap; }
footer { text-align: center; padding: 36px 40px; font-size: 11px; color: var(--mid); letter-spacing: 0.04em; }
footer a { color: inherit; }
@keyframes fadeUp { from { opacity: 0; transform: translateY(18px); } to { opacity: 1; transform: translateY(0); } }
@media (max-width: 640px) {
  nav { padding: 14px 20px; } nav ul { gap: 16px; } main { padding: 0 22px; }
  .entry { grid-template-columns: 26px minmax(0, 1fr); }
  .entry-meta { grid-column: 2; text-align: left; margin-top: 4px; white-space: normal; flex-wrap: wrap; }
  .entry-meta .src, .score { display: inline; margin-right: 10px; }
}
"""

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com" />\n'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />\n'
         '<link href="https://fonts.googleapis.com/css2?family=Libre+Baskerville:ital,wght@0,400..700;1,400..700'
         '&family=DM+Sans:opsz,wght@9..40,300;9..40,400;9..40,500&display=swap" rel="stylesheet" />')

def esc(s): return html.escape(str(s), quote=True)

def bold_md(escaped_text):
    # Convert **word** markdown-style bold (applied to already-escaped text) into <strong> tags.
    # Used only for the TL;DR, which may mark a few key hook words for skimmability.
    import re
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped_text)

def trunc(text, n):
    # Cut at a word boundary and add an ellipsis only if something was removed.
    text = str(text)
    if len(text) <= n:
        return text
    cut = text[:n].rsplit(" ", 1)[0].rstrip(" ,;:")
    return cut + "\u2026"

def fmt_week(week_iso):
    d = datetime.date.fromisoformat(week_iso)
    return "Week of " + d.strftime("%B %-d, %Y")

def weekday(date_iso):
    return datetime.date.fromisoformat(date_iso).strftime("%a")

def page(title, body, depth=0):
    pre = "../" * depth
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{esc(title)}</title>
<meta name="description" content="{esc(SITE['subtitle'])}" />
<link rel="icon" type="image/svg+xml" href="data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg%22%20viewBox%3D%220%200%2064%2064%22%3E%3Crect%20width%3D%2264%22%20height%3D%2264%22%20rx%3D%2214%22%20fill%3D%22%230d0d0d%22%2F%3E%3Ccircle%20cx%3D%2232%22%20cy%3D%2232%22%20r%3D%2224%22%20fill%3D%22none%22%20stroke%3D%22%234a4a4a%22%20stroke-width%3D%222%22%2F%3E%3Ccircle%20cx%3D%2232%22%20cy%3D%2232%22%20r%3D%2214%22%20fill%3D%22none%22%20stroke%3D%22%234a4a4a%22%20stroke-width%3D%222%22%2F%3E%3Cpath%20d%3D%22M32%2032%20L32%208%20A24%2024%200%200%201%2056%2032%20Z%22%20fill%3D%22%23e8e8e8%22%20opacity%3D%220.85%22%2F%3E%3Ccircle%20cx%3D%2244%22%20cy%3D%2218%22%20r%3D%222.5%22%20fill%3D%22%23ffffff%22%2F%3E%3Ccircle%20cx%3D%2232%22%20cy%3D%2232%22%20r%3D%222.5%22%20fill%3D%22%23e8e8e8%22%2F%3E%3C%2Fsvg%3E" />
<link rel="alternate" type="application/rss+xml" title="{esc(SITE['title'])}" href="{esc(SITE['url'])}/feed.xml" />
{FONTS}
<style>{CSS}</style>
</head>
<body>
<nav>
  <a class="nav-name" href="{pre}index.html">{esc(SITE['title'])}</a>
  <ul>
    <li><a href="{pre}index.html">This Week</a></li>
    <li><a href="{pre}archive/index.html">Archive</a></li>
    <li><a href="https://danberte.com">danberte.com</a></li>
  </ul>
</nav>
<main>
{body}
</main>
<footer>© {datetime.date.today().year} {esc(SITE['author'])} &nbsp;·&nbsp; curated weekly &nbsp;·&nbsp; <a href="https://danberte.com">danberte.com</a> &nbsp;·&nbsp; <a href="{esc(SITE['url'])}/feed.xml">RSS</a></footer>
</body>
</html>"""

def render_entry(e, rank, all_by_id):
    topics = "".join(f'<span class="topic-pill">{esc(t)}</span>' for t in e.get("topics", []))
    if e.get("sample"):
        topics += '<span class="topic-pill sample">sample</span>'
    rel = ""
    rel_ids = [r for r in e.get("related", []) if r in all_by_id]
    if rel_ids:
        names = " · ".join(esc(trunc(all_by_id[r]["title"], 60)) for r in rel_ids)
        rel = f'<span class="related-note">↔ overlaps: {names}</span>'
    if e.get("score") is None:
        score = '<span class="score pending">—</span>'
    else:
        score = f'<span class="score">{e["score"]:.1f}</span>'
    posted = e.get("posted") or e.get("added")
    take = f'<span class="entry-take"><span class="take-label">Dan\'s take</span>{esc(e["take"])}</span>' if e.get("take") else ""
    featured = e.get("featured") is True
    cls = "entry featured" if featured else "entry"
    flabel = '<span class="featured-label"><span class="topic-pill">Featured</span></span>\n    ' if featured else ""
    return f"""<a class="{cls}" href="{esc(e['url'])}" target="_blank" rel="noopener">
  <span class="rank">{rank:02d}</span>
  <span>
    {flabel}<span class="entry-title">{esc(e['title'])}</span>
    <span class="entry-blurb">{esc(e['blurb'])}</span>
    {take}
    <span class="entry-topics">{topics}</span>{rel}
  </span>
  <span class="entry-meta">
    <span class="src">{esc(e['source'])} · {esc(e['author'])} · {weekday(posted)}</span>
    {score}
  </span>
</a>"""

def rank_entries(entries):
    # Featured entries first, then by score (highest first); unscored entries last.
    return sorted(entries, key=lambda e: (e.get("featured") is not True,
                                          e.get("score") is None, -(e.get("score") or 0)))

def render_week_body(week_iso, entries, all_by_id, is_current):
    entries = rank_entries(entries)
    rows = "\n".join(render_entry(e, i + 1, all_by_id) for i, e in enumerate(entries))
    label = "This Week" if is_current else "Archived Week"
    tldr = DATA.get("weeks", {}).get(week_iso, {}).get("tldr", "")
    tldr_html = (f'\n  <p class="tldr-label">Executive summary</p>'
                 f'\n  <p class="tldr">{bold_md(esc(tldr))}</p>') if tldr else ""
    md_link_html = f'\n  <p class="md-download"><a href="/archive/{week_iso}.md" download>Download this week (Markdown)</a></p>'
    return f"""<section class="masthead">
  <p class="week-label">{esc(label)} — {esc(fmt_week(week_iso))} · {len(entries)} signals</p>{tldr_html}{md_link_html}
</section>
<section>
  <p class="section-label">Ranked by impact on agentic workflows, browsers and the wider ecosystem</p>
  <div class="item-list">
{rows}
  </div>
</section>"""

def render_week_markdown(week_iso, entries):
    entries = rank_entries(entries)
    tldr = DATA.get("weeks", {}).get(week_iso, {}).get("tldr", "")
    lines = [f"# {SITE['title']} — {fmt_week(week_iso)}", ""]
    if tldr:
        lines += ["## Executive summary", "", tldr, ""]
    lines += [f"## Signals ({len(entries)})", ""]
    for i, e in enumerate(entries, 1):
        score = f"{e['score']:.1f}" if e.get("score") is not None else "pending"
        posted = e.get("posted") or e.get("added")
        star = "★ Featured · " if e.get("featured") is True else ""
        lines.append(f"### {star}{i}. {e['title']} — {score}")
        lines.append("")
        lines.append(f"*{e['source']} · {e['author']} · {weekday(posted)}*")
        lines.append("")
        lines.append(e["blurb"])
        if e.get("take"):
            lines.append("")
            lines.append(f"> Dan's take: {e['take']}")
        lines.append("")
        lines.append(e["url"])
        lines.append("")
        lines.append("---")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"

def xml_esc(s):
    # XML element text: escape only the XML specials; leave apostrophes and
    # quotes literal (html.escape's &#x27; breaks some strict RSS parsers).
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def rfc822(date_iso):
    d = datetime.date.fromisoformat(date_iso)
    return d.strftime("%a, %d %b %Y 12:00:00 +0000")

def build_feed(entries):
    items = []
    for wk, meta in (DATA.get("weeks") or {}).items():
        if meta.get("tldr"):
            items.append({
                "title": f"Executive summary — {fmt_week(wk)}",
                "link": f"{SITE['url']}/archive/{wk}.html",
                "guid": f"{SITE['url']}/archive/{wk}.html",
                "date": wk,
                "desc": meta["tldr"],
                "cats": ["executive summary"],
            })
    for e in entries:
        if e.get("status") == "pending":
            continue
        score = f"Score {e['score']:.1f} — " if e.get("score") is not None else ""
        items.append({
            "title": e["title"],
            "link": e["url"],
            "guid": f"{SITE['url']}/archive/{e['week']}.html#{e['id']}",
            "date": e.get("added") or e.get("posted"),
            "desc": score + e.get("blurb", ""),
            "cats": e.get("topics", []),
        })
    items.sort(key=lambda i: i["date"], reverse=True)
    items = items[:60]
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%a, %d %b %Y %H:%M:%S +0000")
    parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>',
        f"<title>{xml_esc(SITE['title'])}</title>",
        f"<link>{xml_esc(SITE['url'])}</link>",
        f"<description>{xml_esc(SITE['subtitle'])}</description>",
        "<language>en-us</language>",
        f"<lastBuildDate>{now}</lastBuildDate>",
        f'<atom:link href="{xml_esc(SITE["url"])}/feed.xml" rel="self" type="application/rss+xml" />',
    ]
    for i in items:
        cats = "".join(f"<category>{xml_esc(c)}</category>" for c in i["cats"])
        parts.append(
            f"<item><title>{xml_esc(i['title'])}</title><link>{xml_esc(i['link'])}</link>"
            f'<guid isPermaLink="false">{xml_esc(i["guid"])}</guid>'
            f"<pubDate>{rfc822(i['date'])}</pubDate>{cats}"
            f"<description>{xml_esc(i['desc'])}</description></item>"
        )
    parts.append("</channel></rss>")
    (ROOT / "feed.xml").write_text("\n".join(parts))

def main():
    entries = DATA["entries"]
    all_by_id = {e["id"]: e for e in entries}
    weeks = collections.defaultdict(list)
    for e in entries:
        weeks[e["week"]].append(e)

    # Current week is derived from today's date, not from the latest signal --
    # weeks run Monday-Sunday, so this is always this week's Monday, even
    # before any signal has been curated for it.
    today = datetime.datetime.now(SITE_TZ).date()
    current = (today - datetime.timedelta(days=today.weekday())).isoformat()
    if current not in weeks:
        weeks[current] = []

    ordered = sorted(weeks.keys(), reverse=True)

    (ROOT / "archive").mkdir(exist_ok=True)

    # current week -> index.html
    (ROOT / "index.html").write_text(page(
        f"{SITE['title']} — {fmt_week(current)}",
        render_week_body(current, weeks[current], all_by_id, True), depth=0))

    # every week (incl. current) also gets a permanent archive page + a downloadable Markdown export
    for wk in ordered:
        (ROOT / "archive" / f"{wk}.html").write_text(page(
            f"{SITE['title']} — {fmt_week(wk)}",
            render_week_body(wk, weeks[wk], all_by_id, wk == current), depth=1))
        (ROOT / "archive" / f"{wk}.md").write_text(render_week_markdown(wk, weeks[wk]))

    # archive index
    rows = []
    for wk in ordered:
        es = weeks[wk]
        if es:
            top = max(es, key=lambda e: e.get("score") or 0)
            note = f'<span class="week-note">Top signal: {esc(trunc(top["title"], 80))}</span>' if top.get("score") else ""
        else:
            note = '<span class="week-note">No signals yet</span>'
        cur = " · current" if wk == current else ""
        rows.append(f"""<a class="week-row" href="{wk}.html">
  <span class="week-title">{esc(fmt_week(wk))}{note}</span>
  <span class="week-meta">{len(es)} signals{cur}</span>
</a>""")
    body = f"""<section class="masthead">
  <h1 class="hero-name">Archive</h1>
  <p class="hero-title">Every week of {esc(SITE['title'])}, preserved for later reference.</p>
</section>
<section>
  <p class="section-label">Weekly editions</p>
  <div class="item-list">
{chr(10).join(rows)}
  </div>
</section>"""
    (ROOT / "archive" / "index.html").write_text(page(f"{SITE['title']} — Archive", body, depth=1))
    build_feed(entries)
    print(f"Built: index.html, archive/index.html, feed.xml, {len(ordered)} week page(s). Current week: {current}")

if __name__ == "__main__":
    main()
