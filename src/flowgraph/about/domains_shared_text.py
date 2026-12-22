"""The listing of fgraph about --domains with no term, as text and as JSON: pure (S-0398).

One block a shape, up to FIRST of them, the most domains first; the rest are one line with their
count. A shape lists its first CLASSES classes and counts the rest.
"""

import json
from collections.abc import Sequence

from flowgraph.about.domains_shared import Shared
from flowgraph.about.domains_tex_text import FIRST

CLASSES = 5


def _class_text(shape: Shared, number: int) -> str:
    """A class of the shape: its name, its domain and its file, the terms it is a type of."""
    each = shape.classes[number]
    where = each.path if each.domain == each.path else f"{each.domain}  {each.path}"
    terms = shape.terms[number]
    return f"    {each.name}  {where}" + (f"  type of {', '.join(terms)}" if terms else "") + "\n"


def _shape_text(shape: Shared) -> str:
    """The shape once, with the count of its domains, then its classes and the count of the rest."""
    folded = len(shape.classes) - CLASSES
    return (
        f"  {', '.join(shape.fields)}  ({shape.domains} domains)\n"
        + "".join(_class_text(shape, number) for number in range(min(len(shape.classes), CLASSES)))
        + (f"    {folded} more classes\n" if folded > 0 else "")
    )


def shared_text(shapes: Sequence[Shared], regions: Sequence[str]) -> str:
    """`shapes under different names (N)` and a block of each of the first ten, the rest counted;
    one line when no two domains hold a shape under different names."""
    if not shapes:
        where = ", ".join(f"{each}/" for each in regions)
        return f"no two domains of {where} hold a shape under different names\n"
    folded = len(shapes) - FIRST
    return (
        f"shapes under different names ({len(shapes)})\n"
        + "".join(_shape_text(each) for each in shapes[:FIRST])
        + (f"  {folded} more shapes\n" if folded > 0 else "")
    )


def shared_json(shapes: Sequence[Shared]) -> str:
    """The same listing as a JSON document: the first ten shapes and the count of the rest."""
    document = {
        "kind": "shapes",
        "count": len(shapes),
        "folded": max(len(shapes) - FIRST, 0),
        "shapes": [
            {
                "fields": list(each.fields),
                "domains": each.domains,
                "classes": [
                    {"name": one.name, "domain": one.domain, "path": one.path, "terms": list(terms)}
                    for one, terms in zip(each.classes[:CLASSES], each.terms, strict=False)
                ],
                "classes_folded": max(len(each.classes) - CLASSES, 0),
            }
            for each in shapes[:FIRST]
        ],
    }
    return json.dumps(document, indent=2, sort_keys=True) + "\n"
