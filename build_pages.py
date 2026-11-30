#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generate static, keyword-targeted SEO landing pages (and sitemap.xml) from
app/data.js. Each page targets one search intent seen in Search Console:

  /oz-lotto-number-generator    "oz lotto number generator / picker"
  /powerball-number-generator   "powerball generator australia"
  /oz-lotto-hot-cold-numbers    "oz lotto hot numbers / most common numbers"
  /oz-lotto-statistics          "oz lotto stats / statistics"
  /powerball-hot-cold-numbers   "powerball hot numbers / most common numbers"
  /powerball-statistics         "powerball stats / statistics australia"
  /oz-lotto-results             "oz lotto results" hub (every current-format draw)
  /powerball-results            "powerball results" hub
  /oz-lotto/results/<draw>      one page per draw: numbers, dividends, number stats
  /powerball/results/<draw>

All numbers on the pages are computed from the real draw history at build
time, so the pages refresh whenever update_data.py rebuilds data.js.
Run: python build_pages.py   (also called automatically by build_data.py)
"""
import csv, json, os, html
from collections import Counter
from itertools import combinations
from datetime import date, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.join(HERE, "app")
SITE = "https://www.ozlottostats.app"

HIST = os.path.join(HERE, "history_results")

PAGES = [
    ("oz-lotto-results", "Oz Lotto Results"),
    ("powerball-results", "Powerball Results"),
    ("oz-lotto-number-generator", "Oz Lotto Number Generator"),
    ("powerball-number-generator", "Powerball Number Generator"),
    ("oz-lotto-hot-cold-numbers", "Oz Lotto Hot & Cold Numbers"),
    ("powerball-hot-cold-numbers", "Powerball Hot & Cold Numbers"),
    ("oz-lotto-statistics", "Oz Lotto Statistics"),
    ("powerball-statistics", "Powerball Statistics"),
]

OZ = {
    "key": "ozlotto", "name": "Oz Lotto", "slug": "oz-lotto", "day": "Tuesday",
    "extra_label": "Supplementary", "extra_cls": "extra",
    "format": "7 main numbers from 1–47 plus 3 supplementary numbers",
    "format_short": "7-from-47",
    "odds": "1 in 62,891,499",
    # CSV columns: 0 draw#, 3-9 main, 10-12 supp, then 4 cols per division from 13
    "csv": "australia_oz_lotto_tuesday_results_1994_to_2026_full.csv",
    "div_start": 13, "divisions": [
        "7 winning numbers", "6 winning numbers + 1 supplementary", "6 winning numbers",
        "5 winning numbers + 1 supplementary", "5 winning numbers", "4 winning numbers",
        "3 winning numbers + 1 supplementary"],
    # official odds per division, 1 standard game (thelott.com)
    "div_odds": ["62,891,499", "2,994,834", "242,825", "26,271", "4,497", "182", "71"],
}
PB = {
    "key": "powerball", "name": "Powerball", "slug": "powerball", "day": "Thursday",
    "extra_label": "Powerball", "extra_cls": "pb",
    "format": "7 main numbers from 1–35 plus a Powerball from 1–20",
    "format_short": "7-from-35 plus Powerball",
    "odds": "1 in 134,490,400",
    # CSV columns: 0 draw#, 3-9 main, 10 powerball, then 4 cols per division from 11
    "csv": "australia_powerball_results_1996_to_2026_full.csv",
    "div_start": 11, "divisions": [
        "7 winning numbers + Powerball", "7 winning numbers", "6 winning numbers + Powerball",
        "6 winning numbers", "5 winning numbers + Powerball", "4 winning numbers + Powerball",
        "5 winning numbers", "3 winning numbers + Powerball", "2 winning numbers + Powerball"],
    # official odds per division, 1 standard game (thelott.com)
    "div_odds": ["134,490,400", "7,078,443", "686,176", "36,115", "16,943",
                 "1,173", "892", "188", "66"],
}

e = html.escape


# ---------------------------------------------------------------- data / stats
def load_data():
    s = open(os.path.join(APP, "data.js"), encoding="utf-8").read()
    return json.loads(s[s.index("=") + 1:].strip().rstrip(";"))


def _num(v):
    try:
        return float(v)
    except (ValueError, TypeError):
        return None


def load_prizes(g):
    """draw number -> [(winners, prize per winner, prize pool), ...] per division."""
    out = {}
    with open(os.path.join(HIST, g["csv"]), encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))
    for r in rows[1:]:
        try:
            n = int(float(r[0]))
        except (ValueError, IndexError):
            continue
        divs = []
        for k in range(len(g["divisions"])):
            c = g["div_start"] + 4 * k
            if c + 3 >= len(r):
                break
            w, pool, amt = _num(r[c]), _num(r[c + 2]), _num(r[c + 3])
            if w is None:
                break
            divs.append((int(w), amt, pool))
        if len(divs) == len(g["divisions"]):
            out[n] = divs
    return out


def stats(game):
    draws = game["draws"]            # newest first
    mx = game["rules"]["mainMax"]
    freq = Counter(n for d in draws for n in d["main"])
    allfreq = [(n, freq.get(n, 0)) for n in range(1, mx + 1)]
    by_freq = sorted(allfreq, key=lambda x: (-x[1], x[0]))
    recent = draws[:20]
    rfreq = Counter(n for d in recent for n in d["main"])
    hot = sorted(((n, rfreq.get(n, 0)) for n in range(1, mx + 1)),
                 key=lambda x: (-x[1], x[0]))
    gap = {}
    for n in range(1, mx + 1):
        gap[n] = next((i for i, d in enumerate(draws) if n in d["main"]), len(draws))
    cold = sorted(gap.items(), key=lambda x: (-x[1], x[0]))
    pairs = Counter(p for d in draws for p in combinations(sorted(d["main"]), 2))
    sums = [sum(d["main"]) for d in draws]
    odd = Counter(sum(1 for n in d["main"] if n % 2) for d in draws)
    extra = Counter(n for d in draws for n in d["extra"])
    emx = game["rules"]["extraMax"]
    rextra = Counter(n for d in recent for n in d["extra"])
    extra_hot = sorted(((n, rextra.get(n, 0)) for n in range(1, emx + 1)), key=lambda x: (-x[1], x[0]))
    extra_gap = {n: next((i for i, d in enumerate(draws) if n in d["extra"]), len(draws))
                 for n in range(1, emx + 1)}
    extra_cold = sorted(extra_gap.items(), key=lambda x: (-x[1], x[0]))
    return {
        "draws": draws, "n": len(draws), "max": mx,
        "first": draws[-1]["date"], "last": draws[0]["date"],
        "freq": dict(allfreq), "by_freq": by_freq, "hot": hot, "cold": cold,
        "pairs": pairs.most_common(10),
        "sum_avg": sum(sums) / len(sums), "sum_min": min(sums), "sum_max": max(sums),
        "odd": odd, "extra": extra, "extra_hot": extra_hot, "extra_cold": extra_cold,
        "expected": len(draws) * 7 / mx,
    }


def fmt_date(iso):
    d = datetime.strptime(iso, "%Y-%m-%d")
    return f"{d.day} {d.strftime('%b %Y')}"


def fmt_long(iso):
    d = datetime.strptime(iso, "%Y-%m-%d")
    return f"{d.strftime('%A')} {d.day} {d.strftime('%B %Y')}"


def money(x):
    return f"${x:,.2f}"


def draw_url(g, n):
    return f"/{g['slug']}/results/{n}"


# ---------------------------------------------------------------- html bits
def balls(nums, cls="main"):
    return '<span class="balls">' + "".join(f'<span class="ball sm {cls}">{n}</span>' for n in nums) + "</span>"


def table(head, rows):
    h = "".join(f"<th>{c}</th>" for c in head)
    b = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<div class="tblwrap"><table class="lp-table"><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>'


def faq_html(faqs):
    return '<div class="faq">' + "".join(f"<h3>{e(q)}</h3><p>{e(a)}</p>" for q, a in faqs) + "</div>"


def faq_ld(faqs):
    return {"@context": "https://schema.org", "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": q,
                            "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]}


def generator_widget(game, st, pb):
    """Inline client-side generator. Random mode uses crypto.getRandomValues;
    'frequency' mode weights each number by its all-time draw count."""
    cfg = {"max": st["max"], "pick": 7,
           "w": [st["freq"][n] for n in range(1, st["max"] + 1)],
           "pb": 20 if pb else 0}
    return f"""
<div class="card lp-gen">
  <div class="controls">
    <div><label for="g-mode">Method</label>
      <select id="g-mode">
        <option value="random">Pure random (every number equally likely)</option>
        <option value="freq">Weighted by all-time frequency</option>
        <option value="cold">Weighted toward least-drawn numbers</option>
      </select></div>
    <div><label for="g-lines">Lines</label>
      <select id="g-lines"><option>1</option><option selected>5</option><option>10</option><option>18</option></select></div>
    <div><button class="act" id="g-go">Generate numbers</button></div>
  </div>
  <div id="g-out" class="lp-out" aria-live="polite"></div>
  <p class="hint">Numbers are generated in your browser. No method changes your odds — every combination is equally likely.</p>
</div>
<script>
(function(){{
  var C={json.dumps(cfg)};
  function rnd(){{var a=new Uint32Array(1);crypto.getRandomValues(a);return a[0]/4294967296;}}
  function pick(k,max,w){{var pool=[],out=[];for(var i=1;i<=max;i++)pool.push(i);
    while(out.length<k){{var tot=0,j;for(j=0;j<pool.length;j++)tot+=w?w[pool[j]-1]:1;
      var r=rnd()*tot;for(j=0;j<pool.length;j++){{r-=w?w[pool[j]-1]:1;if(r<0)break;}}
      if(j>=pool.length)j=pool.length-1;out.push(pool.splice(j,1)[0]);}}
    return out.sort(function(a,b){{return a-b;}});}}
  function weights(m){{if(m==='freq')return C.w;if(m==='cold'){{var mx=Math.max.apply(null,C.w);
    return C.w.map(function(x){{return mx-x+1;}});}}return null;}}
  function go(){{var m=document.getElementById('g-mode').value,n=+document.getElementById('g-lines').value,h='';
    for(var i=0;i<n;i++){{var line=pick(C.pick,C.max,weights(m));
      h+='<div class="lp-line"><span class="lp-idx">'+(i+1)+'</span>'+line.map(function(x){{return '<span class="ball main">'+x+'</span>';}}).join('');
      if(C.pb)h+='<span class="lp-plus">PB</span><span class="ball pb">'+(1+Math.floor(rnd()*C.pb))+'</span>';
      h+='</div>';}}
    document.getElementById('g-out').innerHTML=h;}}
  document.getElementById('g-go').onclick=go;go();
}})();
</script>"""


def page(slug, title, desc, h1, intro, body, faqs, updated, trail=None, sub=None):
    """trail: extra breadcrumb levels [(name, path)] between Home and this page."""
    url = f"{SITE}/{slug}"
    cur = ' aria-current="page"'
    nav = " · ".join(
        f'<a href="/{s}"{cur if s == slug else ""}>{e(n)}</a>' for s, n in PAGES)
    levels = [("Home", "/")] + (trail or []) + [(h1, "/" + slug)]
    crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": nm, "item": SITE + pth}
        for i, (nm, pth) in enumerate(levels)]}
    faq_ld_tag = f'<script type="application/ld+json">{json.dumps(faq_ld(faqs))}</script>' if faqs else ""
    faq_sec = f"""<section class="seo-content card">
    <h2>Frequently asked questions</h2>
    {faq_html(faqs)}
  </section>""" if faqs else ""
    sub = sub or f"Updated {fmt_date(updated)} · based on real past draws"
    crumb_html = " › ".join(f'<a href="{pth}">{e(nm)}</a>' for nm, pth in levels[:-1]) + f" › {e(h1)}"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<!-- Auto-generated by build_pages.py — do not edit by hand. -->
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}" />
<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1" />
<meta name="theme-color" content="#0f1220" />
<link rel="canonical" href="{url}" />
<meta property="og:type" content="website" />
<meta property="og:site_name" content="Oz Lotto Stats" />
<meta property="og:title" content="{e(title)}" />
<meta property="og:description" content="{e(desc)}" />
<meta property="og:url" content="{url}" />
<meta property="og:image" content="{SITE}/og-image.svg" />
<meta property="og:locale" content="en_AU" />
<meta name="twitter:card" content="summary_large_image" />
<link rel="icon" href="/favicon.svg" type="image/svg+xml" />
<link rel="stylesheet" href="/style.css" />
<script type="application/ld+json">{json.dumps(crumbs)}</script>
{faq_ld_tag}
</head>
<body>
<header>
  <div>
    <a class="lp-home" href="/">🎲 Oz Lotto Stats</a>
    <div class="sub">Free Oz Lotto &amp; Powerball statistics &amp; number generator</div>
  </div>
</header>
<nav class="lp-nav"><a href="/">Full simulator</a> · {nav}</nav>
<main class="lp">
  <p class="lp-crumbs">{crumb_html}</p>
  <h1>{e(h1)}</h1>
  <p class="hint">{sub}</p>
  <div class="disclaimer">⚠️ Every draw is an independent random event — past results <strong>cannot</strong> predict the future. For entertainment only; never use this for betting decisions.</div>
  <div class="seo-content card">{intro}</div>
  {body}
  {faq_sec}
  <section class="seo-content card">
    <h2>More free tools</h2>
    <ul class="lp-links">
      <li><a href="/">Full Oz Lotto &amp; Powerball simulator</a> — predict, generate and validate numbers against every past draw, with an honest backtest.</li>
      {"".join(f'<li><a href="/{s}">{e(n)}</a></li>' for s, n in PAGES if s != slug)}
    </ul>
  </section>
</main>
<footer class="site-footer">
  <p class="foot-strong">⚠️ For 18+ only. Lotteries are gambling — you can lose money, and no method improves your odds. Need help? <a href="https://www.gamblinghelponline.org.au" target="_blank" rel="noopener">Gambling Help Online</a> · 1800 858 858 (Australia, free, 24/7).</p>
  <p>Independent project — not affiliated with, authorised by, or endorsed by The Lott, Lotterywest or the Lottery Corporation. “Oz Lotto” and “Powerball” are trademarks of their respective owners. Always rely on the officially published results.</p>
</footer>
<script defer src="/_vercel/insights/script.js"></script>
</body>
</html>
"""


# ---------------------------------------------------------------- pages
def recent_rows(st, extra_label, n=10):
    g = PB if extra_label == "Powerball" else OZ
    return [(fmt_date(d["date"]), f'<a href="{draw_url(g, d["n"])}">{d["n"]}</a>', balls(sorted(d["main"])),
             balls(sorted(d["extra"]), g["extra_cls"]))
            for d in st["draws"][:n]]


def build_oz_generator(oz):
    top = oz["by_freq"]
    intro = f"""
<p>Use this <strong>free Oz Lotto number generator</strong> to pick 7 numbers from 1–47 for Tuesday’s Oz Lotto draw. Choose pure random lines, or lines weighted by how often each number has actually been drawn across the last <strong>{oz['n']} Oz Lotto draws</strong> ({fmt_date(oz['first'])} – {fmt_date(oz['last'])}).</p>
<p>This is an independent number picker, not the official Oz Lotto “Quick Pick”. You still need to enter your numbers through an authorised outlet or The Lott.</p>"""
    body = generator_widget(None, oz, pb=False) + f"""
<section class="seo-content card">
  <h2>How the Oz Lotto number picker works</h2>
  <p><strong>Pure random</strong> gives every number from 1 to 47 the same chance, exactly like the real draw machine. <strong>Weighted by frequency</strong> slightly favours numbers that have come up more often (for example {top[0][0]} has been drawn {top[0][1]} times, versus an average of {oz['expected']:.0f}). <strong>Weighted toward least-drawn</strong> does the opposite. All three methods have identical odds of winning: 1 in 62,891,499 for Division 1.</p>
  <h2>Most drawn Oz Lotto numbers</h2>
  <p>The 10 most common Oz Lotto main numbers in the current 7-from-47 format:</p>
  {table(["Number", "Times drawn"], [(balls([n]), c) for n, c in top[:10]])}
  <p>See the full breakdown on the <a href="/oz-lotto-hot-cold-numbers">Oz Lotto hot &amp; cold numbers</a> page.</p>
</section>"""
    faqs = [
        ("Is this the official Oz Lotto number generator?",
         "No. This is a free, independent number generator. The official Quick Pick is only available from The Lott and authorised outlets. You can use the numbers generated here when filling in your own ticket."),
        ("How many numbers do I pick in Oz Lotto?",
         "You pick 7 numbers from 1 to 47. Each draw also produces 3 supplementary numbers, which count toward the lower prize divisions."),
        ("Does a number generator improve my chances of winning Oz Lotto?",
         "No. Every combination has exactly the same chance — 1 in 62,891,499 for Division 1. A generator is simply a quick, unbiased way to choose numbers."),
        ("When is Oz Lotto drawn?",
         "Oz Lotto is drawn every Tuesday evening, Australian Eastern time."),
    ]
    return page("oz-lotto-number-generator",
                "Oz Lotto Number Generator – Free Random 7-Number Picker (1–47)",
                "Free Oz Lotto number generator: pick random 7-number lines from 1–47, or weight them by real draw frequency. Includes the most drawn Oz Lotto numbers. Independent tool, not affiliated with The Lott.",
                "Oz Lotto Number Generator", intro, body, faqs, oz["last"])


def build_pb_generator(pb):
    top = pb["by_freq"]
    pbtop = sorted(pb["extra"].items(), key=lambda x: (-x[1], x[0]))
    intro = f"""
<p>This <strong>free Powerball number generator for Australia</strong> picks 7 main numbers from 1–35 plus a Powerball from 1–20 for Thursday’s draw. Generate pure random lines or lines weighted by the real results of the last <strong>{pb['n']} Powerball draws</strong> ({fmt_date(pb['first'])} – {fmt_date(pb['last'])}).</p>
<p>It is an independent picker, not the official Powerball Quick Pick.</p>"""
    body = generator_widget(None, pb, pb=True) + f"""
<section class="seo-content card">
  <h2>Most drawn Powerball numbers</h2>
  <div class="row">
    <div class="grow"><h3>Main numbers (1–35)</h3>
      {table(["Number", "Times drawn"], [(balls([n]), c) for n, c in top[:10]])}</div>
    <div class="grow"><h3>Powerball (1–20)</h3>
      {table(["Powerball", "Times drawn"], [(balls([n], "pb"), c) for n, c in pbtop[:10]])}</div>
  </div>
  <h2>Latest Powerball results</h2>
  {table(["Date", "Draw", "Winning numbers", "Powerball"], recent_rows(pb, "Powerball", 5))}
</section>"""
    faqs = [
        ("How does the Powerball generator work?",
         "It picks 7 different main numbers from 1 to 35 and one Powerball from 1 to 20 in your browser. You can choose pure random lines, or weight the main numbers by how often they have been drawn."),
        ("What are the odds of winning Powerball Division 1?",
         "1 in 134,490,400 — the number of ways to choose 7 from 35, multiplied by 20 Powerball options. No generator or statistic changes this."),
        ("Is this the official Powerball Quick Pick?",
         "No. It is a free, independent tool and is not affiliated with The Lott or the Lottery Corporation."),
        ("When is Powerball drawn in Australia?",
         "Powerball is drawn every Thursday evening, Australian Eastern time."),
    ]
    return page("powerball-number-generator",
                "Powerball Number Generator Australia – Free Random Picker",
                "Free Powerball number generator for Australia: 7 main numbers (1–35) plus a Powerball (1–20). Random or frequency-weighted lines, most drawn numbers and latest results.",
                "Powerball Number Generator (Australia)", intro, body, faqs, pb["last"])


def build_hot_cold(st, g):
    hot, cold, byf = st["hot"], st["cold"], st["by_freq"]
    name, slug = g["name"], g["slug"]
    intro = f"""
<p>These are the current <strong>{name} hot and cold numbers</strong> and the <strong>most common {name} numbers</strong>, calculated from {st['n']} draws in the current {g['format_short']} format, up to the draw on {fmt_date(st['last'])}.</p>
<p><strong>Hot numbers</strong> are the ones drawn most often in the last 20 draws. <strong>Cold numbers</strong> are the ones that have gone the longest without being drawn. Both describe the past only — they do not make any number more or less likely next {g['day']}.</p>"""
    hot_rows = [(balls([n]), c) for n, c in hot[:10]]
    cold_rows = [(balls([n]), f"{gp} draws" if gp < st["n"] else "never") for n, gp in cold[:10]]
    full = [(balls([n]), c, f"{(c - st['expected']) / st['expected'] * 100:+.0f}%")
            for n, c in sorted(st["freq"].items())]
    pb_sec = ""
    if g is PB:
        ph = [(balls([n], "pb"), c) for n, c in st["extra_hot"][:5]]
        pc = [(balls([n], "pb"), f"{gp} draws" if gp < st["n"] else "never") for n, gp in st["extra_cold"][:5]]
        pb_sec = f"""
  <div class="row">
    <div class="grow"><h2>🔥 Hot Powerball numbers (last 20 draws)</h2>{table(["Powerball", "Times drawn"], ph)}</div>
    <div class="grow"><h2>❄️ Cold Powerball numbers</h2>{table(["Powerball", "Not drawn for"], pc)}</div>
  </div>"""
    extra_head = g["extra_label"]
    body = f"""
<section class="seo-content card">
  <div class="row">
    <div class="grow"><h2>🔥 Hot numbers (last 20 draws)</h2>{table(["Number", "Times drawn"], hot_rows)}</div>
    <div class="grow"><h2>❄️ Cold numbers (longest absent)</h2>{table(["Number", "Not drawn for"], cold_rows)}</div>
  </div>{pb_sec}
  <h2>Most common {name} numbers (all draws)</h2>
  <p>Most drawn: {balls([n for n, _ in byf[:7]])}</p>
  <p>Least drawn: {balls([n for n, _ in byf[-7:]])}</p>
  <h2>Full {name} number frequency table</h2>
  <p>Each number would be expected to appear about <strong>{st['expected']:.1f}</strong> times over {st['n']} draws. The last column shows how far each number is above or below that.</p>
  {table(["Number", "Times drawn", "vs expected"], full)}
  <h2>Latest {name} results</h2>
  {table(["Date", "Draw", "Winning numbers", extra_head], recent_rows(st, extra_head, 5))}
  <p>See every draw on the <a href="/{slug}-results">{name} results</a> page. Want to try these numbers? Use the <a href="/{slug}-number-generator">{name} number generator</a>, or check any set of numbers against every past draw in the <a href="/">full simulator</a>.</p>
</section>"""
    faqs = [
        (f"What are the hottest {name} numbers right now?",
         f"Over the last 20 draws the most frequent main numbers are {', '.join(str(n) for n, _ in hot[:5])}. This list changes after every {g['day']} draw."),
        (f"What are the most common {name} numbers of all time?",
         f"In the current {g['format_short']} format the most drawn numbers are {', '.join(str(n) for n, _ in byf[:5])}, and the least drawn are {', '.join(str(n) for n, _ in byf[-5:])}."),
        ("Should I play hot or cold numbers?",
         "It makes no difference to your odds. Each draw is independent, so a number that has been drawn often (hot) or rarely (cold) is exactly as likely as any other to come up next. Believing otherwise is the gambler's fallacy."),
        ("How often is this page updated?",
         f"Automatically after each {g['day']} {name} draw, using public official results."),
    ]
    if g is PB:
        faqs.insert(2, ("What is the most common Powerball number?",
                        f"Over the last 20 draws the most frequent Powerball (1–20) is {st['extra_hot'][0][0]}. "
                        f"Across all {st['n']} current-format draws it is "
                        f"{sorted(st['extra'].items(), key=lambda x: (-x[1], x[0]))[0][0]}."))
    return page(f"{slug}-hot-cold-numbers",
                f"{name} Hot & Cold Numbers – Most Common Numbers (Updated Weekly)",
                f"Current {name} hot and cold numbers and the most common {name} numbers from {st['n']} real draws, with a full frequency table. Updated after every {g['day']} draw.",
                f"{name} Hot & Cold Numbers", intro, body, faqs, st["last"])


def build_statistics(st, g):
    name, slug, xl = g["name"], g["slug"], g["extra_label"]
    odd = st["odd"]
    odd_rows = [(f"{k} odd / {7 - k} even", odd.get(k, 0), f"{odd.get(k, 0) / st['n'] * 100:.1f}%")
                for k in range(8)]
    pair_rows = [(balls(list(p)), c) for p, c in st["pairs"]]
    ext = sorted(st["extra"].items(), key=lambda x: (-x[1], x[0]))
    intro = f"""
<p>Complete <strong>{name} statistics</strong> for Australia, calculated from <strong>{st['n']} draws</strong> in the current format ({g['format']}), from {fmt_date(st['first'])} to {fmt_date(st['last'])}.</p>
<p>Below you will find number frequency, odd/even splits, the most common number pairs, sum ranges and the latest results. For hot and cold numbers see <a href="/{slug}-hot-cold-numbers">{name} hot &amp; cold numbers</a>.</p>"""
    body = f"""
<section class="seo-content card">
  <h2>Key {name} stats</h2>
  {table(["Statistic", "Value"], [
        ("Draws analysed", st["n"]),
        ("Date range", f"{fmt_date(st['first'])} – {fmt_date(st['last'])}"),
        ("Most drawn number", f"{st['by_freq'][0][0]} ({st['by_freq'][0][1]} times)"),
        ("Least drawn number", f"{st['by_freq'][-1][0]} ({st['by_freq'][-1][1]} times)"),
        (f"Most drawn {xl}", f"{ext[0][0]} ({ext[0][1]} times)"),
        ("Average sum of 7 main numbers", f"{st['sum_avg']:.1f}"),
        ("Lowest / highest sum", f"{st['sum_min']} / {st['sum_max']}"),
        ("Division 1 odds", g["odds"]),
    ])}
  <h2>Odd and even number split</h2>
  {table(["Split", "Draws", "Share"], odd_rows)}
  <h2>Most common {name} number pairs</h2>
  <p>Pairs of main numbers drawn together most often:</p>
  {table(["Pair", "Times together"], pair_rows)}
  <h2>Most drawn {xl} numbers</h2>
  <p>{balls([n for n, _ in ext[:10]], g["extra_cls"])}</p>
  <h2>Latest {name} results</h2>
  {table(["Date", "Draw", "Winning numbers", xl], recent_rows(st, xl, 10))}
  <p>Browse every draw on the <a href="/{slug}-results">{name} results</a> page.</p>
</section>"""
    faqs = [
        (f"How many {name} draws are included in these statistics?",
         f"{st['n']} draws in the current {g['format_short']} format, from {fmt_date(st['first'])} to {fmt_date(st['last'])}. Earlier draws used different rules and are excluded."),
        (f"What is the most common odd/even split in {name}?",
         f"{max(odd, key=odd.get)} odd and {7 - max(odd, key=odd.get)} even numbers is the most frequent split so far. Balanced splits are common simply because there are more combinations of them."),
        (f"Can {name} statistics predict the next draw?",
         "No. The statistics describe what has already happened. Every draw is random and independent, so they cannot predict future numbers."),
        ("Where does the data come from?",
         "From public official Australian lottery results, refreshed automatically after each draw. This is an independent project, not affiliated with The Lott."),
    ]
    return page(f"{slug}-statistics",
                f"{name} Statistics Australia – Number Frequency, Pairs & Results",
                f"{name} statistics from {st['n']} real draws: number frequency, odd/even split, most common pairs, sum ranges and latest results. Free and updated after every draw.",
                f"{name} Statistics", intro, body, faqs, st["last"])


# ---------------------------------------------------------------- results
def dividends_table(g, divs):
    rows = []
    for k, (w, amt, pool) in enumerate(divs):
        if k == 0 and w == 0:
            prize = "No winner – jackpots"
        elif w == 0:
            prize = "No winner"
        else:
            prize = money(amt) if amt is not None else "–"
        rows.append((f"Division {k + 1}", e(g["divisions"][k]), f"1 in {g['div_odds'][k]}",
                     f"{w:,}", prize))
    return table(["Division", "To win", "Odds", "Winners", "Prize per winner"], rows)


def results_hub(st, g, prizes):
    name, slug, xl = g["name"], g["slug"], g["extra_label"]
    draws = st["draws"]
    latest = draws[0]
    ld = prizes.get(latest["n"])
    div1 = ""
    if ld:
        w, amt, _ = ld[0]
        div1 = (f"<p><strong>Division 1:</strong> {w} winning entr{'y' if w == 1 else 'ies'}, "
                f"{money(amt)} each.</p>" if w else "<p><strong>Division 1:</strong> no winner — the jackpot rolls over.</p>")
    intro = f"""
<p>The latest <strong>{name} results</strong> and every past {name} draw in the current format ({g['format']}). {name} is drawn every <strong>{g['day']}</strong> night; this page updates automatically the morning after each draw.</p>
<h2>Latest result: draw {latest['n']} – {fmt_long(latest['date'])}</h2>
<p>Winning numbers: {balls(sorted(latest['main']))}</p>
<p>{xl}: {balls(sorted(latest['extra']), g['extra_cls'])}</p>
{div1}
<p><a href="{draw_url(g, latest['n'])}">Full draw {latest['n']} results, dividends and number stats →</a></p>"""
    by_year = {}
    for d in draws:
        by_year.setdefault(d["date"][:4], []).append(d)
    secs = []
    for yr, ds in by_year.items():
        rows = []
        for d in ds:
            p = prizes.get(d["n"])
            j = "–" if not p else ("jackpot" if p[0][0] == 0 else f"{p[0][0]} × {money(p[0][1])}")
            rows.append((fmt_date(d["date"]), f'<a href="{draw_url(g, d["n"])}">{d["n"]}</a>',
                         balls(sorted(d["main"])), balls(sorted(d["extra"]), g["extra_cls"]), j))
        secs.append(f'<h2>{name} results {yr}</h2>' +
                    table(["Date", "Draw", "Winning numbers", xl, "Division 1"], rows))
    body = f"""
<section class="seo-content card">
  {''.join(secs)}
  <p>Looking for patterns? See <a href="/{slug}-hot-cold-numbers">{name} hot &amp; cold numbers</a> and <a href="/{slug}-statistics">{name} statistics</a>.</p>
</section>"""
    faqs = [
        (f"When is {name} drawn?",
         f"{name} is drawn every {g['day']} evening, Australian Eastern time. Results appear here automatically the following morning."),
        (f"What were the latest {name} winning numbers?",
         f"Draw {latest['n']} on {fmt_long(latest['date'])}: {', '.join(str(n) for n in sorted(latest['main']))}, "
         f"{xl.lower()} {', '.join(str(n) for n in sorted(latest['extra']))}."),
        (f"What are the odds of winning {name} Division 1?",
         f"{g['odds']}. Every combination has exactly the same chance in every draw."),
        ("Are these the official results?",
         "They are copied from public official results, but this is an independent site — always confirm your ticket with The Lott or an authorised outlet."),
    ]
    return page(f"{slug}-results",
                f"{name} Results – Latest Draw {latest['n']} ({fmt_date(latest['date'])}) & Past Winning Numbers",
                f"Latest {name} results for draw {latest['n']} on {fmt_long(latest['date'])}, plus winning numbers, {xl.lower()} numbers and Division 1 winners for all {st['n']} draws since {fmt_date(st['first'])}.",
                f"{name} Results", intro, body, faqs, st["last"])


def draw_page(st, g, i, prizes):
    name, slug, xl = g["name"], g["slug"], g["extra_label"]
    draws = st["draws"]
    d = draws[i]
    main, extra = sorted(d["main"]), sorted(d["extra"])
    older = draws[i + 1:]
    newer = draws[i - 1] if i > 0 else None
    prev = older[0] if older else None
    when = fmt_long(d["date"])

    # per-number context as of this draw (unique content per page)
    rows = []
    for n in main:
        times = sum(1 for x in draws[i:] if n in x["main"])
        gap = next((k for k, x in enumerate(older) if n in x["main"]), None)
        last = ("first time in the current format" if gap is None
                else ("also drawn in the previous draw" if gap == 0
                      else f"{gap + 1} draws earlier ({fmt_date(older[gap]['date'])})"))
        rows.append((balls([n]), times, last))
    odd = sum(1 for n in main if n % 2)
    half = st["max"] // 2
    low = sum(1 for n in main if n <= half)
    consec = sum(1 for a, b in zip(main, main[1:]) if b == a + 1)
    repeats = sorted(set(main) & set(prev["main"])) if prev else []
    facts = [
        ("Sum of the 7 winning numbers", f"{sum(main)} (average across all draws: {st['sum_avg']:.0f})"),
        ("Odd / even", f"{odd} odd, {7 - odd} even"),
        (f"Low (1–{half}) / high ({half + 1}–{st['max']})", f"{low} low, {7 - low} high"),
        ("Consecutive pairs", consec),
        ("Repeated from previous draw", ", ".join(map(str, repeats)) if repeats else "none"),
    ]

    divs = prizes.get(d["n"])
    div_sec = ""
    if divs:
        w1 = divs[0][0]
        headline = (f"There {'was' if w1 == 1 else 'were'} <strong>{w1} Division 1 winning entr{'y' if w1 == 1 else 'ies'}</strong>, each winning <strong>{money(divs[0][1])}</strong>."
                    if w1 else "There was <strong>no Division 1 winner</strong>, so the jackpot rolled over to the next draw.")
        total = sum(w for w, _, _ in divs)
        div_sec = f"""
  <h2>Prize dividends – draw {d['n']}</h2>
  <p>{headline} Across all divisions there were {total:,} winning entries.</p>
  {dividends_table(g, divs)}
  <p class="hint">Winner counts are national. Prize amounts may be revised by the lottery operator; always check your ticket officially.</p>"""

    pn = []
    if prev:
        pn.append(f'<a href="{draw_url(g, prev["n"])}">← Draw {prev["n"]} ({fmt_date(prev["date"])})</a>')
    pn.append(f'<a href="/{slug}-results">All {name} results</a>')
    if newer:
        pn.append(f'<a href="{draw_url(g, newer["n"])}">Draw {newer["n"]} ({fmt_date(newer["date"])}) →</a>')

    intro = f"""
<p>{name} draw <strong>{d['n']}</strong> was held on <strong>{when}</strong>.</p>
<h2>Winning numbers</h2>
<p>{balls(main)}</p>
<h2>{xl} number{'s' if len(extra) > 1 else ''}</h2>
<p>{balls(extra, g['extra_cls'])}</p>"""
    body = f"""
<section class="seo-content card">{div_sec}
  <h2>About these numbers</h2>
  <p>How often each winning number had been drawn up to and including this draw (current format only), and when it last appeared before it:</p>
  {table(["Number", "Times drawn so far", "Previously drawn"], rows)}
  {table(["Draw fact", "Value"], facts)}
  <p class="lp-pn">{' · '.join(pn)}</p>
</section>"""
    slug_d = draw_url(g, d["n"])[1:]
    num_txt = ", ".join(map(str, main))
    return page(slug_d,
                f"{name} Results Draw {d['n']} – {when}",
                f"{name} draw {d['n']} results for {when}: winning numbers {num_txt}, {xl.lower()} {', '.join(map(str, extra))}. Prize dividends, winners and number stats.",
                f"{name} Draw {d['n']} Results", intro, body, None, d["date"],
                trail=[(f"{name} Results", f"/{slug}-results")],
                sub=f"{when} · official results, independently published")


# ---------------------------------------------------------------- sitemap / main
def write_sitemap(entries):
    """entries: [(path, lastmod, priority)]"""
    body = "".join(
        f"  <url>\n    <loc>{SITE}/{s}</loc>\n    <lastmod>{lm}</lastmod>\n"
        f"    <priority>{p}</priority>\n  </url>\n"
        for s, lm, p in entries)
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + body + "</urlset>\n")
    with open(os.path.join(APP, "sitemap.xml"), "w", encoding="utf-8", newline="\n") as f:
        f.write(xml)


def write(rel, content):
    path = os.path.join(APP, *rel.split("/")) + ".html"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


def main():
    data = load_data()
    oz, pb = stats(data["ozlotto"]), stats(data["powerball"])
    latest = max(oz["last"], pb["last"])
    out = {
        "oz-lotto-results": results_hub(oz, OZ, load_prizes(OZ)),
        "powerball-results": results_hub(pb, PB, load_prizes(PB)),
        "oz-lotto-number-generator": build_oz_generator(oz),
        "powerball-number-generator": build_pb_generator(pb),
        "oz-lotto-hot-cold-numbers": build_hot_cold(oz, OZ),
        "powerball-hot-cold-numbers": build_hot_cold(pb, PB),
        "oz-lotto-statistics": build_statistics(oz, OZ),
        "powerball-statistics": build_statistics(pb, PB),
    }
    for slug, content in out.items():
        write(slug, content)
    entries = [("", latest, "1.0")] + [(s, latest, "0.9" if s.endswith("-results") else "0.8") for s in out]

    n_draw = 0
    for st, g in ((oz, OZ), (pb, PB)):
        prizes = load_prizes(g)
        draws = st["draws"]
        for i, d in enumerate(draws):
            write(draw_url(g, d["n"])[1:], draw_page(st, g, i, prizes))
            # page changes once more when the next draw's link is added
            lm = draws[i - 1]["date"] if i > 0 else d["date"]
            entries.append((draw_url(g, d["n"])[1:], lm, "0.6"))
            n_draw += 1
    write_sitemap(entries)
    print(f"Wrote {len(out)} landing pages + {n_draw} draw pages + sitemap.xml ({len(entries)} URLs)")


if __name__ == "__main__":
    main()
