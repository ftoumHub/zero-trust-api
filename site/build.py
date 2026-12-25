#!/usr/bin/env python3
"""Assemble le tutoriel dans site/dist : diagrammes ArchiMate et d'activité, extraits de code, captures du lab."""
import re
import shutil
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
shutil.copy(SITE / "style.css", DIST)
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


def diagram(match):
    name, caption = (part.strip() for part in match.group(1).split("|"))
    title = escape(VIEWS[name]().title, quote=True)
    return (f'<figure class="diagram"><a href="diagrams/{name}.svg" title="Ouvrir en grand"><img src="diagrams/{name}.svg" alt="{title}"></a>'
            f"<figcaption>{caption}</figcaption></figure>")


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


html = (SITE / "tutoriel.html").read_text(encoding="utf-8")
for tag, render in (("code", code), ("diagram", diagram), ("shot", shot)):
    html = re.sub(r"\{\{" + tag + r" (.+?)\}\}", render, html)
html = html.replace("{{bricks}}", sections("BRIQUES.md")).replace("{{resources}}", sections("RESSOURCES.md"))
steps = re.findall(r'<section id="([^"]+)">\s*<h2>(.+?)</h2>', html)
html = html.replace("{{nav}}", "\n".join(f'<li><a href="#{i}">{t}</a></li>' for i, t in steps)).replace("{{repo}}", REPO)
if "{{" in html:
    raise SystemExit("Marqueur non remplacé : " + html[html.index("{{"):][:60])
(DIST / "index.html").write_text(html, encoding="utf-8")
print(f"{DIST} : {len(steps)} étapes, {len(VIEWS)} diagrammes")
