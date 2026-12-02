#!/usr/bin/env python3
"""Build blog article pages: .content/blog/*.md -> blog/<slug>.html

Standard library only. Reuses the page shell (head, header, footer, floating
WhatsApp button, mobile bottom bar) from services.html.
Run: python .content/build_blog.py
"""
import html
import json
import re
import urllib.parse
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / ".content" / "blog"
OUT = ROOT / "blog"
SITE = "https://sevafencingcontractor.github.io/sevafencing-website"
PHONE_TEL = "+917888000266"
WA = "917888000266"

INACTIVE_NAV = "text-sm text-on-surface-variant hover:text-on-surface uppercase tracking-wider transition-colors py-2"
ACTIVE_NAV = "uppercase tracking-wider transition-colors py-2 text-primary border-b-2 border-primary font-semibold"
MOB_INACTIVE = "block py-3 uppercase tracking-wider text-sm text-on-surface-variant hover:text-primary"
MOB_ACTIVE = "block py-3 uppercase tracking-wider text-sm text-primary font-semibold"


def esc(s):
    return html.escape(s, quote=True)


# ---------------------------------------------------------------- front matter
def parse_md_file(path):
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", text, re.S)
    if not m:
        raise ValueError(f"No front matter in {path}")
    fm_text, body = m.group(1), m.group(2)
    meta, sources, in_sources = {}, [], False
    for line in fm_text.splitlines():
        if not line.strip():
            continue
        if in_sources and re.match(r"^\s+-\s", line):
            parts = [p.strip() for p in re.sub(r"^\s+-\s", "", line).split("|")]
            # title may itself contain "|" in theory: take last three as outlet/date/url
            if len(parts) >= 4:
                title = " | ".join(parts[:-3])
                outlet, dt, url = parts[-3], parts[-2], parts[-1]
            else:
                title, outlet, dt, url = (parts + ["", "", "", ""])[:4]
            sources.append({"title": title, "outlet": outlet, "date": dt, "url": url})
            continue
        in_sources = False
        key, _, val = line.partition(":")
        key = key.strip()
        if key == "sources":
            in_sources = True
            continue
        meta[key] = val.strip()
    meta["sources"] = sources
    meta["body"] = body
    return meta


# ---------------------------------------------------------------- markdown
def inline(text):
    """Escape HTML then apply links, bold, italic."""
    out, pos = [], 0
    # handle links first on raw text so URLs are escaped separately
    for m in re.finditer(r"\[([^\]]+)\]\(([^)\s]+)\)", text):
        out.append(_emph(esc(text[pos:m.start()])))
        url = m.group(2)
        ext = url.startswith("http")
        attrs = ' target="_blank" rel="noopener noreferrer nofollow"' if ext else ""
        out.append(f'<a href="{esc(url)}" class="text-primary underline underline-offset-2 hover:text-primary-hover"{attrs}>{_emph(esc(m.group(1)))}</a>')
        pos = m.end()
    out.append(_emph(esc(text[pos:])))
    return "".join(out)


def _emph(s):
    s = re.sub(r"\*\*(.+?)\*\*", r'<strong class="text-on-surface font-semibold">\1</strong>', s)
    s = re.sub(r"(?<![\*\w])\*(?!\s)(.+?)(?<!\s)\*(?![\*\w])", r"<em>\1</em>", s)
    return s


def md_to_html(md):
    lines = md.strip("\n").splitlines()
    out, para, lst = [], [], None  # lst = ("ul"|"ol", [items])

    def flush_para():
        if para:
            out.append('<p class="text-on-surface-variant leading-relaxed mb-5">' + inline(" ".join(para)) + "</p>")
            para.clear()

    def flush_list():
        nonlocal lst
        if lst:
            kind, items = lst
            if kind == "ul":
                lis = "".join(
                    '<li class="flex gap-3"><span class="mt-2 w-1.5 h-1.5 bg-primary shrink-0" aria-hidden="true"></span><span>' + inline(i) + "</span></li>"
                    for i in items)
                out.append('<ul class="space-y-3 mb-6 text-on-surface-variant leading-relaxed">' + lis + "</ul>")
            else:
                lis = "".join('<li class="pl-1">' + inline(i) + "</li>" for i in items)
                out.append('<ol class="list-decimal marker:text-primary marker:font-semibold pl-6 space-y-3 mb-6 text-on-surface-variant leading-relaxed">' + lis + "</ol>")
            lst = None

    for raw in lines:
        line = raw.rstrip()
        if not line.strip():
            flush_para(); flush_list(); continue
        m = re.match(r"^(#{2,3})\s+(.*)$", line)
        if m:
            flush_para(); flush_list()
            if len(m.group(1)) == 2:
                out.append('<h2 class="font-headline font-bold text-2xl sm:text-3xl uppercase tracking-wide text-on-surface border-l-4 border-primary pl-4 mt-12 mb-5">' + inline(m.group(2)) + "</h2>")
            else:
                out.append('<h3 class="font-headline font-semibold text-xl uppercase tracking-wide text-on-surface border-l-2 border-primary pl-3 mt-8 mb-4">' + inline(m.group(2)) + "</h3>")
            continue
        m = re.match(r"^\s*[-*]\s+(.*)$", line)
        if m:
            flush_para()
            if lst and lst[0] != "ul":
                flush_list()
            lst = lst or ("ul", [])
            lst[1].append(m.group(1)); continue
        m = re.match(r"^\s*\d+[.)]\s+(.*)$", line)
        if m:
            flush_para()
            if lst and lst[0] != "ol":
                flush_list()
            lst = lst or ("ol", [])
            lst[1].append(m.group(1)); continue
        if lst and raw.startswith("  "):  # continuation of list item
            lst[1][-1] += " " + line.strip(); continue
        flush_list()
        para.append(line.strip())
    flush_para(); flush_list()
    return "\n".join(out)


def plain_words(md):
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", md)
    t = re.sub(r"[#*_>`-]", " ", t)
    return len(t.split())


# ---------------------------------------------------------------- shell
def prefix_relative(fragment):
    def fix(m):
        attr, q, val = m.group(1), m.group(2), m.group(3)
        if re.match(r"^(https?:|tel:|mailto:|#|/|\.\./|data:|javascript:)", val) or val == "":
            return m.group(0)
        return f"{attr}={q}../{val}{q}"
    return re.sub(r'\b(href|src)=(["\'])([^"\']*)\2', fix, fragment)


def load_shell():
    s = (ROOT / "services.html").read_text(encoding="utf-8")
    head = re.search(r"<head>(.*?)</head>", s, re.S).group(1)
    header = re.search(r"<header\b.*?</header>", s, re.S).group(0)
    bottom_bar = re.search(r'<div class="md:hidden fixed bottom-0.*?</div>', s, re.S).group(0)
    footer = re.search(r"<footer\b.*?</footer>", s, re.S).group(0)
    float_wa = re.search(r'<a aria-label="Chat on WhatsApp".*?</a>', s, re.S).group(0)
    body_open = re.search(r"<body[^>]*>", s).group(0)
    html_open = re.search(r"<html[^>]*>", s).group(0)

    # keep only the shared bits of <head>: drop title, description, icon (re-added per page)
    head = re.sub(r"<title>.*?</title>", "", head, flags=re.S)
    head = re.sub(r'<meta name="description"[^>]*/>', "", head)
    head = re.sub(r'<link rel="icon"[^>]*/>', "", head)

    # ---- nav: insert Blog, switch active item
    def nav_fix(h):
        # Services -> inactive
        h = h.replace(f'<a aria-current="page" class="{ACTIVE_NAV}" data-path="services" href="services.html">',
                      f'<a class="{INACTIVE_NAV}" data-path="services" href="services.html">')
        h = h.replace(f'<a class="{MOB_ACTIVE}" href="services.html">', f'<a class="{MOB_INACTIVE}" href="services.html">')
        # drop any existing Blog links, then insert active ones after About
        h = re.sub(r'<a[^>]*data-path="blog"[^>]*>Blog</a>', "", h)
        h = re.sub(r'<a[^>]*href="blog\.html"[^>]*>Blog</a>', "", h)
        about = f'<a class="{INACTIVE_NAV}" data-path="about" href="about.html">About</a>'
        assert about in h, "desktop About link not found"
        h = h.replace(about, about + f'<a aria-current="page" class="{ACTIVE_NAV}" data-path="blog" href="blog.html">Blog</a>')
        mab = f'<a class="{MOB_INACTIVE}" href="about.html">About</a>'
        assert mab in h, "mobile About link not found"
        h = h.replace(mab, mab + f'<a aria-current="page" class="{MOB_ACTIVE}" href="blog.html">Blog</a>')
        assert "services.html\" aria-current" not in h
        return h

    header = nav_fix(header)
    fab = '<li data-active-classes="text-primary font-bold"><a class="text-on-surface-variant hover:text-primary transition-colors" data-path="about" href="about.html">About Proprietors</a></li>'
    if 'href="blog.html"' not in footer:
        assert fab in footer, "footer About link not found"
        footer = footer.replace(fab, fab + '<li data-active-classes="text-primary font-bold"><a class="text-on-surface-variant hover:text-primary transition-colors" data-path="blog" href="blog.html">Blog</a></li>')

    return {
        "html_open": html_open, "head": head, "body_open": body_open,
        "header": prefix_relative(header), "bottom_bar": prefix_relative(bottom_bar),
        "footer": prefix_relative(footer), "float_wa": prefix_relative(float_wa),
    }


def fmt_date(d):
    try:
        return date.fromisoformat(d).strftime("%d %B %Y").lstrip("0")
    except ValueError:
        return d


# ---------------------------------------------------------------- page
TOPIC_ADS = {
    "wildlife-crop-protection": ("Farm Fencing That Stops Boar & Cattle",
        "Barbed wire, chain-link with buried bottom wire and strong corner posts — built to keep wild boar, nilgai and stray cattle off your crops.",
        ["Agricultural barbed wire fencing", "Chain-link with anti-dig bottom", "Farm gates"], "agriculture",
        "Hi Seva Fencing, I need farm fencing to protect my crops."),
    "solar-plant-fencing": ("Solar Plant Perimeter Fencing",
        "Galvanised chain-link perimeters with barbed or concertina wire on top and wide vehicle gates for solar sites of any size.",
        ["Chain-link 6–8 ft perimeters", "Concertina / barbed wire top guard", "Double-leaf site gates"], "solar_power",
        "Hi Seva Fencing, I need perimeter fencing for a solar site."),
    "railway-highway-fencing-lessons": ("Boundary Fencing for Plots & Roadside Land",
        "Mark and protect your boundary from stray cattle and trespassers with chain-link, barbed wire or compound wall toppings.",
        ["Plot & farm boundary fencing", "Chain-link and barbed wire", "Wire on compound walls"], "fence",
        "Hi Seva Fencing, I need boundary fencing for my plot."),
    "industrial-site-security-fencing": ("Factory & Warehouse Security Fencing",
        "Concertina and razor wire on walls, high chain-link perimeters and heavy gates to keep material and copper cable safe.",
        ["Concertina & razor wire", "Security chain-link perimeters", "Heavy sliding & swing gates"], "factory",
        "Hi Seva Fencing, I need security fencing for a factory / warehouse."),
    "winter-best-time-to-fence": ("Book Your Winter Fencing Work",
        "Dry ground and good weather — get your land, plot or compound wall fenced now, before the next monsoon.",
        ["Land & plot boundary fencing", "Compound wall fencing", "Free site measurement"], "event_available",
        "Hi Seva Fencing, I want to book fencing work this winter."),
}


TOPIC_ADS.update({
    "farm-fencing-subsidy-schemes-india": ("Farm Fencing for Your Land — Anywhere in India",
        "Barbed wire and chain-link farm fencing with strong posts, installed by our own team. We give a clear written material quotation you can keep for your records.",
        ["Barbed wire farm fencing", "Chain-link with anti-dig bottom", "Written material quotation"], "agriculture",
        "Hi Seva Fencing, I need farm fencing and a written quotation."),
    "fencing-cost-steel-prices-2026": ("Get an Accurate Fencing Quote",
        "Send your location, running length and fence type — we reply with a clear quote that lists wire gauge, height, coating and post type.",
        ["Free site measurement", "Itemised material quote", "All fence types"], "request_quote",
        "Hi Seva Fencing, I want a fencing quote. Location: , Length: ft"),
    "school-institution-boundary-fencing": ("Boundary Fencing for Schools & Institutions",
        "Compound wall fencing, chain-link boundaries and controlled-entry gates for schools, colleges, hospitals and temples.",
        ["Compound wall fencing", "Chain-link boundaries", "Entry & vehicle gates"], "school",
        "Hi Seva Fencing, I need boundary fencing for a school / institution."),
    "home-security-fencing-guide": ("Secure Your Home Boundary",
        "Wall-top concertina or barbed wire, compound wall fencing and strong gates for homes, bungalows and farmhouses.",
        ["Wall-top concertina wire", "Compound wall fencing", "Strong security gates"], "home",
        "Hi Seva Fencing, I want to secure my home boundary. Sending photos."),
})

SERVICE_OPTIONS = ["Chain-Link Fencing", "Concertina & Razor Wire Fencing", "Compound Wall Fencing",
                   "Agricultural Fencing", "Security Fencing & Gates", "Other"]
DEFAULT_SERVICE = {
    "wildlife-crop-protection": "Agricultural Fencing",
    "solar-plant-fencing": "Chain-Link Fencing",
    "railway-highway-fencing-lessons": "Chain-Link Fencing",
    "industrial-site-security-fencing": "Concertina & Razor Wire Fencing",
    "winter-best-time-to-fence": "Compound Wall Fencing",
}


def lead_form(a):
    slug = a["slug"]
    chosen = a.get("service") or DEFAULT_SERVICE.get(slug, "")
    opts = "".join(f'<option value="{esc(o)}"{" selected" if o == chosen else ""}>{esc(o)}</option>' for o in SERVICE_OPTIONS)
    inp = "w-full bg-[#051A2E] border border-[#1C2533] focus:border-[#C9A227] focus:outline-none rounded-sm px-4 py-3 text-on-surface placeholder:text-on-surface-variant/60"
    lab = "block font-headline text-xs uppercase tracking-widest text-on-surface-variant mb-2"
    return f'''
<section id="quote" class="not-prose scroll-mt-28 mt-12 bg-[#1C1F26] border-2 border-[#C9A227] rounded-sm overflow-hidden" aria-label="Free quote form">
<div class="bg-[#C9A227] px-6 py-4 flex items-center gap-3"><span class="material-symbols-outlined text-[#0A2540] text-3xl">request_quote</span><div><div class="font-headline font-bold text-xl uppercase tracking-wide text-[#0A2540] leading-tight">Get a Free Quote in 2 Minutes</div><div class="text-sm text-[#0A2540]/80">Free site visit · No obligation · Reply on WhatsApp</div></div></div>
<form id="quoteForm" class="p-6 sm:p-8 grid grid-cols-1 sm:grid-cols-2 gap-5">
<input type="hidden" name="source" value="{esc(a["title"])}"/>
<div><label class="{lab}" for="qf-name">Your name *</label><input id="qf-name" name="name" required autocomplete="name" class="{inp}" placeholder="Full name"/></div>
<div><label class="{lab}" for="qf-phone">Phone / WhatsApp *</label><input id="qf-phone" name="phone" type="tel" required autocomplete="tel" inputmode="tel" class="{inp}" placeholder="10-digit mobile number"/></div>
<div><label class="{lab}" for="qf-service">Fencing type</label><select id="qf-service" name="service" class="{inp}">{opts}</select></div>
<div><label class="{lab}" for="qf-location">Village / city &amp; district</label><input id="qf-location" name="location" class="{inp}" placeholder="e.g. Tuljapur, Dharashiv"/></div>
<div><label class="{lab}" for="qf-length">Approx. length (feet)</label><input id="qf-length" name="length" inputmode="numeric" class="{inp}" placeholder="e.g. 500"/></div>
<div><label class="{lab}" for="qf-message">Anything else?</label><input id="qf-message" name="message" class="{inp}" placeholder="Height, gate needed, site details…"/></div>
<div class="sm:col-span-2 flex flex-col sm:flex-row sm:items-center gap-4">
<button type="submit" class="inline-flex items-center justify-center gap-2 bg-[#25D366] text-white hover:bg-[#20ba59] font-headline font-bold text-base tracking-wider uppercase px-7 py-4 rounded-sm transition-colors shadow-lg"><span class="material-symbols-outlined">send</span>Send on WhatsApp</button>
<p class="text-xs text-on-surface-variant leading-relaxed">Your details open in WhatsApp as a message to Ajit V. Pawar — nothing is stored on this website. Prefer to talk? <a class="text-primary underline" href="tel:{PHONE_TEL}">Call +91 78880 00266</a></p>
</div>
</form>
</section>'''


def wa_link(text):
    return f"https://wa.me/{WA}?text=" + urllib.parse.quote(text, safe="")


def topic_ad(slug):
    head, text, points, icon, wa_text = TOPIC_ADS.get(slug, TOPIC_ADS["winter-best-time-to-fence"])
    pts = "".join(f'<li class="flex items-center gap-2"><span class="material-symbols-outlined text-primary text-[18px]">check_circle</span>{esc(p)}</li>' for p in points)
    return f'''
<aside class="not-prose my-10 bg-[#1C1F26] border border-[#C9A227]/60 rounded-sm overflow-hidden" aria-label="Seva Fencing service">
<div class="flex items-center justify-between px-5 py-2 bg-[#C9A227]/10 border-b border-[#C9A227]/30"><span class="font-mono text-[10px] uppercase tracking-widest text-[#C9A227]">Seva Fencing Contractor</span><span class="font-mono text-[10px] uppercase tracking-widest text-on-surface-variant">Our service</span></div>
<div class="p-6 sm:p-7 flex flex-col sm:flex-row gap-6">
<div class="w-14 h-14 shrink-0 bg-[#051A2E] border border-[#C9A227]/40 flex items-center justify-center rounded-sm"><span class="material-symbols-outlined text-primary text-3xl">{icon}</span></div>
<div class="flex-1">
<h3 class="font-headline font-bold text-xl sm:text-2xl uppercase tracking-wide text-on-surface mb-2">{esc(head)}</h3>
<p class="text-on-surface-variant text-sm sm:text-base leading-relaxed mb-4">{esc(text)}</p>
<ul class="grid sm:grid-cols-3 gap-2 text-sm text-on-surface mb-5">{pts}</ul>
<div class="flex flex-col sm:flex-row gap-3">
<a class="inline-flex items-center justify-center gap-2 bg-[#C9A227] text-[#0A2540] hover:bg-[#E0A83A] font-headline font-bold text-sm tracking-wider uppercase px-5 py-3 rounded-sm transition-colors" href="tel:{PHONE_TEL}"><span class="material-symbols-outlined text-lg">call</span>Call Ajit: +91 78880 00266</a>
<a class="inline-flex items-center justify-center gap-2 bg-[#25D366] text-white hover:bg-[#20ba59] font-headline font-bold text-sm tracking-wider uppercase px-5 py-3 rounded-sm transition-colors" href="{esc(wa_link(wa_text))}" target="_blank" rel="noopener noreferrer"><span class="material-symbols-outlined text-lg">chat</span>Get Quote on WhatsApp</a>
</div>
<a href="#quote" class="inline-flex items-center gap-1 mt-4 text-sm font-semibold text-primary hover:text-primary-hover">Or fill the 2-minute quote form<span class="material-symbols-outlined text-[18px]">arrow_downward</span></a>
</div>
</div>
</aside>'''


def services_ad():
    items = [("grid_4x4", "Chain-Link"), ("lens_blur", "Concertina & Razor Wire"), ("fence", "Compound Wall"),
             ("agriculture", "Agricultural"), ("door_sliding", "Security Gates")]
    tiles = "".join(f'<a href="../services.html" class="flex flex-col items-center gap-2 p-3 bg-[#051A2E] border border-[#1C2533] hover:border-[#C9A227] rounded-sm text-center transition-colors"><span class="material-symbols-outlined text-primary text-2xl">{i}</span><span class="text-xs font-semibold uppercase tracking-wide text-on-surface">{t}</span></a>' for i, t in items)
    return f'''
<aside class="not-prose my-10 bg-gradient-to-br from-[#0A2540] to-[#1C1F26] border border-[#1C2533] border-t-4 border-t-[#C9A227] rounded-sm p-6 sm:p-7" aria-label="Seva Fencing services">
<div class="flex items-center gap-3 mb-4"><img src="../assets/logo/logo-mark.png" alt="Seva Fencing Contractor logo" class="h-10 w-auto"/><div><div class="font-headline font-bold text-lg uppercase tracking-wide text-primary leading-tight">All Types of Fencing Work</div><div class="text-xs text-on-surface-variant">Quality material · Reasonable price · All over Maharashtra &amp; India</div></div></div>
<div class="grid grid-cols-2 sm:grid-cols-5 gap-2 mb-5">{tiles}</div>
<div class="flex flex-col sm:flex-row gap-3">
<a class="inline-flex items-center justify-center gap-2 border border-[#C9A227] text-[#C9A227] hover:bg-[#C9A227] hover:text-[#0A2540] font-headline font-bold text-sm tracking-wider uppercase px-5 py-3 rounded-sm transition-colors" href="../gallery.html"><span class="material-symbols-outlined text-lg">photo_library</span>See Our Work</a>
<a class="inline-flex items-center justify-center gap-2 bg-[#C9A227] text-[#0A2540] hover:bg-[#E0A83A] font-headline font-bold text-sm tracking-wider uppercase px-5 py-3 rounded-sm transition-colors" href="../contact.html"><span class="material-symbols-outlined text-lg">request_quote</span>Free Site Visit</a>
</div>
</aside>'''


def sidebar_ad(slug):
    head, _, points, icon, wa_text = TOPIC_ADS.get(slug, TOPIC_ADS["winter-best-time-to-fence"])
    pts = "".join(f'<li class="flex items-start gap-2"><span class="material-symbols-outlined text-primary text-[16px] mt-0.5">check</span>{esc(p)}</li>' for p in points)
    return f'''<aside class="hidden lg:block" aria-label="Contact Seva Fencing">
<div class="sticky top-28 bg-[#1C1F26] border border-[#1C2533] border-t-4 border-t-[#C9A227] rounded-sm p-6 shadow-xl">
<div class="flex items-center gap-3 mb-4"><img src="../assets/logo/logo-mark.png" alt="Seva Fencing Contractor logo" class="h-11 w-auto"/><div class="font-headline font-bold uppercase tracking-wide text-primary leading-tight">Seva Fencing<br/><span class="text-on-surface text-sm">Contractor</span></div></div>
<div class="font-mono text-[10px] uppercase tracking-widest text-[#C9A227] mb-1">Free site visit &amp; quote</div>
<h3 class="font-headline font-bold text-lg uppercase tracking-wide text-on-surface mb-3 leading-snug">{esc(head)}</h3>
<ul class="space-y-2 text-sm text-on-surface-variant mb-5">{pts}</ul>
<a class="flex items-center justify-center gap-2 w-full bg-[#C9A227] text-[#0A2540] hover:bg-[#E0A83A] font-headline font-bold text-sm tracking-wider uppercase py-3 rounded-sm transition-colors mb-3" href="tel:{PHONE_TEL}"><span class="material-symbols-outlined text-lg">call</span>Call Now</a>
<a class="flex items-center justify-center gap-2 w-full bg-[#25D366] text-white hover:bg-[#20ba59] font-headline font-bold text-sm tracking-wider uppercase py-3 rounded-sm transition-colors mb-4" href="{esc(wa_link(wa_text))}" target="_blank" rel="noopener noreferrer"><span class="material-symbols-outlined text-lg">chat</span>WhatsApp</a>
<div class="border-t border-[#1C2533] pt-4 space-y-1 text-sm">
<div class="text-on-surface"><span class="text-on-surface-variant">Ajit V. Pawar:</span> <a class="text-primary font-semibold" href="tel:+917888000266">+91 78880 00266</a></div>
<div class="text-on-surface"><span class="text-on-surface-variant">Sagar V. Pawar:</span> <a class="text-primary" href="tel:+919673674447">+91 96736 74447</a></div>
<div class="text-on-surface-variant text-xs pt-1">Bavi Ashramshala, Tuljapur–Osmanabad Highway, Dharashiv 413501</div>
</div>
</div>
</aside>'''


def body_with_ads(slug, body_html):
    parts = re.split(r'(?=<h2[\s>])', body_html)
    # parts[0] is the intro; ads go before the 3rd and 5th h2 (or before the last h2 when shorter).
    h2_count = len(parts) - 1
    first = min(3, h2_count)
    second = 5 if h2_count >= 6 else None
    out = []
    for i, p in enumerate(parts):
        if i == first:
            out.append(topic_ad(slug))
        if second and i == second:
            out.append(services_ad())
        out.append(p)
    if not second:
        out.insert(-1, services_ad()) if h2_count >= 4 else out.append(services_ad())
    return "".join(out)


def render(a, others, img, shell):
    title, slug, summary = a["title"], a["slug"], a["summary"]
    url = f"{SITE}/blog/{slug}.html"
    words = plain_words(a["body"])
    mins = max(1, round(words / 200))
    image = img.get(slug, "")
    ld = {
        "@context": "https://schema.org",
        "@type": "BlogPosting",
        "headline": title,
        "description": summary,
        "datePublished": a["date"],
        "dateModified": a["date"],
        "image": [image] if image else [],
        "keywords": a.get("keywords", ""),
        "articleSection": a.get("category", ""),
        "wordCount": words,
        "mainEntityOfPage": {"@type": "WebPage", "@id": url},
        "author": {"@type": "Organization", "name": "Seva Fencing Contractor", "url": SITE + "/"},
        "publisher": {"@type": "Organization", "name": "Seva Fencing Contractor", "url": SITE + "/",
                      "logo": {"@type": "ImageObject", "url": SITE + "/assets/logo/logo-full.png"}},
    }
    ld_json = json.dumps(ld, ensure_ascii=False, indent=1).replace("</", "<\\/")

    wa_text = f"Hi Seva Fencing, I read your article '{title}' and want a fencing quote."
    wa_url = f"https://wa.me/{WA}?text=" + urllib.parse.quote(wa_text, safe="")

    src_items = "\n".join(
        f'<li class="flex gap-3"><span class="mt-2 w-1.5 h-1.5 bg-primary shrink-0" aria-hidden="true"></span>'
        f'<span><a class="text-primary underline underline-offset-2 hover:text-primary-hover" href="{esc(s["url"])}" target="_blank" rel="noopener noreferrer nofollow">{esc(s["title"])}</a>'
        f' <span class="text-on-surface-variant">— {esc(s["outlet"])}{", " + esc(s["date"]) if s["date"] and s["date"] not in ("—", "-") else ""}</span></span></li>'
        for s in a["sources"])

    more = "\n".join(
        f'<a href="{esc(o["slug"])}.html" class="group bg-surface-card border border-surface-border hover:border-primary transition-colors rounded-sm overflow-hidden flex flex-col">'
        f'<div class="h-40 overflow-hidden bg-surface-dark"><img src="{esc(img.get(o["slug"], ""))}" alt="{esc(o["title"])}" loading="lazy" class="w-full h-full object-cover transition-transform duration-500 group-hover:scale-105"/></div>'
        f'<div class="p-4 flex flex-col gap-2 flex-1"><span class="font-mono text-[11px] uppercase tracking-widest text-primary">{esc(o.get("category", "News"))}</span>'
        f'<h3 class="font-headline font-semibold text-base uppercase tracking-wide text-on-surface leading-snug group-hover:text-primary transition-colors">{esc(o["title"])}</h3>'
        f'<span class="mt-auto inline-flex items-center gap-1 text-xs font-semibold uppercase tracking-wider text-primary">Read article<span class="material-symbols-outlined text-[16px]">arrow_forward</span></span></div></a>'
        for o in others)

    head = (
        f'<meta charset="utf-8"/>' if '<meta charset' not in shell["head"] else ""
    ) + shell["head"].replace(
        '<meta content="width=device-width, initial-scale=1.0" name="viewport"/>',
        '<meta content="width=device-width, initial-scale=1.0" name="viewport"/>'
        f'<title>{esc(title)} | Seva Fencing Contractor</title>'
        f'<meta name="description" content="{esc(summary)}"/>'
        f'<meta name="keywords" content="{esc(a.get("keywords", ""))}"/>'
        f'<link rel="canonical" href="{url}"/>'
        '<link rel="icon" href="../assets/logo/favicon.png"/>'
        '<link rel="apple-touch-icon" href="../assets/logo/apple-touch-icon.png"/>'
        '<link rel="manifest" href="../site.webmanifest"/>'
        '<meta property="og:type" content="article"/>'
        '<meta property="og:site_name" content="Seva Fencing Contractor"/>'
        f'<meta property="og:title" content="{esc(title)}"/>'
        f'<meta property="og:description" content="{esc(summary)}"/>'
        f'<meta property="og:url" content="{url}"/>'
        f'<meta property="og:image" content="{esc(image)}"/>'
        '<meta property="og:locale" content="en_IN"/>'
        f'<meta property="article:published_time" content="{esc(a["date"])}"/>'
        f'<meta property="article:section" content="{esc(a.get("category", ""))}"/>'
        '<meta name="twitter:card" content="summary_large_image"/>'
        f'<meta name="twitter:title" content="{esc(title)}"/>'
        f'<meta name="twitter:description" content="{esc(summary)}"/>'
        f'<meta name="twitter:image" content="{esc(image)}"/>'
        f'\n<script type="application/ld+json">\n{ld_json}\n</script>\n',
        1)

    main = f'''<main class="w-full pt-20 bg-surface min-h-[calc(100vh-20rem)]"><div class="flex flex-col w-full">
<!-- ARTICLE HEADER -->
<section class="relative w-full bg-[#071B2E] overflow-hidden pt-12 pb-10 lg:pt-16">
<div class="absolute inset-0 opacity-[0.06] pointer-events-none" style="background-image: linear-gradient(#C9A227 1px, transparent 1px), linear-gradient(90deg, #C9A227 1px, transparent 1px); background-size: 40px 40px;"></div>
<div class="relative max-w-5xl mx-auto px-6 lg:px-12">
<nav aria-label="Breadcrumb" class="flex flex-wrap items-center gap-2 text-xs font-mono uppercase tracking-widest text-[#B8BCC2] mb-6">
<a class="hover:text-[#C9A227] transition-colors" href="../index.html">Home</a>
<span class="text-[#1C2533] select-none">/</span>
<a class="hover:text-[#C9A227] transition-colors" href="../blog.html">Blog</a>
<span class="text-[#1C2533] select-none">/</span>
<span class="text-[#C9A227] font-semibold normal-case tracking-normal line-clamp-1">{esc(title)}</span>
</nav>
<div class="flex flex-wrap items-center gap-3 mb-5 text-xs font-mono uppercase tracking-widest">
<span class="inline-flex items-center gap-2 px-3 py-1 bg-[#1C1F26]"><span class="inline-block w-2 h-2 bg-[#C9A227]"></span><span class="text-[#D8DADD] font-medium">{esc(a.get("category", "News"))}</span></span>
<time datetime="{esc(a["date"])}" class="text-on-surface-variant">{esc(fmt_date(a["date"]))}</time>
<span class="text-[#1C2533]">•</span>
<span class="text-on-surface-variant">~{mins} min read</span>
</div>
<h1 class="font-headline font-bold text-3xl sm:text-4xl lg:text-5xl text-on-surface tracking-wide uppercase leading-tight mb-5">{esc(title)}</h1>
<p class="font-body text-on-surface-variant text-base sm:text-lg max-w-3xl leading-relaxed">{esc(summary)}</p>
</div>
</section>
<!-- HEADER IMAGE -->
<section class="w-full bg-surface pt-8">
<figure class="max-w-5xl mx-auto px-6 lg:px-12">
<div class="relative bg-[#1C1F26] p-2 shadow-xl rounded-sm">
<div class="absolute top-0 left-0 w-3 h-3 border-t-2 border-l-2 border-[#C9A227] -mt-1 -ml-1"></div>
<div class="absolute bottom-0 right-0 w-3 h-3 border-b-2 border-r-2 border-[#C9A227] -mb-1 -mr-1"></div>
<img class="w-full h-64 sm:h-80 lg:h-[28rem] object-cover rounded-sm" src="{esc(image)}" alt="{esc(a.get("image_hint", title))}"/>
</div>
<figcaption class="mt-3 font-mono text-[11px] uppercase tracking-wider text-on-surface-variant">Representative image</figcaption>
</figure>
</section>
<!-- ARTICLE BODY -->
<section class="w-full bg-surface py-12 lg:py-16">
<div class="max-w-6xl mx-auto px-6 lg:px-12 grid grid-cols-1 lg:grid-cols-[minmax(0,1fr)_300px] gap-10 items-start">
<div class="min-w-0 max-w-3xl">
<article class="text-base sm:text-[17px]">
{body_with_ads(slug, md_to_html(a["body"]))}
</article>
{lead_form(a)}
<!-- SOURCES -->
<aside class="mt-12 bg-surface-card border border-surface-border border-l-4 border-l-primary rounded-sm p-6 sm:p-8">
<h2 class="font-headline font-bold text-xl uppercase tracking-wide text-on-surface mb-4 flex items-center gap-2"><span class="material-symbols-outlined text-primary">article</span>Sources</h2>
<ul class="space-y-3 text-sm leading-relaxed">
{src_items}
</ul>
</aside>
<p class="mt-6 text-xs text-on-surface-variant italic leading-relaxed">This article summarises publicly reported news for general information. Please confirm scheme details with the relevant government office.</p>
<!-- CTA -->
<div class="relative mt-12 bg-gradient-to-r from-[#111827] to-[#1C1F26] border-2 border-[#C9A227] p-8 sm:p-10 shadow-2xl rounded-sm">
<div class="absolute -top-2 -left-2 w-4 h-4 bg-[#C9A227]"></div>
<div class="absolute -bottom-2 -right-2 w-4 h-4 bg-[#C9A227]"></div>
<div class="font-mono text-xs uppercase tracking-widest text-[#C9A227] font-semibold mb-2">Free site visit &amp; quote</div>
<h2 class="font-headline font-bold text-2xl sm:text-3xl uppercase tracking-wide text-on-surface mb-3">Talk to Ajit Pawar</h2>
<p class="text-on-surface-variant leading-relaxed mb-6">Planning a fence for your farm, plot, solar site or factory? Speak directly with the proprietor for honest running-foot rates and a free site visit anywhere in Dharashiv and Maharashtra.</p>
<div class="flex flex-col sm:flex-row gap-4">
<a class="inline-flex items-center justify-center gap-2 bg-[#C9A227] text-[#0A2540] hover:bg-[#E0A83A] font-headline font-bold text-base tracking-wider uppercase px-6 py-3.5 transition-colors shadow-lg rounded-sm" href="tel:{PHONE_TEL}"><span class="material-symbols-outlined text-xl">call</span><span>Call Now</span></a>
<a class="inline-flex items-center justify-center gap-2 bg-[#25D366] text-white hover:bg-[#20ba59] font-headline font-bold text-base tracking-wider uppercase px-6 py-3.5 transition-colors shadow-lg rounded-sm" href="{esc(wa_url)}" target="_blank" rel="noopener noreferrer"><span class="material-symbols-outlined text-xl">chat</span><span>WhatsApp</span></a>
</div>
</div>
</div>
{sidebar_ad(slug)}
</div>
</section>
<!-- MORE ARTICLES -->
<section class="w-full bg-[#051A2E] border-t border-[#1C2533] py-14 lg:py-16">
<div class="max-w-7xl mx-auto px-6 lg:px-12">
<div class="flex items-end justify-between gap-4 mb-8">
<h2 class="font-headline font-bold text-2xl sm:text-3xl uppercase tracking-wide text-on-surface border-l-4 border-primary pl-4">More articles</h2>
<a class="text-sm font-semibold uppercase tracking-wider text-primary hover:text-primary-hover inline-flex items-center gap-1" href="../blog.html">All articles<span class="material-symbols-outlined text-[18px]">arrow_forward</span></a>
</div>
<div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
{more}
</div>
</div>
</section>
</div>{shell["bottom_bar"]}
</main>'''

    return (
        "<!DOCTYPE html>\n\n"
        f'{shell["html_open"]}<head>{head}</head>{shell["body_open"]}{shell["header"]}{main}'
        f'{shell["footer"]}{shell["float_wa"]}<script src="../js/site.js" defer></script></body></html>\n'
    )


def main():
    images = json.loads((SRC / "images.json").read_text(encoding="utf-8"))
    articles = [parse_md_file(p) for p in sorted(SRC.glob("*.md"))]
    articles.sort(key=lambda a: (a["date"], a["title"]), reverse=True)
    shell = load_shell()
    OUT.mkdir(exist_ok=True)
    for a in articles:
        others = [o for o in articles if o["slug"] != a["slug"]][:4]
        page = render(a, others, images, shell)
        (OUT / f'{a["slug"]}.html').write_text(page, encoding="utf-8", newline="\n")
        print(f'wrote blog/{a["slug"]}.html')


if __name__ == "__main__":
    main()
