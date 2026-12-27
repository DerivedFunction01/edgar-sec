"""Deck-spec form for pptx_stdlib: reserved comment fields, prose wrapping.
Reserved fields (_about, _description, _field_notes) annotate a spec and are stripped by normalize wherever they appear; the core never renders them.
Prose typing is (parent, field)-qualified in PROSE_FIELDS: a prose value over THRESHOLD characters is carried as wrapped lines that rejoin exactly; normalize restores the scalar.
"""

THRESHOLD = 100

RESERVED_FIELDS = ("_about", "_description", "_field_notes")
_RESERVED = frozenset(RESERVED_FIELDS)

# (parent, field) pairs whose scalar values are prose. The parent is
# the collection the field's mapping sits in: a slide's fields key on
# "slides", an exhibit's on "exhibit", an item's on its list's key.
PROSE_FIELDS = frozenset({
    ("deck", "title"),
    ("furniture", "title_kicker"),
    ("slides", "title"), ("slides", "kicker"), ("slides", "section"),
    ("slides", "subtitle"), ("slides", "support"),
    ("slides", "header2"), ("slides", "label"),
    ("slides", "pointers_text"), ("slides", "citation"),
    ("slides", "notes"),
    ("level_panel", "word"),
    ("exhibit", "caption"), ("exhibit", "header"),
    ("exhibit", "annotation"), ("exhibit", "bracket_label"),
    ("exhibit", "cap_note"), ("exhibit", "ref_header"),
    ("exhibit", "lhs"), ("exhibit", "lhs_name"),
    ("exhibit", "lines_label"),
    ("entries", "text"), ("entries", "ref_label"),
    ("items", "name"), ("items", "gloss"),
    ("labels", "text"),
    ("groups", "label"),
    ("nodes", "label"), ("nodes", "sub"),
    ("exit_node", "label"), ("exit_node", "sub"),
    ("cells", "title"), ("cells", "band"),
    ("parts", "label"), ("parts", "text"),
    ("markers", "label"), ("markers", "sub"),
    ("terms", "sym"), ("terms", "name"), ("terms", "note"),
    ("rungs", "label"), ("rungs", "text"),
    ("bands", "label"), ("bands", "text"),
    ("hero", "value"), ("hero", "label"),
    ("secondary", "value"), ("secondary", "label"),
})

# (parent, field) -> depth at which a cell string sits inside the
# field's list value: columns are flat label lists (1); rows nest row
# lists over cell strings (2), where a string list is the wrapped cell.
ITEM_PROSE = {("exhibit", "columns"): 1, ("exhibit", "rows"): 2}


def wrap_prose(s):
    """Wrap a prose string past THRESHOLD into line-strings.
    Each element is at most THRESHOLD characters, split at word boundaries with the separator kept at the end of the preceding element, so "".join(elements) == s exactly; a single word past THRESHOLD hard-splits. At or under THRESHOLD, s stays a string.
    """
    if len(s) <= THRESHOLD:
        return s
    parts = []
    rest = s
    while len(rest) > THRESHOLD:
        cut = rest.rfind(" ", 0, THRESHOLD)
        if cut < 1:
            parts.append(rest[:THRESHOLD])
            rest = rest[THRESHOLD:]
        else:
            parts.append(rest[:cut + 1])
            rest = rest[cut + 1:]
    parts.append(rest)
    return parts


def join_prose(value):
    """Inverse of wrap_prose for one value: join a wrapped list."""
    if isinstance(value, list):
        return "".join(value)
    return value


def normalize(node, context=""):
    """Return the spec with reserved fields stripped and prose joined.
    Reserved keys are removed from every mapping at every depth; a list of strings at a PROSE_FIELDS pair, or at an ITEM_PROSE cell depth, joins back to its scalar string. Everything else passes through unchanged.
    """
    if isinstance(node, dict):
        out = {}
        for key, value in node.items():
            if key in _RESERVED:
                continue
            out[key] = _normalize_field(context, key, value)
        return out
    if isinstance(node, list):
        return [normalize(item, context) for item in node]
    return node


def _normalize_field(context, key, value):
    pair = (context, key)
    if pair in PROSE_FIELDS and isinstance(value, list) \
            and all(isinstance(v, str) for v in value):
        return "".join(value)
    if pair in ITEM_PROSE and isinstance(value, list):
        return _normalize_items(value, ITEM_PROSE[pair])
    return normalize(value, key)


def _normalize_items(items, depth):
    out = []
    for item in items:
        if depth > 1 and isinstance(item, list):
            out.append(_normalize_items(item, depth - 1))
        elif depth == 1 and isinstance(item, list) \
                and all(isinstance(v, str) for v in item):
            out.append("".join(item))
        else:
            out.append(normalize(item, ""))
    return out


def wrap(node, context=""):
    """Return the spec in carried form: prose fields wrapped.
    The mirror of normalize: scalars at prose pairs pass through wrap_prose, cell strings at ITEM_PROSE depths likewise; reserved fields and all other values pass through unchanged.
    """
    if isinstance(node, dict):
        out = {}
        for key, value in node.items():
            if key in _RESERVED:
                out[key] = value
                continue
            out[key] = _wrap_field(context, key, value)
        return out
    if isinstance(node, list):
        return [wrap(item, context) for item in node]
    return node


def _wrap_field(context, key, value):
    pair = (context, key)
    if pair in PROSE_FIELDS and isinstance(value, str):
        return wrap_prose(value)
    if pair in ITEM_PROSE and isinstance(value, list):
        return _wrap_items(value, ITEM_PROSE[pair])
    return wrap(value, key)


def _wrap_items(items, depth):
    out = []
    for item in items:
        if depth > 1 and isinstance(item, list):
            out.append(_wrap_items(item, depth - 1))
        elif depth == 1 and isinstance(item, str):
            out.append(wrap_prose(item))
        else:
            out.append(wrap(item, ""))
    return out
