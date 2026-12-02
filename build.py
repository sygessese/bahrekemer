#!/usr/bin/env python3
"""Builds the site from site.json + content/ into static HTML.

    python3 build.py

No dependencies. What you edit:
  content/<page>.html          the body of each section page (Introduction, Numbers, Key, ...)
  content/index.html           the home page template (the <!--TOKENS--> are filled in here)
  content/writings.json        the list of writings, NEWEST FIRST — the home page fills itself from it
  content/writings/<slug>.html the text of each writing (Amharic in lang="am", English in lang="en")
  content/books.json           books that have cover photos — each gets its own page (front/back)
  editor/, assets/edit/        his editor (bahrekemer.com/edit/) — see editor/README.md
  sync/                        the nightly sync of his edits (read sync/PROCEDURE.md)
  content/paintings.json       the paintings, in gallery order; images in assets/img/paintings/
                               (NAME.jpg large, NAME-sm.jpg for the gallery). Each gets its own page.
  site.json                    page titles, descriptions, nav order

To publish a new poem or article: write content/writings/<new-slug>.html (copy an existing one),
add an entry at the TOP of content/writings.json, run this script, commit and push.
"""
import json, os, re, html
from datetime import date

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = json.load(open(os.path.join(ROOT, "site.json"), encoding="utf-8"))
WRITINGS = json.load(open(os.path.join(ROOT, "content", "writings.json"), encoding="utf-8"))
BOOKS = json.load(open(os.path.join(ROOT, "content", "books.json"), encoding="utf-8"))
PAINTINGS = json.load(open(os.path.join(ROOT, "content", "paintings.json"), encoding="utf-8"))
GEEZ = ["", "፩", "፪", "፫", "፬", "፭", "፮", "፯", "፰", "፱", "፲"]
KINDS = {"essay": ("ድርሰት", "Essay"), "poem": ("ግጥም", "Poem")}
AUTHOR_AM = "ይትባረክ ገሠሠ መራ"


def t(am, en, tag="span", cls=""):
    """Bilingual pair. Amharic always shows; English joins it in English mode."""
    c = f' class="{cls}"' if cls else ""
    return f'<{tag} lang="am"{c}>{am}</{tag}><{tag} lang="en"{c}>{en}</{tag}>'


def lx(am, en, tag="p", cls=""):
    """Language-exclusive pair: only the current site language shows (used for excerpts)."""
    c = f"lx {cls}".strip()
    return f'<{tag} lang="am" class="{c}">{am}</{tag}><{tag} lang="en" class="{c}">{en}</{tag}>'


def esc(s):
    return html.escape(s, quote=True)


def strip_tags(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s))


def href(slug):
    return "./" if slug == "index" else f"{slug}/"


def label(slug):
    return SITE["pages"][slug]["label"]


def section_no(slug):
    return GEEZ[SITE["sections"].index(slug) + 1] if slug in SITE["sections"] else ""


# ---------------------------------------------------------------- writings
def writing_body(w):
    return open(os.path.join(ROOT, "content", "writings", f'{w["slug"]}.html'), encoding="utf-8").read()


def excerpt(w, lang, limit):
    body = writing_body(w)
    if w["kind"] == "poem":
        m = re.search(rf'<div class="verse"[^>]*lang="{lang}"[^>]*>(.*?)</div>', body, re.S)
        lines = [l.strip() for l in strip_tags(m.group(1)).split("\n") if l.strip()][:2] if m else []
        return "<br>".join(esc(l) for l in lines)
    m = re.search(rf'<div lang="{lang}">(.*?)</div>', body, re.S)
    p = re.search(r"<p[^>]*>(.*?)</p>", m.group(1), re.S) if m else None
    text = re.sub(r"\s+", " ", strip_tags(p.group(1))).strip() if p else ""
    ends = ["፡፡", "።"] if lang == "am" else [". ", "? "]
    cut = min([i + len(e) for e in ends for i in [text.find(e, 40)] if i != -1] or [len(text)])
    text = text[:cut].strip()
    if len(text) > limit:
        text = text[:limit].rsplit(" ", 1)[0] + " …"
    return esc(text)


def opening(w, lang, paras=2, lines=8):
    """The first paragraphs (or verse lines) of a writing, for the front-page lead."""
    body = writing_body(w)
    if w["kind"] == "poem":
        m = re.search(rf'<div class="verse"[^>]*lang="{lang}"[^>]*>(.*?)</div>', body, re.S)
        ls = [l.strip() for l in strip_tags(m.group(1)).split("\n") if l.strip()][:lines] if m else []
        return '<p class="lead-verse">' + "<br>".join(esc(l) for l in ls) + "</p>"
    m = re.search(rf'<div lang="{lang}">(.*?)</div>', body, re.S)
    ps = re.findall(r"<p(?![^>]*class=\"continued)[^>]*>(.*?)</p>", m.group(1), re.S)[:paras] if m else []
    clean = [esc(re.sub(r"\s+", " ", strip_tags(p)).strip()) for p in ps]
    return "".join("<p>" + c + "</p>" for c in clean)


def source(w):
    m = re.search(r'<p class="cite"><span lang="am">(.*?)</span><span lang="en">(.*?)</span></p>', writing_body(w), re.S)
    return m.groups() if m else None


def kicker(w):
    am, en = KINDS.get(w["kind"], KINDS["essay"])
    if w.get("continuing"):
        am, en = am + " ፡ ይቀጥላል", en + " · Continuing"
    return t(am, en)


def w_href(w, p=""):
    return f'{p}writings/{w["slug"]}/'


# ---------------------------------------------------------------- chrome
def nav_links(current, p):
    return "".join(
        f'<a href="{p}{href(s)}"{" aria-current=page" if s == current else ""}>'
        f'<span class="n-am">{label(s)["am"]}</span><span class="n-en">{label(s)["en"]}</span></a>'
        for s in SITE["nav"])


GROUPS = [  # phone home page: five groups instead of eight items
    ("writings/", "ጽሑፎች", "Writings"),
    ("megbiya/", "ባሕረ ቀመር", "Bahre Kemer"),
    ("qene/", "ቅኔና ግጥም", "Qene & Poetry"),
    ("books/", "መጻሕፍትና ሥዕሎች", "Books & Paintings"),
    ("contact/", "ያግኙን", "Contact"),
]


def group_links(p):
    return "".join(f'<a href="{p}{h}"><span class="n-am">{am}</span><span class="n-en">{en}</span></a>' for h, am, en in GROUPS)


MENU_BTN = ('<button class="menu-btn" type="button" aria-expanded="false" aria-controls="nav">'
            '<span class="menu-icon" aria-hidden="true"></span>'
            '<span class="menu-label">ክፍሎች <span class="menu-en">Sections</span></span></button>')


def phone_bar(current, p, back_to=None):
    to, am, en = back_to or (f"{p}./", "መጀመሪያ ገጽ", "Home")
    back = "" if current == "index" else (
        f'<a class="pb-home" href="{to}"><span aria-hidden="true">‹</span> {t(am, en)}</a>')
    brand = f'<a class="pb-brand" href="{p}./">ባሕረ ቀመር</a>'
    return (f'<div class="phone-bar">{back or brand}'
            '<button type="button" class="pb-lang pb-to-en" data-set-lang="en">English</button>'
            '<button type="button" class="pb-lang pb-to-am" data-set-lang="am">አማርኛ</button></div>')


def header(current, p, back_to=None):
    util = phone_bar(current, p, back_to) + f'''<a class="skip" href="#main">ወደ ዋናው ይዘት ይዝለሉ · Skip to content</a>
<div class="util">
  <div class="wrap util-bar">
    <p class="today" data-today></p>
    <div class="util-ctl">
      <button type="button" class="size-btn" data-size-toggle aria-pressed="false" aria-label="ፊደል አሳድግ · Larger text"><span class="s1" aria-hidden="true">ሀ</span><span class="s2" aria-hidden="true">ሀ</span><span class="s-mob" aria-hidden="true">ሀ+ ፊደል</span></button>
      <div class="lang-switch" role="group" aria-label="ቋንቋ · Language">
        <button type="button" class="ls ls-am" data-set-lang="am">አማርኛ</button>
        <button type="button" class="ls ls-en" data-set-lang="en">English</button>
      </div>
    </div>
  </div>
</div>'''
    if current == "index":
        m = SITE["masthead"]
        name, _, rest = m["by"]["am"].partition("፡ ")
        who_am = f'<span class="nw">{name}፡</span> {rest}' if rest else m["by"]["am"]
        photo = (f'<figure class="mast-photo"><img src="{p}{m["photo"]}" alt="{esc(SITE["author"])}"{img_attrs_at(m["photo"])}></figure>'
                 if m.get("photo") and os.path.exists(os.path.join(ROOT, m["photo"])) else "")
        return util + f'''
<header class="masthead">
  <div class="wrap">
    <a class="mast-title" href="{p}./"><span class="mast-am">ባሕረ ቀመር</span></a>
    {photo}<div class="mast-lines">
      <span class="mast-tag">{m["tag"]["am"]}</span>
      <span class="mast-by">{m["by"]["am"]}</span>
      <span class="mast-sub">Bahrekemer · {m["tag"]["en"]} · {m["by"]["en"]}</span>
    </div>
    <div class="mast-id m-only">
      <p class="mast-tagline blk">{t(m["tag"]["am"], m["tag"]["en"])}</p>
      <p class="mast-who blk">{t(who_am, "By " + m["by"]["en"])}</p>
      <p class="mast-what">{t(m["what"]["am"], m["what"]["en"])}</p>
    </div>
    <div class="navrow">
      <nav id="nav" class="nav" aria-label="Main">{nav_links(current, p)}</nav>
      {MENU_BTN}
    </div>
  </div>
</header>'''
    return util + f'''
<header class="topbar">
  <div class="wrap bar">
    <a class="brand" href="{p}./">ባሕረ ቀመር</a>
    <nav id="nav" class="nav" aria-label="Main">{nav_links(current, p)}</nav>
    {MENU_BTN}
  </div>
</header>'''


def footer(p):
    links = "".join(f'<a href="{p}{href(s)}"><span class="n-am">{label(s)["am"]}</span> <span class="n-en">{label(s)["en"]}</span></a>'
                    for s in SITE["nav"])
    return f'''<footer class="site-footer">
  <div class="wrap foot-grid">
    <div class="foot-id">
      <p class="foot-name">ባሕረ ቀመር</p>
      <p class="foot-tag blk">{t("በነፃ ባህሉን ያውቅ ዘንድ ዌብሳይቱን በኢትዮጵያዊነቱ ለሚያምን ያስተላልፉ።",
                             "Share this site freely with all who cherish their Ethiopian heritage.")}</p>
    </div>
    <nav class="foot-nav" aria-label="Footer">{links}</nav>
    <div class="foot-contact">
      <p class="label">{t("ያግኙን", "Contact")}</p>
      <a href="mailto:yigeme.yg7@gmail.com">yigeme.yg7@gmail.com</a>
      <span>+251 913 547 463</span>
      <span>{t("አዲስ አበባ፣ ኢትዮጵያ", "Addis Ababa, Ethiopia")}</span>
    </div>
  </div>
  <div class="wrap copy">© {SITE["since"]}–{date.today().year} {SITE["author"]}</div>
</footer>'''


READER = ('<div class="reader" role="group" aria-label="የንባብ ቋንቋ · Reading language">'
          '<button type="button" data-read-set="am">አማርኛ</button>'
          '<button type="button" data-read-set="both">ጎን ለጎን<span class="rb-en"> · Side by side</span></button>'
          '<button type="button" data-read-set="en">English</button></div>')


def page_hero(slug):
    pg = SITE["pages"][slug]
    l = pg.get("heading", label(slug))
    d = pg.get("lede", pg["description"])
    n = section_no(slug)
    num = SITE["sections"].index(slug) + 1 if n else 0
    kick = f'<p class="kicker">{t(f"ክፍል {n}", f"Part {num}")}</p>' if n else ""
    return f'''<header class="page-hero">
  <div class="wrap">
    {kick}
    <h1>{t(l["am"], l["en"])}</h1>
    <p class="lede blk">{t(d["am"], d["en"])}</p>
  </div>
</header>'''


# ---------------------------------------------------------------- home
def home_front(p=""):
    lead, rest = WRITINGS[0], WRITINGS[1:]
    lead_html = f'''<article class="lead">
      <p class="kicker d-only">{t(KINDS.get(lead["kind"], KINDS["essay"])[0] + " ፡ አዲሱ", KINDS.get(lead["kind"], KINDS["essay"])[1] + " · Latest")}</p>
      <p class="kicker m-only">{t("አዲሱ ጽሑፍ", "Latest")}</p>
      <h1 class="lead-title"><a href="{w_href(lead, p)}">{t(lead["title"]["am"], lead["title"]["en"])}</a></h1>
      {lx(opening(lead, "am", paras=3), opening(lead, "en", paras=3), tag="div", cls="dek")}
      <div class="byline-row">
        <p class="byline">{t(AUTHOR_AM, "By " + SITE["author"])}</p>
        <a class="more-link" href="{w_href(lead, p)}">{t("ሙሉውን ያንብቡ →", "Read in full →")}</a>
      </div>
    </article>'''
    items = "".join(f'''<li><a href="{w_href(w, p)}"><span class="kicker">{kicker(w)}</span>
        <span class="wl-title blk">{t(w["title"]["am"], w["title"]["en"])}</span></a></li>''' for w in rest)
    list_html = f'''<div class="sec-head"><h2 id="wl-h">{t("ጽሑፎች", "Writings")}</h2></div>
    <ol class="wlist">{items}</ol>
    <a class="more-link" href="{p}writings/">{t("ሁሉም ጽሑፎች →", "All writings →")}</a>'''
    return lead_html, list_html


def home_books(p="", count=6):
    picks = [b for b in BOOKS if b["faces"]][:count]
    items = "".join(f'''<li><a href="{p}books/{b["slug"]}/">{cover_box(b, BOOKS.index(b) + 1, p)}<span class="bs-title blk">{t(b["title"]["am"], b["title"]["en"])}</span>{f'<span class="bs-meta">{t(b["year"] + " ዓ. ም.", b.get("year_en", b["year"] + " E.C."))}</span>' if b.get("year") else ""}</a></li>''' for b in picks)
    return f'<ul class="book-strip">{items}</ul>'


def home_paintings(p="", count=4):
    titled = [pt for pt in PAINTINGS if "[" not in pt["title"]["am"]]  # placeholders wait until he names them
    picks = (titled or PAINTINGS)[:count]
    items = "".join(f'''<li><a href="{p}paintings/{pt["slug"]}/"><span class="hp-frame"><img src="{p}assets/img/paintings/{pt["slug"]}-sm.jpg" alt="{esc(pt["alt"])}" loading="lazy"></span><span class="hp-title blk">{t(pt["title"]["am"], pt["title"]["en"])}</span></a></li>''' for pt in picks)
    return f'<ul class="paint-strip" style="--n:{len(picks)}">{items}</ul>'


def phone_home(p=""):
    w = WRITINGS[0]
    rows = [(href(s), label(s)["am"], label(s)["en"]) for s in SITE["nav"]]
    if "writings" not in SITE["nav"]:
        rows.insert(1, ("writings/", "ጽሑፎች", "Writings"))  # Introduction first, then Writings
    items = "".join(f'<li><a href="{p}{h}"><span class="pr-title blk">{t(am, en)}</span>'
                    f'<span class="pr-arrow" aria-hidden="true">›</span></a></li>' for h, am, en in rows)
    return f'''<section class="phone-home" aria-label="ማውጫ · Contents">
  <a class="latest-btn" href="{w_href(w, p)}">
    <span class="nb-label">{t("አዲሱ ጽሑፍ", "Latest")}</span>
    <span class="lb-row"><span class="nb-title blk">{t(w["title"]["am"], w["title"]["en"])}</span>
    <span class="lb-read">{t("ያንብቡ", "Read")} <span aria-hidden="true">›</span></span></span>
  </a>
  <h2 class="ph-head">{t("ማውጫ", "Contents")}</h2>
  <ol class="phone-rows">{items}</ol>
</section>'''


def earlier_list(p=""):
    rows = ""
    for w in WRITINGS[1:6]:
        kam, ken = KINDS.get(w["kind"], KINDS["essay"])
        rows += (f'<li><a href="{w_href(w, p)}"><span class="e-title blk">{t(w["title"]["am"], w["title"]["en"])}</span>'
                 f'<span class="e-kind">{t(kam, ken)}</span></a></li>')
    return f'<ul class="earlier">{rows}</ul>'


def contents_list():
    rows = []
    for i, s in enumerate(SITE["nav"], 1):
        d = SITE["pages"][s]["description"]
        rows.append(f'''<li><a href="{href(s)}">
        <span class="c-no" aria-hidden="true">{GEEZ[i]}</span>
        <span class="c-body"><span class="c-title blk">{t(label(s)["am"], label(s)["en"])}</span>
        {lx(d["am"], d["en"], tag="span", cls="c-desc")}</span>
        <span class="c-arrow" aria-hidden="true">→</span></a></li>''')
    return '<ol class="contents">' + "".join(rows) + "</ol>"


def build_home():
    tpl = open(os.path.join(ROOT, "content", "index.html"), encoding="utf-8").read()
    lead, wlist = home_front()
    portrait = os.path.join(ROOT, "assets", "img", "author.jpg")
    pic = ('<figure class="profile-pic"><img src="assets/img/author.jpg" alt="Yitbarek Gessese Merra" '
           'width="600" height="750" loading="lazy"></figure>') if os.path.exists(portrait) else ""
    return (tpl.replace("<!--LEAD-->", lead).replace("<!--WRITINGS-->", wlist)
               .replace("<!--BOOKS-->", home_books()).replace("<!--PAINTINGS-->", home_paintings()).replace("<!--PHONE-->", phone_home()).replace("<!--PORTRAIT-->", pic))


# ---------------------------------------------------------------- writing pages
def writing_page(i, w):
    p = "../../"
    src = source(w)
    by = f'<p class="byline">{t(AUTHOR_AM, "By " + SITE["author"])}</p>'
    if src:
        by += f'<p class="source blk">{t(src[0], src[1])}</p>'
    newer = WRITINGS[i - 1] if i > 0 else None
    older = WRITINGS[i + 1] if i + 1 < len(WRITINGS) else None

    def nav_item(w2, cls, am, en):
        if not w2:
            return "<span></span>"
        return (f'<a class="{cls}" href="{w_href(w2, p)}"><span class="label">{t(am, en)}</span>'
                f'<span class="pn-title blk">{t(w2["title"]["am"], w2["title"]["en"])}</span></a>')
    body = writing_body(w)
    body = re.sub(r'<p class="cite">.*?</p>\s*', "", body, flags=re.S)  # shown in the byline instead
    body = figures(body, p)
    return f'''<header class="page-hero article-hero">
  <div class="wrap">
    <p class="kicker">{kicker(w)}</p>
    <h1>{t(w["title"]["am"], w["title"]["en"])}</h1>
    <div class="byline-box">{by}</div>
  </div>
</header>
<div class="page-body wrap">
{READER}
<article class="prose article{" poem-article" if w["kind"] == "poem" else ""}">
{body}
</article>
<p class="end-mark" aria-hidden="true">፨</p>
<nav class="prevnext" aria-label="ተጨማሪ ጽሑፎች · More writings">
  {nav_item(older, "pn-prev", "← የቀደመው", "← Earlier")}
  {nav_item(newer, "pn-next", "አዲሱ →", "Newer →")}
</nav>
<p class="all-link"><a class="more-link" href="{p}writings/">{t("ሁሉም ጽሑፎች", "All writings")}</a></p>
<div class="phone-end">
  {next_button(older, p)}
  <a class="big-btn" href="{p}writings/">{t("ሁሉም ጽሑፎች", "All writings")}</a>
</div>
</div>'''


def figures(body, p):
    """A picture in a writing: <figure class="wfig" data-img="writings/<slug>-<n>"> + an optional <figcaption> with
    <span lang="am">…</span><span lang="en">…</span>. Fills in the <img> (assets/img/<name>.jpg and -sm.jpg)."""
    def one(m):
        name, inner = m.group(2), m.group(3)
        big, sm = f"assets/img/{name}.jpg", f"assets/img/{name}-sm.jpg"
        cap = re.search(r'<span lang="en">(.*?)</span>', inner, re.S)
        alt = esc(re.sub(r"\s+", " ", strip_tags(cap.group(1))).strip()) if cap else ""
        sizes = [(r, jpeg_size(os.path.join(ROOT, r))) for r in (sm, big) if os.path.exists(os.path.join(ROOT, r))]
        srcset = (f' srcset="{", ".join(f"{p}{r} {wh[0]}w" for r, wh in sizes if wh)}" sizes="(max-width: 640px) 92vw, 44rem"'
                  if len(sizes) == 2 and all(wh for _, wh in sizes) else "")
        return f'{m.group(1)}<img src="{p}{big}"{srcset} alt="{alt}"{img_attrs_at(big)} loading="lazy">{inner}</figure>'
    return re.sub(r'(<figure class="wfig" data-img="([^"]+)"[^>]*>)(.*?)</figure>', one, body, flags=re.S)


def next_button(w2, p):
    if not w2:
        return ""
    return (f'<a class="next-btn" href="{w_href(w2, p)}"><span class="nb-label">{t("ቀጣዩ ጽሑፍ ›", "Next ›")}</span>'
            f'<span class="nb-title blk">{t(w2["title"]["am"], w2["title"]["en"])}</span></a>')


def writings_index():
    items = "".join(f'''<li><a href="{w["slug"]}/">
      <span class="kicker">{kicker(w)}</span>
      <span class="wi-title blk">{t(w["title"]["am"], w["title"]["en"])}</span>
      {lx(excerpt(w, "am", 200), excerpt(w, "en", 200), tag="span", cls="wi-ex")}
    </a></li>''' for w in WRITINGS)
    return page_hero("writings") + f'\n<div class="page-body wrap">\n<ol class="writings-list">{items}</ol>\n</div>'


# ---------------------------------------------------------------- paintings
def about_html(item, cls="pt-about"):
    """The free text about a book or painting: paragraphs separated by newlines, Amharic paired with English."""
    a = item.get("about") or {}
    am = [x for x in a.get("am", "").split("\n") if x.strip()]
    en = [x for x in a.get("en", "").split("\n") if x.strip()]
    if not am:
        return ""
    rows = "".join(f'<p lang="am">{esc(x)}</p>' + (f'<p lang="en">{esc(en[i])}</p>' if i < len(en) else "")
                   for i, x in enumerate(am))
    return f'<div class="{cls}">{rows}</div>'


def jpeg_size(path):
    """(width, height) of a JPEG, read from its header (None if the file isn't there yet)."""
    if not os.path.exists(path):
        return None
    with open(path, "rb") as f:
        f.read(2)
        while True:
            m = f.read(2)
            if len(m) < 2 or m[0] != 0xFF:
                return None
            n = int.from_bytes(f.read(2), "big")
            if m[1] in (0xC0, 0xC1, 0xC2):
                f.read(1)
                h, w = int.from_bytes(f.read(2), "big"), int.from_bytes(f.read(2), "big")
                return w, h
            f.read(n - 2)


def img_attrs_at(rel):
    size = jpeg_size(os.path.join(ROOT, rel))
    return f' width="{size[0]}" height="{size[1]}"' if size else ""


def img_attrs(name):
    return img_attrs_in("paintings", name)


def img_attrs_in(folder, name):
    size = jpeg_size(os.path.join(ROOT, "assets", "img", folder, name))
    return f' width="{size[0]}" height="{size[1]}"' if size else ""


def painting_meta(pt):
    y = pt.get("year", "")
    m = pt.get("medium") or {"am": "", "en": ""}
    am = " ፡ ".join(x for x in (y, m["am"]) if x)
    en = " · ".join(x for x in (y, m["en"]) if x)
    return t(am, en) if am else ""


def gallery():
    figs = "".join(f'''
  <figure>
    <a class="frame" href="{pt["slug"]}/"><img src="../assets/img/paintings/{pt["slug"]}-sm.jpg" alt="{esc(pt["alt"])}"{img_attrs(pt["slug"] + "-sm.jpg")} loading="lazy"></a>
    <figcaption><a class="blk" href="{pt["slug"]}/">{t(pt["title"]["am"], pt["title"]["en"])}</a><small>{painting_meta(pt)}</small></figcaption>
  </figure>''' for pt in PAINTINGS)
    return f'<div class="gallery">{figs}\n</div>'


def painting_images(pt, p):
    """The painting's photo; a painting with "slides" (several small works shown together) gets a slideshow:
    the first photo is the group, then each work, with ‹ › buttons (assets/js/main.js)."""
    first = f'<img src="{p}assets/img/paintings/{pt["slug"]}.jpg" alt="{esc(pt["alt"])}"{img_attrs(pt["slug"] + ".jpg")}>'
    slides = pt.get("slides") or []
    if not slides:
        return first
    n = len(slides) + 1
    rest = "".join(f'<img src="{p}assets/img/paintings/{s}.jpg" alt="{esc(pt["alt"])} — {k + 2} / {n}"{img_attrs(s + ".jpg")} loading="lazy" hidden>'
                   for k, s in enumerate(slides))
    return (f'<div class="pt-slides" data-slides>{first}{rest}</div>\n'
            f'  <div class="pt-slide-nav"><button type="button" class="ps-btn" data-step="-1" aria-label="የቀደመው · Previous">‹</button>'
            f'<span class="ps-count" aria-live="polite">1 / {n}</span>'
            f'<button type="button" class="ps-btn" data-step="1" aria-label="ቀጣዩ · Next">›</button></div>')


def painting_page(i, pt):
    p = "../../"
    prev = PAINTINGS[i - 1] if i > 0 else None
    nxt = PAINTINGS[i + 1] if i + 1 < len(PAINTINGS) else None

    def nav_item(pt2, cls, am, en):
        if not pt2:
            return "<span></span>"
        return (f'<a class="{cls}" href="../{pt2["slug"]}/"><span class="label">{t(am, en)}</span>'
                f'<span class="pn-title blk">{t(pt2["title"]["am"], pt2["title"]["en"])}</span></a>')
    next_btn = "" if not nxt else (
        f'<a class="next-btn" href="../{nxt["slug"]}/"><span class="nb-label">{t("ቀጣዩ ሥዕል ›", "Next painting ›")}</span>'
        f'<span class="nb-title blk">{t(nxt["title"]["am"], nxt["title"]["en"])}</span></a>')
    return f'''<div class="painting-page wrap">
<p class="pt-back"><a href="../">{t("‹ ሁሉም ሥዕሎች", "‹ All paintings")}</a></p>
<figure class="pt-figure">
  {painting_images(pt, p)}
  <figcaption>
    <h1 class="pt-title">{t(pt["title"]["am"], pt["title"]["en"])}</h1>
    <p class="pt-meta">{painting_meta(pt)}</p>
    {about_html(pt)}
  </figcaption>
</figure>
<nav class="prevnext" aria-label="ሥዕሎች · Paintings">
  {nav_item(prev, "pn-prev", "← የቀደመው ሥዕል", "← Previous painting")}
  {nav_item(nxt, "pn-next", "ቀጣዩ ሥዕል →", "Next painting →")}
</nav>
<p class="enquire"><a class="more-link" href="{p}contact/">{t("ስለዚህ ሥዕል ይጠይቁ →", "Enquire about this painting →")}</a></p>
<div class="phone-end">
  {next_btn}
  <a class="big-btn" href="../">{t("ሁሉም ሥዕሎች", "All paintings")}</a>
</div>
</div>'''


# ---------------------------------------------------------------- books with cover photos
def book_img(name, small=False):
    """Path (from the site root) of a cover photo; the -sm version if asked for and present."""
    if small and os.path.exists(os.path.join(ROOT, "assets", "img", "books", name + "-sm.jpg")):
        return f"assets/img/books/{name}-sm.jpg", name + "-sm.jpg"
    return f"assets/img/books/{name}.jpg", name + ".jpg"


def book_meta(b, page=False):
    """'2001 ዓ. ም. · 278 ገጽ' etc. The book's own page adds the printer and the price."""
    am, en = [], []
    if b.get("year"):
        am.append(f'{b["year"]} ዓ. ም.'); en.append(b.get("year_en", f'{b["year"]} E.C.'))
    if page and b.get("publisher"):
        am.append(b["publisher"]["am"]); en.append(b["publisher"]["en"])
    if b.get("pages"):
        am.append(f'{b["pages"]} ገጽ'); en.append(f'{b["pages"]} pages')
    if page and b.get("price"):
        am.append(f'ዋጋ፡ {b["price"]} ብር'); en.append(f'{b["price"]} birr')
    sep = " ፡ " if page else " · "
    return t(sep.join(am), " · ".join(en)) if am else ""


SOLD_OUT = ('<span class="sold-out" aria-hidden="true"><span lang="am" class="always">ተሸጦ አልቋል</span>'
            '<span lang="en" class="always">Sold out</span></span>')


def cover_box(b, n, p, small=True, cls="cover"):
    """The shelf cover: the photo if there is one, otherwise a drawn cover with the title."""
    if b["faces"]:
        src, f = book_img(b["faces"][0]["img"], small)
        return (f'<div class="{cls} has-img{" is-sold-out" if b.get("sold_out") else ""}"><img src="{p}{src}" alt=""{img_attrs_in("books", f)} loading="lazy">'
                f'{SOLD_OUT if b.get("sold_out") else ""}</div>')
    return f'<div class="{cls}{" is-sold-out" if b.get("sold_out") else ""}">{SOLD_OUT if b.get("sold_out") else ""}<span class="cover-title">{b["title"]["am"]}</span><span class="cover-no">{GEEZ[n] if n < len(GEEZ) else n}</span></div>'


def book_title_en_plain(b):
    return strip_tags(b["title"]["en"])


def newest_block():
    b = next((x for x in BOOKS if x.get("newest")), None)
    if not b:
        return ""
    s = b["slug"]
    cover = cover_box(b, 0, "../", small=True, cls="newest-img")
    sub_ = f'<p class="newest-sub">{t(b["sub"]["am"], b["sub"]["en"])}</p>' if b.get("sub") else ""
    about = f'<p class="newest-about">{t(b["about"]["am"], b["about"]["en"])}</p>' if b.get("about") else ""
    motto = (f'<blockquote class="newest-motto"><p lang="am">{b["motto"]["am"]}</p><p lang="en">{b["motto"]["en"]}</p></blockquote>'
             if b.get("motto") else "")
    see = (t("ፊትና ጀርባውን ይመልከቱ →", "See the front and back →") if len(b["faces"]) > 1
           else t("ስለ መጽሐፉ →", "About the book →"))
    return f'''<section class="newest" aria-labelledby="newest-h">
  <a class="newest-cover" href="{s}/">{cover}</a>
  <div class="newest-text">
    <p class="eyebrow">{t("አዲሱ መጽሐፍ", "The Newest Book")}</p>
    <h2 id="newest-h"><a href="{s}/">{t(b["title"]["am"], b["title"]["en"])}</a></h2>
    {sub_}
    {about}
    {motto}
    <p class="shelf-meta">{book_meta(b, page=True)}</p>
    <p class="newest-links"><a class="more-link" href="{s}/">{see}</a><a class="more-link" href="#where-to-buy">{t("የት ይገኛል? →", "Where to find it →")}</a></p>
  </div>
</section>'''


def shelf():
    rest = BOOKS  # every book, the newest included (it is also featured above)
    items = "".join(f'''
    <figure class="shelf-item">
      <a class="cover-link" href="{b["slug"]}/" aria-hidden="true" tabindex="-1">{cover_box(b, n, "../")}</a>
      <figcaption><h3 lang="am" class="always"><a href="{b["slug"]}/">{b["title"]["am"]}</a></h3><p lang="en">{b["title"]["en"]}</p>{f'<p class="shelf-meta">{book_meta(b)}</p>' if book_meta(b) else ""}</figcaption>
    </figure>''' for n, b in enumerate(rest, 1))
    return f'  <div class="shelf">{items}\n  </div>'


def book_page(i, b):
    p = "../../"
    faces = b["faces"]
    n = BOOKS.index(b) + 1
    if faces:
        figs = "".join(
            f'''
    <figure class="flip-face{" is-on" if k == 0 else ""}{" is-sold-out" if b.get("sold_out") else ""}" data-face="{k}"><img src="{p}{book_img(f["img"])[0]}" alt="{esc(b["title"]["am"])} — {esc(f["label"]["en"].lower())} cover"{img_attrs_in("books", book_img(f["img"])[1])}{"" if k == 0 else ' loading="lazy"'}>{SOLD_OUT if b.get("sold_out") and k == 0 else ""}</figure>'''
            for k, f in enumerate(faces))
        arrows = len(faces) > 1
        tabs = "".join(f'<button type="button" data-flip-to="{k}" aria-pressed="{str(k == 0).lower()}">{t(f["label"]["am"], f["label"]["en"])}</button>'
                       for k, f in enumerate(faces))
        viewer = f'''<div class="flip" data-flip>
  <div class="flip-stage">
    {'<button type="button" class="flip-arrow flip-prev" data-flip-go="-1" aria-label="ቀዳሚ · Previous"><span aria-hidden="true">‹</span></button>' if arrows else ""}{figs}
    {'<button type="button" class="flip-arrow flip-next" data-flip-go="1" aria-label="ቀጣይ · Next"><span aria-hidden="true">›</span></button>' if arrows else ""}
  </div>
  {f'<div class="flip-tabs" role="group" aria-label="ሽፋን · Cover">{tabs}</div>' if arrows else ""}
</div>'''
    else:
        viewer = f'<div class="book-drawn">{cover_box(b, n, p, small=False)}</div>'
    prev = BOOKS[i - 1] if i > 0 else None
    nxt = BOOKS[i + 1] if i + 1 < len(BOOKS) else None

    def nav_item(b2, cls, am, en):
        if not b2:
            return "<span></span>"
        return (f'<a class="{cls}" href="../{b2["slug"]}/"><span class="label">{t(am, en)}</span>'
                f'<span class="pn-title blk">{t(b2["title"]["am"], b2["title"]["en"])}</span></a>')
    next_btn = "" if not nxt else (
        f'<a class="next-btn" href="../{nxt["slug"]}/"><span class="nb-label">{t("ቀጣዩ መጽሐፍ ›", "Next book ›")}</span>'
        f'<span class="nb-title blk">{t(nxt["title"]["am"], nxt["title"]["en"])}</span></a>')
    sub_ = f'<p class="newest-sub">{t(b["sub"]["am"], b["sub"]["en"])}</p>' if b.get("sub") else ""
    about = about_html(b)
    meta = book_meta(b, page=True)
    return f'''<div class="painting-page book-page wrap">
<p class="pt-back"><a href="../">{t("‹ ሁሉም መጻሕፍት", "‹ All books")}</a></p>
{viewer}
<div class="pt-caption">
  <h1 class="pt-title">{t(b["title"]["am"], b["title"]["en"])}</h1>
  {sub_}
  {about}
  {f'<blockquote class="newest-motto book-motto"><p lang="am">{b["motto"]["am"]}</p><p lang="en">{b["motto"]["en"]}</p></blockquote>' if b.get("motto") else ""}
  {f'<p class="pt-meta">{meta}</p>' if meta else ""}
</div>
{('<p class="sold-note">' + t("ይህ መጽሐፍ ተሸጦ አልቋል።", "This book is sold out.") + '</p><p class="enquire"><a class="more-link" href="' + p + 'contact/">' + t("ስለ መጽሐፉ ይጠይቁ →", "Ask about this book →") + '</a></p>') if b.get("sold_out") else ('<p class="enquire"><a class="more-link" href="../#where-to-buy">' + t("የት ይገኛል? →", "Where to find it →") + '</a></p>')}
<nav class="prevnext" aria-label="መጻሕፍት · Books">
  {nav_item(prev, "pn-prev", "← የቀደመው መጽሐፍ", "← Previous book")}
  {nav_item(nxt, "pn-next", "ቀጣዩ መጽሐፍ →", "Next book →")}
</nav>
<div class="phone-end">
  {next_btn}
  <a class="big-btn" href="../">{t("ሁሉም መጻሕፍት", "All books")}</a>
</div>
</div>'''


# ---------------------------------------------------------------- page shell
def person(base):
    return {"@type": "Person", "@id": f"{base}/#person", "name": SITE["author"],
            "alternateName": [AUTHOR_AM, "Yitbarek Gessese", "Yitbarek Gesesse", "Yitbarek Merra", "ይትባረክ ገሠሠ",
                              "Memhir Yitbarek Gessese Merra", "መምህር ይትባረክ ገሠሠ መራ"],
            "url": f"{base}/",
            "description": ("Ethiopian historian, painter, deacon and author of more than a dozen books on the "
                            "Ethiopian Orthodox tradition, Ge’ez, qene, history and the Bahre Kemer number system."),
            "jobTitle": "Historian, painter and author",
            "alumniOf": {"@type": "CollegeOrUniversity", "name": "Addis Ababa University"},
            "email": "mailto:yigeme.yg7@gmail.com", "telephone": "+251913547463",
            "address": {"@type": "PostalAddress", "addressLocality": "Addis Ababa", "addressCountry": "ET"},
            "knowsAbout": ["Ethiopian Orthodox Tewahedo tradition", "Qene", "Ge’ez", "Ethiopian painting",
                           "Bahre Kemer", "Bahire Hasab", "Ethiopian history"]}


def jsonld(slug, url, extra=None):
    base = SITE["url"].rstrip("/")
    graph = []
    if slug == "index":
        graph = [{"@type": "WebSite", "@id": f"{base}/#site", "name": "ባሕረ ቀመር",
                  "alternateName": ["Bahre Kemer", "Bahrekemer", "Bahire Kemer"], "url": f"{base}/",
                  "inLanguage": ["am", "en"], "author": {"@id": f"{base}/#person"}},
                 person(base)]
    if extra:
        graph.append(extra)
    if not graph:
        return ""
    return f'<script type="application/ld+json">{json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False)}</script>\n'


def book_ld(b, url):
    base = SITE["url"].rstrip("/")
    d = {"@type": "Book", "name": b["title"]["am"], "alternateName": strip_tags(b["title"]["en"]), "url": url,
         "inLanguage": "am", "author": person(base)}
    if b["faces"]:
        d["image"] = f'{base}/{book_img(b["faces"][0]["img"])[0]}'
    if b.get("pages"):
        d["numberOfPages"] = int(b["pages"])
    if b.get("publisher"):
        d["publisher"] = {"@type": "Organization", "name": b["publisher"]["en"]}
    if b.get("price"):
        d["offers"] = {"@type": "Offer", "price": b["price"], "priceCurrency": "ETB"}
    return d


def painting_ld(pt, url):
    base = SITE["url"].rstrip("/")
    return {"@type": "VisualArtwork", "name": pt["title"]["en"], "alternateName": pt["title"]["am"], "url": url,
            "image": f'{base}/assets/img/paintings/{pt["slug"]}.jpg', **({"artMedium": pt["medium"]["en"]} if pt.get("medium") else {}),
            "creator": person(base)}


BOOT = ('(function(){var d=document.documentElement,l="am",r,b;try{var q=new URLSearchParams(location.search);'
        'l=q.get("lang")||localStorage.getItem("lang")||"am";r=localStorage.getItem("read");b=localStorage.getItem("big")}catch(e){}'
        'if(l!=="en")l="am";if(["am","both","en"].indexOf(r)<0)r=l==="en"?"both":"am";if(innerWidth<=640)r=l;'
        'd.className+=" js"+(b==="1"?" big":"");d.setAttribute("data-lang",l);d.setAttribute("data-read",r);d.lang=l;'
        'if(l==="en")document.title=d.getAttribute("data-title-en")})();')


def home_button(p):
    return (f'<p class="pb-bottom"><a class="big-btn" href="{p}./"><span aria-hidden="true">‹</span> '
            f'{t("ወደ መጀመሪያው ገጽ", "Back to the first page")}</a></p>')


def editor_loader(p):
    """Loads edit mode only on a computer that has logged in to the editor (/edit/). Visitors get nothing."""
    return ('<script>try{if(localStorage.getItem("bk-ed"))document.write(\'<link rel="stylesheet" href="' + p + 'assets/edit/edit.css">'
            '<script src="' + p + 'assets/edit/config.js"><\\/script><script src="' + p + 'assets/edit/edit.js" defer><\\/script>\')}catch(e){}</script>')


def stats_loader():
    """Counts visits with GoatCounter (no cookies) once site.json → stats.goatcounter is set. His own visits
    from the editor computer aren't counted."""
    code = (SITE.get("stats") or {}).get("goatcounter", "").strip()
    if not code:
        return ""
    return ('<script>try{if(!localStorage.getItem("bk-ed")){var g=document.createElement("script");g.async=1;'
            'g.src="https://gc.zgo.at/count.js";g.dataset.goatcounter="https://' + code + '.goatcounter.com/count";'
            'document.head.appendChild(g)}}catch(e){}</script>\n')


def render(slug, body, p="", title=None, desc=None, url_path=None, reader=False, back_to=None, image=None, ld=None,
           ed=None, noindex=False, fields=None):
    pg = SITE["pages"].get(slug, SITE["pages"]["index"])
    base = SITE["url"].rstrip("/")
    if url_path is None:
        url_path = "/" if slug in ("index", "404") else f"/{slug}/"
    url = base + url_path
    if title:
        ta, te = title
    elif "title" in pg:
        ta, te = pg["title"]["am"], pg["title"]["en"]
    else:
        ta, te = f'{pg["label"]["am"]} · ባሕረ ቀመር', f'{pg["label"]["en"]} · Bahrekemer'
    if slug == "404":
        ta, te = "ገጹ አልተገኘም · ባሕረ ቀመር", "Page not found · Bahrekemer"
    desc = desc or f'{pg["description"]["am"]} {pg["description"]["en"]}'
    og_path = image or SITE["og_image"]
    og = f'{base}/{og_path}'
    has_og = os.path.exists(os.path.join(ROOT, og_path))
    is_article = url_path.startswith("/writings/") and url_path != "/writings/"
    fonts = "".join(f'<link rel="preload" href="{p}assets/fonts/{f}" as="font" type="font/woff2" crossorigin>\n'
                    for f in ["noto-serif-ethiopic-ethiopic-700-normal.woff2", "noto-serif-ethiopic-ethiopic-400-normal.woff2"])
    seo = '<meta name="robots" content="noindex">\n' if noindex else "" if slug == "404" else f'''<link rel="canonical" href="{url}">
<link rel="alternate" hreflang="am" href="{url}">
<link rel="alternate" hreflang="en" href="{url}?lang=en">
<link rel="alternate" hreflang="x-default" href="{url}">
'''
    ogimg = (f'<meta property="og:image" content="{og}">\n<meta name="twitter:card" content="summary_large_image">\n'
             if has_og else "")
    return f'''<!doctype html>
<html lang="am" data-lang="am" data-read="am" data-title-am="{esc(ta)}" data-title-en="{esc(te)}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="google-site-verification" content="2qinzVbJGqyWP3mJ21NA8HnJ_RhQJbTOh6HNQHyRnwM">
<script>{BOOT}</script>
{editor_loader(p)}
{stats_loader()}<title>{esc(ta)}</title>
<meta name="description" content="{esc(desc)}">
{seo}<meta property="og:type" content="{"article" if is_article else "website"}">
<meta property="og:site_name" content="ባሕረ ቀመር · Bahrekemer">
<meta property="og:title" content="{esc(ta)} | {esc(te)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:locale" content="am_ET">
<meta property="og:locale:alternate" content="en_US">
{ogimg}<meta name="theme-color" content="#ffffff">
<link rel="icon" href="{p}assets/img/favicon.svg" type="image/svg+xml">
{fonts}<link rel="stylesheet" href="{p}assets/css/style.css">
{jsonld(slug, url, ld)}</head>
<body class="page-{slug}{" is-reader" if reader else ""}{" is-article" if is_article else ""}">
{header(slug, p, back_to)}
<main id="main" data-ed="{esc(ed if ed is not None else slug)}"{f' data-fields="{esc(json.dumps(fields, ensure_ascii=False))}"' if fields else ""}>
{body}
{"" if slug in ("index", "404") else home_button(p)}
</main>
{footer(p)}
<script src="{p}assets/js/main.js" defer></script>
</body>
</html>
'''


# ---------------------------------------------------------------- editor (for Yitbarek; see editor/README.md)
def ed_fields_book(b):
    return {"year": b.get("year", ""), "pages": b.get("pages", ""), "publisher": (b.get("publisher") or {}).get("am", ""),
            "price": b.get("price", ""), "sold_out": bool(b.get("sold_out")), "has_about": bool((b.get("about") or {}).get("am"))}


def ed_fields_painting(pt):
    return {"year": pt.get("year", ""), "medium": (pt.get("medium") or {}).get("am", ""),
            "has_about": bool((pt.get("about") or {}).get("am"))}


def build_editor():
    ed = SITE.get("editor", {})
    repo, branch = ed.get("repo", "sygessese/bahrekemer"), ed.get("branch", "dad-edits")
    gc = (SITE.get("stats") or {}).get("goatcounter", "").strip()
    write("assets/edit/config.js",
          f'window.BK_EDITOR_API = {json.dumps(ed.get("api", ""))};\n'
          f'window.BK_RAW = {json.dumps(f"https://raw.githubusercontent.com/{repo}/{branch}/")};\n'
          f'window.BK_STATS = {json.dumps(("https://" + gc + ".goatcounter.com") if gc else "")};\n')
    login = open(os.path.join(ROOT, "editor", "login.html"), encoding="utf-8").read()
    write("edit/index.html", login)
    body = '''<div class="newp wrap" id="newp">
  <div class="kind" role="group">
    <button type="button" data-kind="essay">ድርሰት</button><button type="button" data-kind="poem">ግጥም</button><button type="button" data-kind="qene">ቅኔ</button><button type="button" data-kind="painting">ሥዕል</button><button type="button" data-kind="book">መጽሐፍ</button>
  </div>
  <p class="lbl np-title-lbl">ርእስ</p>
  <div class="np-title" data-field="title" contenteditable="true"></div>
  <div class="np-year-row"><p class="lbl">ዓመት (ዓ.ም.)</p><input class="np-year" data-field="year" inputmode="numeric" maxlength="4"></div>
  <p class="lbl np-text-lbl">ጽሑፉ</p>
  <div class="np-text" data-field="text" contenteditable="true"></div>
  <div class="np-qene" hidden>
    <label><span class="lbl">የቀኘው (ካስፈለገ)</span><input data-q="author" placeholder="ለምሳሌ፡ የመምህር መንክር ግጨው"></label>
    <label><span class="lbl">ሲፈታ (ትርጉሙ)</span><textarea data-q="meaning" rows="4"></textarea></label>
    <label><span class="lbl">ሰሙ (ካለ)</span><textarea data-q="sem" rows="3"></textarea></label>
    <label><span class="lbl">ወርቁ (ካለ)</span><textarea data-q="werq" rows="3"></textarea></label>
    <label><span class="lbl">በባሕረ ቀመር ሒሣብ ሲሠራ (ካለ)</span><textarea data-q="calc" rows="6"></textarea></label>
  </div>
  <div class="np-photos"></div>
  <p class="np-back"><a href="../../">← ወደ መነሻ ገጽ</a></p>
</div>'''
    write("edit/new/index.html", render("edit", body, p="../../", title=("አዲስ · ማስተካከያ · ባሕረ ቀመር", "New · Editor · Bahrekemer"),
                                        url_path="/edit/new/", ed="edit-new", noindex=True))


def write(out, text):
    path = os.path.join(ROOT, out)
    os.makedirs(os.path.dirname(path) or ROOT, exist_ok=True)
    open(path, "w", encoding="utf-8").write(text)


def build():
    written = []
    readers = set(SITE.get("reader_pages", []))
    for slug in SITE["pages"]:
        if slug == "writings":
            continue
        if slug == "index":
            body = build_home()
        else:
            src = os.path.join(ROOT, "content", f"{slug}.html")
            body = open(src, encoding="utf-8").read() if os.path.exists(src) else ""
            reader = READER + "\n" if slug in readers else ""
            body = body.replace("<!--GALLERY-->", gallery())
            body = body.replace("<!--NEWEST-->", newest_block()).replace("<!--SHELF-->", shelf())
            body = page_hero(slug) + f'\n<div class="page-body wrap">\n{reader}{body}\n</div>'
        out = "index.html" if slug == "index" else f"{slug}/index.html"
        write(out, render(slug, body, p="" if slug == "index" else "../", reader=slug in readers))
        written.append(out)

    write("writings/index.html", render("writings", writings_index(), p="../"))
    written.append("writings/index.html")
    for i, w in enumerate(WRITINGS):
        out = f'writings/{w["slug"]}/index.html'
        write(out, render("writings", writing_page(i, w), p="../../", reader=True, ed=f'writings/{w["slug"]}',
                          title=(f'{w["title"]["am"]} · ባሕረ ቀመር', f'{w["title"]["en"]} · Bahrekemer'),
                          desc=f'{strip_tags(excerpt(w, "am", 150))} {strip_tags(excerpt(w, "en", 150))}',
                          url_path=f'/writings/{w["slug"]}/'))
        written.append(out)

    for i, pt in enumerate(PAINTINGS):
        out = f'paintings/{pt["slug"]}/index.html'
        write(out, render("paintings", painting_page(i, pt), p="../../", ed=f'painting:{pt["slug"]}', fields=ed_fields_painting(pt),
                          title=(f'{pt["title"]["am"]} — ሥዕል በ{AUTHOR_AM} · ባሕረ ቀመር', f'{pt["title"]["en"]} — painting by {SITE["author"]} · Bahrekemer'),
                          desc=f'{pt["title"]["am"]} — ሥዕል በ{AUTHOR_AM}። {pt["title"]["en"]} — a painting by {SITE["author"]}.',
                          url_path=f'/paintings/{pt["slug"]}/', back_to=("../", "ሥዕሎች", "Paintings"),
                          image=f'assets/img/paintings/{pt["slug"]}.jpg',
                          ld=painting_ld(pt, f'{SITE["url"].rstrip("/")}/paintings/{pt["slug"]}/')))
        written.append(out)

    for i, b in enumerate(BOOKS):
        out = f'books/{b["slug"]}/index.html'
        en = book_title_en_plain(b)
        write(out, render("books", book_page(i, b), p="../../", ed=f'book:{b["slug"]}', fields=ed_fields_book(b),
                          title=(f'{b["title"]["am"]} — {AUTHOR_AM} · ባሕረ ቀመር', f'{en} — {SITE["author"]} · Bahrekemer'),
                          desc=f'{b["title"]["am"]} — መጽሐፍ በ{AUTHOR_AM}። {en} — a book by {SITE["author"]}.',
                          url_path=f'/books/{b["slug"]}/', back_to=("../", "መጻሕፍት", "Books"),
                          image=f'assets/img/books/{b["faces"][0]["img"]}.jpg' if b["faces"] else None,
                          ld=book_ld(b, f'{SITE["url"].rstrip("/")}/books/{b["slug"]}/')))
        written.append(out)

    build_editor()
    written += ["edit/index.html", "edit/new/index.html"]

    nf = f'''<section class="page-hero"><div class="wrap">
  <p class="kicker">404</p>
  <h1>{t("ገጹ አልተገኘም", "Page not found")}</h1>
  <p class="lede blk">{t("የፈለጉት ገጽ የለም ወይም ተዛውሯል።", "The page you were looking for doesn’t exist or has moved.")}</p>
  <p><a class="more-link" href="/">{t("ወደ መነሻ ገጽ ይመለሱ →", "Return to the home page →")}</a></p>
</div></section>'''
    write("404.html", render("404", nf, p="/"))
    written.append("404.html")

    base = SITE["url"].rstrip("/")
    today = date.today().isoformat()
    locs = [base + "/" if s == "index" else f"{base}/{s}/" for s in SITE["pages"]]
    locs += [f'{base}/writings/{w["slug"]}/' for w in WRITINGS]
    locs += [f'{base}/paintings/{pt["slug"]}/' for pt in PAINTINGS]
    locs += [f'{base}/books/{b["slug"]}/' for b in BOOKS]
    urls = [f'''  <url><loc>{loc}</loc><lastmod>{today}</lastmod>
    <xhtml:link rel="alternate" hreflang="am" href="{loc}"/>
    <xhtml:link rel="alternate" hreflang="en" href="{loc}?lang=en"/>
  </url>''' for loc in locs]
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n'
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
          + "\n".join(urls) + "\n</urlset>\n")
    write("robots.txt", f"User-agent: *\nAllow: /\nDisallow: /content/\nDisallow: /sync/\nDisallow: /edit/\nSitemap: {base}/sitemap.xml\n")
    print(f"Built {len(written)} pages + sitemap.xml, robots.txt")


if __name__ == "__main__":
    build()
