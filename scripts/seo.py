"""The part of <head> that search engines, link previews and reference managers read.

Every page gets exactly one block, between the two seo comments. Pages made from the
template of index.html have its block replaced, never repeated."""

from __future__ import annotations

import html
import json
import re

START, END = "<!--seo-->", "<!--/seo-->"
BLOCK = re.compile(re.escape(START) + ".*?" + re.escape(END), re.S)
NAME = "Awesome Bangla NLP"
DOI = "https://doi.org/10.5281/zenodo.25632289"


def esc(s) -> str:
    return html.escape(str(s), quote=True)


def clip(s: str, n: int) -> str:
    """Shorten at a word, never in the middle of one."""
    s = " ".join(str(s).split())
    return s if len(s) <= n else s[: n - 1].rsplit(" ", 1)[0].rstrip(" ,.;:(") + "…"


def place(p: dict) -> str:
    """Venue and year, without saying the year twice."""
    v, y = p.get("v") or "", str(p.get("y") or "")
    return v if y and y in v else ", ".join(x for x in (v, y) if x)


def block(site: str, path: str, title: str, desc: str, *, og: str = "", card: str = "assets/share.png", kind: str = "website",
          alt: str = "", tags: list[tuple[str, str]] | None = None, ld: list[dict] | None = None, index: bool = True) -> str:
    url = site + ("" if path == "index.html" else path)
    og = og or re.sub(r"\s*\|\s*" + NAME + "$", "", title)
    out = [START, f"<title>{esc(title)}</title>", f'<meta name="description" content="{esc(clip(desc, 300))}">',
           f'<link rel="canonical" href="{esc(url)}">',
           '<meta name="robots" content="max-image-preview:large">' if index else '<meta name="robots" content="noindex">',
           '<meta name="theme-color" content="#11142B">']
    for k, v in (("og:site_name", NAME), ("og:type", kind), ("og:title", og), ("og:description", clip(desc, 200)), ("og:url", url),
                 ("og:image", site + card), ("og:image:type", "image/png"), ("og:image:width", "1200"), ("og:image:height", "630"),
                 ("og:image:alt", alt or og), ("og:locale", "en_US")):
        out.append(f'<meta property="{k}" content="{esc(v)}">')
    out.append('<meta name="twitter:card" content="summary_large_image">')
    out += [f'<meta name="{k}" content="{esc(v)}">' for k, v in tags or [] if v]
    if ld:
        graph = {"@context": "https://schema.org", "@graph": ld}
        out.append('<script type="application/ld+json">' + json.dumps(graph, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c") + "</script>")
    return "\n".join(out + [END])


def put(page: str, new: str) -> str:
    assert len(BLOCK.findall(page)) == 1, "a page needs exactly one seo block"
    return BLOCK.sub(lambda _: new, page)


def trail(site: str, steps: list[tuple[str, str]]) -> dict:
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i, "name": n, "item": site + ("" if u == "index.html" else u)} for i, (n, u) in enumerate(steps, 1)]}


def dataset(site: str) -> dict:
    """Read by Google Dataset Search."""
    return {"@type": "Dataset", "name": "Bangla NLP Papers and Resources", "url": site + "about.html", "sameAs": DOI, "identifier": DOI,
            "description": "Research papers on Bangla (Bengali) natural language processing with titles, authors, abstracts, venues, task and contribution "
                           "labels and citation links, together with Bangla datasets and models from the Hugging Face Hub. Collected from the ACL Anthology, "
                           "OpenReview, arXiv and journals, and updated every month.",
            "keywords": ["Bangla", "Bengali", "natural language processing", "NLP", "computational linguistics", "bibliography", "low-resource languages"],
            "license": "https://creativecommons.org/licenses/by/4.0/", "isAccessibleForFree": True, "creator": {"@type": "Person", "name": "Adib Sakhawat", "url": "https://sakhadib.github.io/"},
            "distribution": [{"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": site + f} for f in ("papers.json", "datasets.json", "models.json")]}


# The pages that are written by hand. (file, title, description, share image)
HAND = [
    ("index.html", "Awesome Bangla NLP: every Bangla (Bengali) NLP paper, dataset and model",
     "Search every Bangla (Bengali) NLP paper in one list, by title, author, topic and year. With citations, BibTeX, datasets, models, topic guides and research ideas. Updated monthly.", "assets/share.png"),
    ("datasets.html", "Bangla datasets for NLP, speech and OCR | Awesome Bangla NLP",
     "Find Bangla (Bengali) datasets on Hugging Face by task, data type and licence: sentiment, translation, speech, OCR, question answering and more, linked to their papers.", "cards/page/datasets.png"),
    ("models.html", "Bangla language, speech and vision models | Awesome Bangla NLP",
     "Find Bangla (Bengali) models on Hugging Face by task, type and licence: LLMs, BERT models, speech recognition, translation and more, linked to their papers.", "cards/page/models.png"),
    ("stats.html", "Bangla NLP research in numbers | Awesome Bangla NLP",
     "Thirty years of Bangla (Bengali) NLP research in charts: growth by task, venues, authors, methods, and the gap between papers, datasets and models.", "cards/page/stats.png"),
]


def hand_page(site: str, name: str) -> str:
    f, title, desc, card = next(x for x in HAND if x[0] == name)
    ld = ([{"@type": "WebSite", "name": NAME, "alternateName": ["Awesome Bangla NLP Papers", "Bangla NLP papers"], "url": site, "inLanguage": "en",
            "publisher": {"@type": "Person", "name": "Adib Sakhawat", "url": "https://sakhadib.github.io/"}}] if f == "index.html"
          else [trail(site, [("Papers", "index.html"), (title.split(" | ")[0], f)])])
    return block(site, f, title, desc, card=card, ld=ld)
