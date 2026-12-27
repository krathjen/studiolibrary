"""Extract and check Studio Library messages with Python 3.8+, without Qt."""
import argparse
import ast
import collections
import json
from pathlib import Path
import re
import runpy
import sys
import xml.etree.ElementTree as ET


SRC = Path(__file__).resolve().parents[1] / "src"
LIB = SRC / "studiolibrary"
validation = runpy.run_path(str(LIB / "_messages.py"))
UI_CALLS = {
    "QAction", "QMenu", "QLabel", "QPushButton", "GroupBoxWidget",
    "addAction", "setTitle", "setText", "setToolTip", "setPlaceholderText",
    "setWindowTitle", "setStatusTip", "SliderAction", "SeparatorAction",
    "showToastMessage", "showErrorDialog", "showExceptionDialog",
}
# Designer placeholders are overwritten by the corresponding widget classes.
DESIGNER = {
    ("BaseLoadWidget.ui", "Form", "windowTitle"): "item.loadTitle",
    ("BaseLoadWidget.ui", "acceptButton", "text"): "common.apply",
    ("BaseSaveWidget.ui", "Form", "windowTitle"): "item.saveTitle",
    ("BaseSaveWidget.ui", "acceptButton", "text"): "common.save",
    ("PreviewWidget.ui", "acceptButton", "text"): "common.load",
    # Embedded frames have no window chrome.
    ("PreviewWidget.ui", "Frame", "windowTitle"): None,
    ("PlaceholderWidget.ui", "Frame", "windowTitle"): None,
}


def literal(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


class Inventory(ast.NodeVisitor):
    def __init__(self):
        self.entries = {}
        self.errors = []
        self.designer = set()

    def visit_FunctionDef(self, node):
        # Standalone widget demonstrations are not part of the shipped interface.
        if node.name not in ("showExample", "example"):
            self.generic_visit(node)

    def error(self, node, message):
        self.errors.append("{}:{} {}".format(self.path, node.lineno, message))

    def visit_Call(self, node):
        self.generic_visit(node)
        name = getattr(node.func, "attr", getattr(node.func, "id", None))
        if name in UI_CALLS:
            for arg in node.args:
                text = literal(arg)
                if text and any(c.isalpha() for c in text):
                    self.error(node, "Untranslated UI literal {!r}".format(text))
        if name not in ("tr", "trn", "addCommand", "menuAction", "setMenuTitle"):
            return
        if name == "menuAction" and not node.args:
            return  # QMenu.menuAction() retrieves an existing action.
        if (self.path.name == "menubarwidget.py" and name in ("tr", "menuAction")
                and node.args and literal(node.args[0]) is None):
            # LibraryMenu.addCommand is checked at its call sites.
            return
        plural = name == "trn"
        if len(node.args) < (4 if plural else 2):
            return self.error(node, "Missing message arguments")
        key = literal(node.args[0])
        if not key or not re.fullmatch(r"[a-z][a-zA-Z0-9]*(\.[a-z][a-zA-Z0-9]*)+", key):
            return self.error(node, "Expected a literal dotted message ID")
        if key.endswith((".one", ".other")):
            return self.error(node, "Reserved plural suffix")
        sources = [literal(a) for a in (node.args[2:4] if plural else node.args[1:2])]
        try:
            fields = validation["fields"](sources[0])
            if plural:
                validation["validate"](*sources)
            supplied = {kw.arg for kw in node.keywords}
            if plural:
                supplied.add("count")
            if supplied != {f[0] for f in fields}:
                self.error(node, "Incorrect arguments for " + key)
        except ValueError as error:
            return self.error(node, "{}: {}".format(key, error))
        entry = self.entries.setdefault(key, {"english": sources, "locations": []})
        if entry["english"] != sources:
            self.error(node, "Conflicting English defaults for " + key)
        entry["locations"].append("{}:{}".format(self.path, node.lineno))
        if node.lineno > 1:
            note = self.lines[node.lineno - 2].strip()
            if note.startswith("# Translators:"):
                entry["note"] = note.partition(":")[2].strip()

    def visit_Dict(self, node):
        self.generic_visit(node)
        for key, value in zip(node.keys, node.values):
            text = literal(value)
            if literal(key) in ("title", "error", "toolTip", "placeholder") and text:
                self.error(value, "Untranslated schema text {!r}".format(text))

    def scan(self):
        for package in ("studiolibrary", "studiolibrarymaya"):
            for path in sorted((SRC / package).rglob("*.py")):
                self.path = path.relative_to(SRC)
                text = path.read_text(encoding="utf-8-sig")
                self.lines = text.splitlines()
                self.visit(ast.parse(text, filename=str(path)))
        for path in sorted(SRC.rglob("*.ui")):
            for widget in ET.parse(path).iter("widget"):
                for prop in widget.findall("property"):
                    string = prop.find("string")
                    if string is None or not string.text or string.get("notr") == "true":
                        continue
                    location = (path.name, widget.get("name"), prop.get("name"))
                    self.designer.add(location)
                    key = DESIGNER.get(location)
                    if location not in DESIGNER or (key and key not in self.entries):
                        self.errors.append("Unbound Designer string " + str(location))
                    elif key:
                        self.entries[key]["locations"].append("/".join(location))
        for missing in DESIGNER.keys() - self.designer:
            self.errors.append("Stale Designer binding " + str(missing))
        return self

    def expected(self):
        for key, entry in self.entries.items():
            sources = entry["english"]
            # Simplified Chinese has a single plural category.
            yield key + (".other" if len(sources) == 2 else ""), sources[-1]

    def check(self, catalog):
        errors = list(self.errors)
        expected = dict(self.expected())
        for key, source in expected.items():
            if key not in catalog:
                errors.append("Missing: " + key)
                continue
            try:
                validation["validate"](source, catalog[key])
            except ValueError as error:
                errors.append("{}: {}".format(key, error))
        errors.extend("Obsolete: " + key for key in sorted(catalog.keys() - expected.keys()))
        return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("extract", "check", "coverage"))
    parser.add_argument("--catalog", type=Path, default=LIB / "locales" / "zh_CN.json")
    parser.add_argument("--previous", type=Path, help="Previous extracted inventory")
    parser.add_argument("--output", type=Path, help="Write extracted JSON to this file")
    args = parser.parse_args()
    inventory = Inventory().scan()
    errors = list(inventory.errors)
    if args.command == "extract":
        data = json.dumps(inventory.entries, ensure_ascii=False, sort_keys=True, indent=2)
        if args.output:
            args.output.write_text(data + "\n", encoding="utf-8")
        else:
            print(data)
    else:
        try:
            catalog = validation["readCatalog"](args.catalog)
        except (OSError, ValueError) as error:
            print(error, file=sys.stderr)
            return 1
        errors = inventory.check(catalog)
        if args.command == "coverage":
            groups = collections.defaultdict(list)
            for key, _ in inventory.expected():
                groups[key.split(".")[0]].append(key)
            for group, keys in sorted(groups.items()):
                print("{:<18} {}/{}".format(group, sum(k in catalog for k in keys), len(keys)))
        if args.previous:
            previous = validation["readCatalog"](args.previous)
            for key, entry in inventory.entries.items():
                if key in previous and previous[key]["english"] != entry["english"]:
                    errors.append("Review changed English: " + key)
        print("{} declarations, {} catalog entries, {} Designer properties".format(
            len(inventory.entries), len(catalog), len(inventory.designer)))
    for error in errors:
        print(error, file=sys.stderr)
    return int(bool(errors))


if __name__ == "__main__":
    sys.exit(main())
