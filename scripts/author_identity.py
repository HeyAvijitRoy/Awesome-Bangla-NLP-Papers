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
    m = re.fullmatch(r"(?:https?://orcid\.org/)?([0-9]{4}-[0-9]{4}-[0-9]{4}-[0-9]{3}[0-9X])", value.strip().upper(), re.I)
    if not m:
        return None
    ident = m.group(1)
    total = 0
    for digit in ident.replace("-", "")[:-1]:
        total = (total + int(digit)) * 2
    check = (12 - total % 11) % 11
    return ident if ident[-1] == ("X" if check == 10 else str(check)) else None


def openalex_id(value):
    if not isinstance(value, str):
        return None
    m = re.fullmatch(r"(?:https?://openalex\.org/)?(A[1-9][0-9]*)", value.strip(), re.I)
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


def match_key(name):
    # Do not strip Indic vowel signs or merge distinct non-Latin names.
    if any(c.isalpha() and "LATIN" not in unicodedata.name(c, "") for c in name):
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


def resolve(papers, metadata):
    """Set parallel display names and stable profile IDs; return profile data.

    Repeated ORCID wins over differing OpenAlex IDs; contradictory ORCIDs
    never merge, and a conflicted OpenAlex ID cannot imply an ORCID.
    """
    show = canonical([p["a"] for p in papers])
    matched = [align(p["a"], metadata.get(p.pop("_author_source", p["k"]), {}).get("authorships") or [])
               for p in papers]
    claims = defaultdict(set)
    for rows in matched:
        for r in rows:
            a = openalex_id(r.get("id"))
            if a:
                claims[a].update(orcid_claims(r))
    profiles, forms, legacy = {}, defaultdict(Counter), defaultdict(set)
    for p, rows in zip(papers, matched):
        ids, names = [], []
        for n, r in zip(p["a"], rows):
            o, a = explicit_orcid(r), openalex_id(r.get("id"))
            conflict = len(orcid_claims(r)) > 1 or bool(a and len(claims[a]) > 1)
            if not o and a and len(claims[a]) == 1:
                o = next(iter(claims[a]))
            if o:
                ident = "id-orcid-" + o.lower()
            elif a:
                ident = "id-openalex-" + a.lower()
            else:
                # Keep legacy normalization for Latin aliases, but preserve
                # non-Latin distinctions and reserve identifier namespaces.
                k = match_key(n) if any(c.isalpha() and "LATIN" not in unicodedata.name(c, "") for c in n) else match_key(show[n])
                ident = "id-name-" + sha256(k.encode()).hexdigest()[:24]
            profile = profiles.setdefault(ident, {"orcid": o, "openalex": [], "conflict": False, "name": ""})
            if a and a not in profile["openalex"]:
                profile["openalex"].append(a)
            profile["conflict"] |= conflict
            forms[ident][tidy(n) if o or a else show[n] if n.isascii() else tidy(n)] += 1
            for old in (slug(n), slug(show[n])):
                legacy[old].add(ident)
            if ident not in ids:
                ids.append(ident)
                names.append(n)
        p["ai"], p["a"] = ids, names
    for ident, profile in profiles.items():
        profile["name"] = min(forms[ident], key=lambda n: (-forms[ident][n], n.casefold(), n))
        profile["openalex"].sort()
    # Keep existing name-based URLs where they are unambiguous. If an
    # identified homonym appears, the old URL instead becomes a choice page.
    rename = {}
    for i, profile in profiles.items():
        old = slug(profile["name"])
        if i.startswith("id-name-") and not old.startswith("id-") and legacy[old] == {i}:
            rename[i] = old
    profiles = {rename.get(i, i): profile for i, profile in profiles.items()}
    legacy = {old: {rename.get(i, i) for i in ids} for old, ids in legacy.items()}
    for p in papers:
        p["ai"] = [rename.get(i, i) for i in p["ai"]]
        p["a"] = [profiles[i]["name"] for i in p["ai"]]
    # Old name URLs remain valid as explicit choice pages. OpenAlex-only
    # URLs can also survive a later unambiguous ORCID assignment.
    for ident, profile in profiles.items():
        if profile["orcid"]:
            for a in profile["openalex"]:
                if len(claims[a]) == 1:
                    legacy.setdefault("id-openalex-" + a.lower(), set()).add(ident)
    return profiles, {k: sorted(v) for k, v in sorted(legacy.items()) if k not in profiles}
