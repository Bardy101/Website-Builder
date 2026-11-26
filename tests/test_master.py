"""Masters: the export check and the build prompt hold one contract.

The reference master in tests/fixtures/master/clinic is built exactly as the
prompt asks; each test breaks one thing about a copy of it and checks the
report names it.
"""

import contextlib
import io
import re
import shutil
import tempfile
import unittest
from pathlib import Path

from pipeline import master

REFERENCE = Path(__file__).resolve().parent / "fixtures" / "master" / "clinic"


class MasterCopy:
    """A throwaway copy of the reference master to break."""

    def __init__(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "clinic"
        shutil.copytree(REFERENCE, self.path)

    def edit(self, old, new, file="index.html", count=1):
        target = self.path / file
        text = target.read_text(encoding="utf-8")
        assert old in text, old
        target.write_text(text.replace(old, new, count), encoding="utf-8")
        return self

    def check(self):
        return master.check(self.path)


class TestReferencePasses(unittest.TestCase):
    def test_reference_master_is_complete(self):
        report = master.check(REFERENCE)
        self.assertEqual(report.errors, [])
        self.assertEqual(report.warnings, [])
        for name, spec in master.FIELDS.items():
            self.assertTrue(report.found.get(name), name)
        self.assertEqual(report.accent_vars, ["--accent", "--accent-text"])


class TestCheckFindsProblems(unittest.TestCase):
    def setUp(self):
        self.copy = MasterCopy()

    def tearDown(self):
        self.copy.tmp.cleanup()

    def errors(self):
        return " | ".join(self.copy.check().errors)

    def test_missing_required_field_is_named(self):
        self.copy.edit('data-field="headline"', 'data-x="headline"')
        self.assertIn('Missing required field "headline"', self.errors())

    def test_exported_collection_list_fails(self):
        self.copy.edit('class="cards"', 'class="cards w-dyn-list"')
        self.assertIn("CMS Collection List", self.errors())

    def test_list_template_missing_an_item_field(self):
        self.copy.edit('<p data-field="body">', '<p>')
        self.assertIn('List "services": its first item has no data-field="body"', self.errors())

    def test_empty_list_wrapper(self):
        text = (self.copy.path / "index.html").read_text(encoding="utf-8")
        start = text.index('data-field-list="hours">') + len('data-field-list="hours">')
        end = text.index("</div></div></div>", start)
        (self.copy.path / "index.html").write_text(text[:start] + text[end:], encoding="utf-8")
        self.assertIn('List "hours" has no item', self.errors())

    def test_unknown_field(self):
        self.copy.edit('data-field="footer_line"', 'data-field="footer"')
        errors = self.errors()
        self.assertIn('Unknown field data-field="footer"', errors)
        self.assertIn('Missing required field "footer_line"', errors)

    def test_link_field_on_a_non_link(self):
        self.copy.edit('<a href="https://maps.google.com/" data-field-href="maps_href">',
                       '<a href="https://maps.google.com/"><span data-field-href="maps_href">')
        self.assertIn('data-field-href="maps_href" is on a <span>', self.errors())

    def test_text_field_on_a_wrapper_warns(self):
        self.copy.edit('<div class="brand" data-field="business_name">Hartfield Physiotherapy',
                       '<div class="brand" data-field="business_name"><span>Hartfield</span>')
        warnings = " | ".join(self.copy.check().warnings)
        self.assertIn('data-field="business_name" is on a <div> that contains', warnings)

    def test_optional_section_without_its_wrapper_warns(self):
        self.copy.edit('data-field-optional="review_quotes"', '')
        warnings = " | ".join(self.copy.check().warnings)
        self.assertIn('"review_quotes" isn\'t inside a data-field-optional', warnings)

    def test_missing_hero_image(self):
        self.copy.edit('data-field-image="hero"', '')
        self.assertIn('data-field-image="hero"', self.errors())

    def test_missing_accent_variable(self):
        css = "css/clinic-master.webflow.css"
        self.copy.edit("--accent:", "--brand:", file=css).edit("var(--accent)", "var(--brand)",
                                                               file=css, count=-1)
        self.assertIn("No colour variable named 'accent'", self.errors())

    def test_prefixed_variable_names_are_found(self):
        css = "css/clinic-master.webflow.css"
        self.copy.edit("--accent:", "--_colours---accent:", file=css)
        self.copy.edit("--accent-text:", "--_colours---accent-text:", file=css)
        report = self.copy.check()
        self.assertEqual(report.errors, [])
        self.assertIn("--_colours---accent", report.accent_vars)

    def test_no_export_at_all(self):
        report = master.check(Path(self.copy.tmp.name) / "nothing-here")
        self.assertIn("No index.html", report.errors[0])


class TestPrompt(unittest.TestCase):
    def test_every_field_is_asked_for_with_the_right_attribute(self):
        for shape in master.SHAPE_LABELS:
            prompt = master.build_prompt(shape)
            for name, spec in master.FIELDS.items():
                attr = {"text": "data-field", "href": "data-field-href",
                        "list": "data-field-list"}[spec.kind]
                self.assertRegex(prompt, rf"\[{attr}={re.escape(name)}\]", (shape, name))
                for item in spec.items:
                    self.assertIn(f"[data-field={item}]", prompt)
                if spec.optional_wrapper:
                    self.assertIn(f"[data-field-optional={name}]", prompt)
            for slot in master.IMAGE_SLOTS:
                self.assertIn(f"[data-field-image={slot}]", prompt)

    def test_rules_and_colours(self):
        from pipeline.mockup import PLANS

        prompt = master.build_prompt("clinic", site_name="Clinic master")
        self.assertIn('"Clinic master"', prompt)
        self.assertIn("Do NOT create any CMS Collections", prompt)
        self.assertIn(f'"accent" ({PLANS["clinic"]["palette"]})', prompt)
        self.assertIn('"accent-text"', prompt)
        self.assertIn("Treatments", prompt)
        self.assertIn("Practical and direct", master.build_prompt("trades"))

    def test_shapes_use_their_own_labels(self):
        self.assertIn('"Client reviews"', master.build_prompt("professional"))
        self.assertIn('"Patient reviews"', master.build_prompt("clinic"))

    def test_unknown_shape(self):
        with self.assertRaises(ValueError):
            master.build_prompt("bakery")


class TestCommandLines(unittest.TestCase):
    def run_cli(self, module, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = module.main(list(argv))
        return code, out.getvalue()

    def test_check_master_exit_codes(self):
        import check_master

        code, out = self.run_cli(check_master, str(REFERENCE))
        self.assertEqual(code, 0)
        self.assertIn("PASS", out)
        copy = MasterCopy()
        try:
            copy.edit('data-field="phone"', 'data-x="phone"', count=-1)
            code, out = self.run_cli(check_master, str(copy.path))
            self.assertEqual(code, 1)
            self.assertIn('Missing required field "phone"', out)
        finally:
            copy.tmp.cleanup()

    def test_master_prompt_writes_a_file(self):
        import master_prompt

        with tempfile.TemporaryDirectory() as tmp:
            out_file = Path(tmp) / "prompts" / "clinic.txt"
            code, out = self.run_cli(master_prompt, "clinic", "--out", str(out_file))
            self.assertEqual(code, 0)
            self.assertEqual(out_file.read_text(encoding="utf-8"),
                             master.build_prompt("clinic"))


if __name__ == "__main__":
    unittest.main()
