"""Conservative author identity resolution using identifiers from OpenAlex.

An ORCID checksum validates syntax, not ownership. Never infer an ORCID
from a name alone; unresolved names retain a separate provisional profile.
"""
from collections import Counter, defaultdict
import re
import unicodedata
from hashlib import sha256

from people import canonical, key, slug, tidy


def orcid(value):
    if not isinstance(value, str):
        return None
    # ASCII-only digit groups preserve strict identifier validation.
    m = re.fullmatch(r"(?:https?://orcid\.org/)?((?a:\d{4}-\d{4}-\d{4}-\d{3}[\dX]))", value.strip().upper(), re.I)
    if not m:
        return None
    ident = m.group(1)
    total = 0
    for digit in ident.replace("-", "")[:-1]:
        total = (total + int(digit)) * 2
    check = (12 - total % 11) % 11
    expected = "X" if check == 10 else str(check)
    return ident if ident[-1] == expected else None


def openalex_id(value):
    if not isinstance(value, str):
        return None
    m = re.fullmatch(r"(?:https?://openalex\.org/)?(A[1-9](?a:\d*))", value.strip(), re.I)
    ident = m.group(1).upper() if m else None
    # Historical shared NULL/deleted-author IDs, not personal identities.
    return ident if ident not in {"A9999999999", "A5317838346"} else None


def printed_name(value):
    if not isinstance(value, str):
        return ""
    n = " ".join(value.split())
    if n.count(",") == 1:
        last, first = [t.strip() for t in n.split(",")]
        n = f"{first} {last}".strip()
    return tidy(n)


def has_non_latin_letters(name):
    return any(c.isalpha() and "LATIN" not in unicodedata.name(c, "") for c in name)


def match_key(name):
    # Do not strip Indic vowel signs or merge distinct non-Latin names.
    if has_non_latin_letters(name):
        return " ".join("".join(c if unicodedata.category(c)[0] in "LMN" else " " for c in
                                unicodedata.normalize("NFC", name).casefold()).split())
    return key(name)


def extract(work):
    rows = []
    for x in work.get("authorships") or []:
        if not isinstance(x, dict):
            continue
        a = x.get("author") or {}
        if not isinstance(a, dict):
            a = {}
        raw = printed_name(x.get("raw_author_name"))
        display = printed_name(a.get("display_name"))
        rows.append({"name": raw or display, "display": display,
                     "orcid": orcid(a.get("orcid")), "id": openalex_id(a.get("id")),
                     "raw_orcid": orcid(x.get("raw_orcid")),
                     "observed_orcids": sorted({o for v in a.get("observed_orcids") or [] if (o := orcid(v))})})
    return rows


def align(names, rows):
    """Match an ordered byline; otherwise only mutually unique name matches.

    No positional guessing for a changed/reordered byline. A raw name takes
    precedence over a potentially unrelated author entity's display name.
    """
    rows = [r if isinstance(r, dict) else {} for r in rows]
    nkeys = [match_key(n) for n in names]
    rkeys = [match_key(printed_name(r.get("name") or r.get("display"))) for r in rows]
    if len(names) == len(rows) and all(nkeys) and nkeys == rkeys:
        return rows
    nc, rc = Counter(nkeys), Counter(rkeys)
    lookup = {k: r for k, r in zip(rkeys, rows) if k and rc[k] == 1}
    return [lookup.get(k, {}) if nc[k] == 1 else {} for k in nkeys]


def author_ids(p):
    return p["ai"] if "ai" in p else [slug(n) for n in p.get("a", [])]


def labels(papers):
    return {i: n for p in papers for i, n in zip(author_ids(p), p.get("a", []))}


def orcid_claims(row):
    """Retain conflicting evidence rather than silently trusting a primary ID."""
    candidates = [row.get("orcid"), row.get("raw_orcid"), *(row.get("observed_orcids") or [])]
    return {o for value in candidates if (o := orcid(value))}


def explicit_orcid(row):
    # The publisher-deposited work-level ORCID takes precedence; an author
    # profile with multiple observed ORCIDs cannot identify this authorship.
    raw = orcid(row.get("raw_orcid"))
    candidates = orcid_claims(row)
    return raw or (next(iter(candidates)) if len(candidates) == 1 else None)


def collect_claims(matched):
    claims = defaultdict(set)
    for rows in matched:
        for row in rows:
            a = openalex_id(row.get("id"))
            if a:
                claims[a].update(orcid_claims(row))
    return claims


def identity_for(name, row, show, claims):
    o, a = explicit_orcid(row), openalex_id(row.get("id"))
    conflict = len(orcid_claims(row)) > 1 or bool(a and len(claims[a]) > 1)
    if not o and a and len(claims[a]) == 1:
        o = next(iter(claims[a]))
    if o:
        ident = "id-orcid-" + o.lower()
    elif a:
        ident = "id-openalex-" + a.lower()
    else:
        # Preserve non-Latin distinctions and reserve identifier namespaces.
        k = match_key(name) if has_non_latin_letters(name) else match_key(show[name])
        ident = "id-name-" + sha256(k.encode()).hexdigest()[:24]
    return ident, o, a, conflict


def add_profile(name, row, show, claims, profiles, forms, legacy):
    ident, o, a, conflict = identity_for(name, row, show, claims)
    profile = profiles.setdefault(ident, {"orcid": o, "openalex": [], "conflict": False, "name": ""})
    if a and a not in profile["openalex"]:
        profile["openalex"].append(a)
    profile["conflict"] |= conflict
    display = tidy(name)
    if not (o or a) and name.isascii():
        display = show[name]
    forms[ident][display] += 1
    for old in (slug(name), slug(show[name])):
        legacy[old].add(ident)
    return ident


def collect_profiles(papers, matched, show, claims):
    profiles, forms, legacy = {}, defaultdict(Counter), defaultdict(set)
    for paper, rows in zip(papers, matched):
        ids, names = [], []
        for name, row in zip(paper["a"], rows):
            ident = add_profile(name, row, show, claims, profiles, forms, legacy)
            if ident not in ids:
                ids.append(ident)
                names.append(name)
        paper["ai"], paper["a"] = ids, names
    for ident, profile in profiles.items():
        counts = forms[ident]
        profile["name"] = min(counts, key=lambda n, counts=counts: (-counts[n], n.casefold(), n))
        profile["openalex"].sort()
    return profiles, legacy


def retain_legacy_names(papers, profiles, legacy):
    # Keep existing name URLs when unambiguous; homonyms get a choice page.
    rename = {}
    for ident, profile in profiles.items():
        old = slug(profile["name"])
        if ident.startswith("id-name-") and not old.startswith("id-") and legacy[old] == {ident}:
            rename[ident] = old
    profiles = {rename.get(i, i): profile for i, profile in profiles.items()}
    legacy = {old: {rename.get(i, i) for i in ids} for old, ids in legacy.items()}
    for paper in papers:
        paper["ai"] = [rename.get(i, i) for i in paper["ai"]]
        paper["a"] = [profiles[i]["name"] for i in paper["ai"]]
    return profiles, legacy


def retain_openalex_aliases(profiles, legacy, claims):
    # OpenAlex-only URLs survive a later unambiguous ORCID assignment.
    for ident, profile in profiles.items():
        if profile["orcid"]:
            for a in profile["openalex"]:
                if len(claims[a]) == 1:
                    legacy.setdefault("id-openalex-" + a.lower(), set()).add(ident)


def resolve(papers, metadata):
    """Set parallel display names and stable profile IDs; return profile data.

    Repeated ORCID wins over differing OpenAlex IDs; contradictory ORCIDs
    never merge, and a conflicted OpenAlex ID cannot imply an ORCID.
    """
    show = canonical([p["a"] for p in papers])
    matched = [align(p["a"], metadata.get(p.pop("_author_source", p["k"]), {}).get("authorships") or [])
               for p in papers]
    claims = collect_claims(matched)
    profiles, legacy = collect_profiles(papers, matched, show, claims)
    profiles, legacy = retain_legacy_names(papers, profiles, legacy)
    retain_openalex_aliases(profiles, legacy, claims)
    return profiles, {k: sorted(v) for k, v in sorted(legacy.items()) if k not in profiles}
