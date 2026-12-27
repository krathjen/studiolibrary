"""No Qt or Maya dependencies. Run from the repository root."""
import ast
from pathlib import Path
import runpy
import tempfile
import unittest


tool = runpy.run_path(str(Path(__file__).resolve().parents[1] / "tools" / "i18n.py"))
Inventory = tool["Inventory"]
validation = tool["validation"]


class TestCatalog(unittest.TestCase):
    def test_catalog(self):
        catalog = validation["readCatalog"](tool["LIB"] / "locales" / "zh_CN.json")
        self.assertEqual(Inventory().scan().check(catalog), [])

    def test_invalid_catalog(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.json"
            for data in ('{"a": "1", "a": "2"}', "[]", "{"):
                path.write_text(data, encoding="utf-8")
                with self.assertRaises(ValueError):
                    validation["readCatalog"](path)

    def test_formats(self):
        for broken in ("{n:02d}", "{n.x}", "{n[1]}", "{n:{w}}", "{n!r}", "{}", "", [], None):
            with self.assertRaises(ValueError):
                validation["validate"]("{n}", broken)
        validation["validate"]("{x} {n:.3f}", "{n:.3f} {x}")

    def test_audit(self):
        for source in ('tr("a.b", "One"); tr("a.b", "Two")',
                       'menu.addAction("Missing")', 'tr(variable, "Dynamic")',
                       'tr("a.b", "{name}")', 'tr("a.b.one", "Reserved")'):
            inventory = Inventory()
            inventory.path = Path("example.py")
            inventory.lines = source.splitlines()
            inventory.visit(ast.parse(source))
            self.assertTrue(inventory.errors, source)
