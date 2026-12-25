#!/usr/bin/env python3
"""Assemble le site dans site/dist, une page par section de tutoriel.html : diagrammes ArchiMate et d'activité, extraits de code, captures du lab."""
import json
import re
import shutil
import unicodedata
from html import escape
from pathlib import Path

from activities import ACTIVITIES
from views import VIEWS

VIEWS = VIEWS | ACTIVITIES
SITE = Path(__file__).parent
ROOT = SITE.parent
DIST = SITE / "dist"
REPO = "https://github.com/ftoumHub/zero-trust-api"

shutil.rmtree(DIST, ignore_errors=True)
(DIST / "diagrams").mkdir(parents=True)
for name, view in VIEWS.items():
    (DIST / "diagrams" / f"{name}.svg").write_text(view().svg(), encoding="utf-8")
shutil.copytree(ROOT / "docs" / "images", DIST / "images")
shutil.copytree(ROOT / "docs" / "logos", DIST / "logos")
shutil.copytree(SITE / "fonts", DIST / "fonts")
for asset in ("style.css", "site.js"):
    shutil.copy(SITE / asset, DIST)
(DIST / ".nojekyll").touch()


def code(match):
    """{{code fichier | première ligne contient | dernière ligne contient}} : échoue si la source a changé."""
    path, first, last = (part.strip() for part in match.group(1).split("|"))
    lines = (ROOT / path).read_text(encoding="utf-8").splitlines()
    start = next((i for i, l in enumerate(lines) if first in l), None)
    end = next((i for i, l in enumerate(lines) if start is not None and i >= start and last in l), None)
    if start is None or end is None:
        raise SystemExit(f"Extrait introuvable dans {path} : {first} ... {last}")
    block = lines[start:end + 1]
    indent = min(len(l) - len(l.lstrip()) for l in block if l.strip())
    body = escape("\n".join(l[indent:] for l in block))
    return (f'<figure class="code"><figcaption><a href="{REPO}/blob/main/{path}#L{start+1}-L{end+1}">{path}</a></figcaption>'
            f'<pre tabindex="0"><code>{body}</code></pre></figure>')


def picture(name, view, alt):
    w, h = re.search(r'viewBox="0 0 (\S+) (\S+)"', view).groups()
    return f'<img src="diagrams/{name}.svg" width="{float(w):.0f}" height="{float(h):.0f}" alt="{escape(alt, quote=True)}">'


def diagram(match):
    """Un diagramme d'activité est découpé en parties, une par écran ; le lien ouvre toujours le schéma entier."""
    name, caption = (part.strip() for part in match.group(1).split("|"))
    view = VIEWS[name]()
    link = f'<a href="diagrams/{name}.svg" title="Ouvrir le schéma entier">'
    if name not in ACTIVITIES:
        return f'<figure class="diagram">{link}{picture(name, view.svg(), view.title)}</a><figcaption>{caption}</figcaption></figure>'
    pieces, out = view.parts(), []
    for i, piece in enumerate(pieces, 1):
        (DIST / "diagrams" / f"{name}_{i}.svg").write_text(piece, encoding="utf-8")
        label = f"Partie {i} sur {len(pieces)}"
        out.append(f'<figure class="diagram part" id="{name}_{i}" data-label="{label}">{link}{picture(f"{name}_{i}", piece, f"{view.title}, {label.lower()}")}</a>'
                   f"<figcaption><strong>{label}.</strong> {caption}</figcaption></figure>")
    return f'<div class="parts">{"".join(out)}</div>'


def shot(match):
    name, caption = (part.strip() for part in match.group(1).split("|"))
    files = list((ROOT / "docs" / "images").glob(f"*-{name}.png"))
    if len(files) != 1:
        raise SystemExit(f"Capture introuvable : {name}")
    return (f'<figure class="shot"><a href="images/{files[0].name}" title="Ouvrir en grand"><img src="images/{files[0].name}" width="1280" height="800" loading="lazy" '
            f'alt="{escape(caption, quote=True)}"></a><figcaption>{caption}</figcaption></figure>')


def sections(name):
    """Rubriques d'un fichier de docs/ : même texte dans le dépôt et sur le site."""
    def inline(text):
        text = escape(text, quote=False)
        text = re.sub(r"`(.+?)`", r"<code>\1</code>", text)
        text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
        return re.sub(r"\[(.+?)\]\((.+?)\)", lambda m: f'<a href="{m[2] if "://" in m[2] else REPO + "/blob/main/docs/" + m[2]}">{m[1]}</a>', text)

    source = (ROOT / "docs" / name).read_text(encoding="utf-8")
    cards, _, note = source[source.index("\n## "):].partition("\n---\n")
    out = []
    for card in cards.split("\n## ")[1:]:
        title, body = card.split("\n", 1)
        image = re.search(r'<img src="(logos/.+?)"', body)
        body = re.sub(r"<img .+?>", "", body)
        icon = f'<img src="{image[1]}" width="28" height="28" alt="">' if image else ""
        out.append(f'<h3 class="brick">{icon}{inline(title)}</h3>')
        for block in re.split(r"\n\s*\n", body.strip()):
            lines = block.strip().split("\n")
            if lines[0].startswith("- "):
                out.append("<ul>" + "".join(f"<li>{inline(l[2:])}</li>" for l in lines) + "</ul>")
            else:
                out.append(f"<p>{inline(' '.join(lines))}</p>")
    if note:
        out.append(f'<p class="note">{inline(" ".join(note.split()))}</p>')
    return "\n".join(out)


def slug(text):
    text = unicodedata.normalize("NFD", re.sub(r"<.+?>", "", text)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")


MEDIA = ("<figure", "<pre", '<div class="table"', '<div class="parts"')


def rows(html):
    """Place chaque texte à gauche de l'illustration qui le suit ; un texte sans illustration occupe la largeur."""
    blocks, position = [], 0
    while match := re.compile(r"\s*<(\w+)").match(html, position):
        tag, depth = match[1], 0
        for t in re.compile(rf"<(/?){tag}\b").finditer(html, position):
            depth += -1 if t[1] else 1
            if depth == 0:
                end = html.index(">", t.end()) + 1
                break
        blocks.append(html[position:end].strip())
        position = end
    if html[position:].strip():
        raise SystemExit("Contenu hors balise : " + html[position:].strip()[:60])
    out, text, media = [], [], []

    def flush():
        if media:
            wide = " wide" if "diagram" in media[0] else ""
            alone = "" if text else " alone"
            out.append(f'<div class="row{wide}{alone}">' + (f'<div>{"".join(text)}</div>' if text else "") + f'<div>{"".join(media)}</div></div>')
        elif text:
            long = " columns" if len(re.sub(r"<.+?>", "", "".join(text))) > 700 else ""
            out.append(f'<div class="prose{long}">{"".join(text)}</div>')
        text.clear()
        media.clear()
    for block in blocks:
        if block.startswith(MEDIA):
            media.append(block)
        else:
            if media:
                flush()
            text.append(block)
    flush()
    return "\n".join(out)


source = (SITE / "tutoriel.html").read_text(encoding="utf-8")
for tag, render in (("code", code), ("diagram", diagram), ("shot", shot)):
    source = re.sub(r"\{\{" + tag + r" (.+?)\}\}", render, source)
source = source.replace("{{bricks}}", sections("BRIQUES.md")).replace("{{resources}}", sections("RESSOURCES.md")).replace("{{repo}}", REPO)
if "{{" in source:
    raise SystemExit("Marqueur non remplacé : " + source[source.index("{{"):][:60])

# Espaces insécables avant la ponctuation double, hors du code et des balises.
source = "".join(part if part.startswith("<") else re.sub(r" (?=[:;?!»])|(?<=«) ", "\u00a0", part)
                 for part in re.split(r"(<pre.*?</pre>|<[^>]+>)", source, flags=re.S))
pages, groups = [], []
for attributes, title, body in re.findall(r"<section (.+?)>\s*<h2>(.+?)</h2>(.+?)</section>", source, re.S):
    data = dict(re.findall(r'([\w-]+)="(.*?)"', attributes))
    page = dict(id=data["id"], title=title, url=data["id"] + ".html", number=len(pages) + 1, panels=[])
    if data.get("data-group"):
        groups.append((data["data-group"], []))
    groups[-1][1].append(page)
    pages.append(page)
    if data.get("data-grid"):  # « n, titre » : les n premières rubriques, puis les autres dans un second onglet
        intro, *cards = re.split(r"(?=<h3)", body)
        count, other = data["data-grid"].split(", ")
        for key, name, text, part in ((page["id"], data["data-tab"], rows(intro), cards[:int(count)]), (slug(other), other, "", cards[int(count):])):
            page["panels"].append((key, name, text + '<div class="cards">' + "".join(f"<div>{c.strip()}</div>" for c in part) + "</div>"))
        continue
    first, *rest = re.split(r"(?=<h3)", body)
    page["panels"].append((page["id"], data.get("data-tab"), rows(first)))
    for part in rest:
        heading = re.match(r"<h3(.*?)>(.+?)</h3>", part)
        given = re.search(r'id="(.+?)"', heading[1])
        page["panels"].append((given[1] if given else slug(heading[2]), heading[2], rows(part[heading.end():])))

# Adresse de chaque ancre, pour les liens entre pages et pour les anciennes adresses « /#ancre ».
where = {}
for page in pages:
    for key, _, content in page["panels"]:
        if key in where:
            raise SystemExit(f"Ancre en double : {key}")
        where[key] = page["url"] if key == page["id"] else f'{page["url"]}#{key}'
        where |= {part: f'{page["url"]}#{part}' for part in re.findall(r'class="diagram part" id="(.+?)"', content)}


def summary(current=None):
    return "".join(f'<section><h2>{name}</h2><ol start="{members[0]["number"]}">'
                   + "".join(f'<li><a href="{p["url"]}"{" aria-current=\"page\"" if p is current else ""}>{p["title"]}</a></li>' for p in members)
                   + "</ol></section>" for name, members in groups)


def last_stop(page):
    key, _, content = page["panels"][-1]
    return where[(re.findall(r'class="diagram part" id="(.+?)"', content) or [key])[-1]]


def render(page):
    content = []
    for key, name, body in page["panels"]:
        head = f"<h2>{name}</h2>" if name else ""
        content.append(f'<section class="panel" id="{key}">{head}{body}</section>')
    tabs = "".join(f'<a href="#{key}">{name}</a>' for key, name, _ in page["panels"]) if len(page["panels"]) > 1 else ""
    index = page["number"] - 1
    before = (last_stop(pages[index - 1]), pages[index - 1]["title"]) if index else ("index.html", "Accueil")
    after = (pages[index + 1]["url"], pages[index + 1]["title"]) if page is not pages[-1] else ("index.html", "Accueil")
    html = PAGE.format(title=f'{page["title"]} · Application zero-trust', repo=REPO, menu=summary(page), kind="step", main=(
        f'<h1><span>{page["number"]}.</span> {page["title"]}</h1>\n'
        + (f'<nav class="tabs" aria-label="Dans cette page">{tabs}</nav>\n' if tabs else "") + "\n".join(content)
        + f'\n<nav class="pager" aria-label="Page précédente et suivante"><a rel="prev" href="{before[0]}"><b>Précédent</b> <span>{before[1]}</span></a>'
          f'<a rel="next" href="{after[0]}"><b>Suivant</b> <span>{after[1]}</span></a></nav>'))
    here = {key for key, _, _ in page["panels"]}
    return re.sub(r'href="#([^"]+)"', lambda m: m[0] if m[1] in here else f'href="{where[m[1]]}"', html)


PAGE = (SITE / "page.html").read_text(encoding="utf-8")
for page in pages:
    (DIST / page["url"]).write_text(render(page), encoding="utf-8")
home = (SITE / "accueil.html").read_text(encoding="utf-8").replace("{{summary}}", summary()).replace("{{repo}}", REPO).replace("{{anchors}}", json.dumps(where))
(DIST / "index.html").write_text(PAGE.format(title="Construire une application zero-trust avec Spring Boot et Vue", repo=REPO, menu=summary(), kind="home", main=home), encoding="utf-8")
print(f"{DIST} : accueil et {len(pages)} pages, {len(VIEWS)} diagrammes")
