"""Catalog validation shared by the runtime and the standalone checker."""
import io
import json
import re
import string

try:
    string_types = (basestring,)
except NameError:
    string_types = (str,)


def _unique(pairs):
    messages = {}
    for key, value in pairs:
        if key in messages:
            raise ValueError("Duplicate message ID: %s" % key)
        messages[key] = value
    return messages


def readCatalog(path):
    with io.open(path, encoding="utf-8-sig") as stream:
        messages = json.load(stream, object_pairs_hook=_unique)
    if not isinstance(messages, dict):
        raise ValueError("Expected a JSON object")
    return messages


def fields(template):
    """Allow only simple named fields and static format specifications."""
    if not isinstance(template, string_types) or not template.strip():
        raise ValueError("Expected non-empty text")
    result = []
    for _, name, spec, conversion in string.Formatter().parse(template):
        if name is None:
            continue
        if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*\Z", name):
            raise ValueError("Expected a named field: %s" % name)
        if "{" in spec or "}" in spec or conversion not in (None, "s", "r"):
            raise ValueError("Unsupported format field: %s" % name)
        result.append((name, spec, conversion or ""))
    return sorted(result)


def validate(source, target):
    if fields(source) != fields(target):
        raise ValueError("Translation changes the format fields")
