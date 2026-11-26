"""Masters: the field schema, the export check, and the build prompt.

A master is one Webflow site per layout shape, code-exported into
``masters/<shape>/`` (brief-automated-previews.md, Part 0). Every element
that differs per business carries a custom attribute naming its field:

    data-field="headline"           text, filled from copy.json
    data-field-href="phone_href"    a link's href
    data-field-list="services"      a wrapper; its first child is the item
                                    template, cloned once per item
    data-field-image="hero"         an image slot, filled from stock photos
    data-field-optional="hours"     removed entirely when that field is empty

This module is the one statement of that contract: ``check`` holds an export
to it, ``build_prompt`` asks Claude (with Webflow's connector) to build a site
that meets it, and fill.py will fill against it. Pure — reads files, writes
nothing.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

SCHEMA_VERSION = 1


@dataclass(frozen=True)
class Field:
    kind: str                      # text | href | list
    required: bool
    what: str                      # for the prompt and the report
    sample: object                 # sample content shown in the master
    items: tuple = ()              # list fields: the per-item field names
    optional_wrapper: bool = False  # should sit inside data-field-optional


# Sample content is a fictional business, so the master looks finished while
# you design it and nothing real is ever baked into the export.
FIELDS: dict[str, Field] = {
    "business_name": Field("text", True, "The business's name (header and footer)",
                           "Hartfield Physiotherapy"),
    "headline": Field("text", True, "The hero headline (the H1)",
                      "Hands-on physiotherapy in the heart of Hartfield"),
    "subheadline": Field("text", True, "One or two sentences under the headline",
                         "Treatment for back and neck pain, sports injuries and recovery "
                         "after surgery, with appointments this week."),
    "cta_label": Field("text", True, "The call-to-action button's label",
                       "Book an appointment"),
    "phone": Field("text", True, "The phone number as shown", "01462 000000"),
    "phone_href": Field("href", True, "The phone link (tel:…) on buttons and the number",
                        "tel:01462000000"),
    "rating_line": Field("text", True, "Google rating line", "Rated 4.9 from 74 Google reviews",
                         optional_wrapper=True),
    "services": Field("list", True, "Services / treatments, one card each",
                      [{"title": "Back and neck pain",
                        "body": "Assessment and hands-on treatment to get you moving."},
                       {"title": "Sports injuries",
                        "body": "Rehabilitation plans that get you back to training."},
                       {"title": "Post-operative rehab",
                        "body": "Structured recovery after joint and spinal surgery."}],
                      items=("title", "body")),
    "about": Field("list", True, "About paragraphs, one element each",
                   [{"text": "A small, independent clinic on the high street, treating "
                             "patients of every age and activity level."},
                    {"text": "Appointments are unhurried, and every plan is explained "
                             "before it starts."}],
                   items=("text",)),
    "review_quotes": Field("list", True, "Real review quotes, one element each",
                           [{"text": "Sorted my back out in three sessions. Lovely team."},
                            {"text": "Knowledgeable, kind and always on time."}],
                           items=("text",), optional_wrapper=True),
    "hours": Field("list", True, "Opening hours, one row per day",
                   [{"day": "Monday", "time": "8:30am – 6:00pm"},
                    {"day": "Tuesday", "time": "8:30am – 6:00pm"},
                    {"day": "Saturday", "time": "9:00am – 12:00pm"}],
                   items=("day", "time"), optional_wrapper=True),
    "address": Field("text", True, "The postal address", "12 High Street, Hartfield SG5 1AA"),
    "maps_href": Field("href", True, "The 'View on Google Maps' link",
                       "https://maps.google.com/"),
    "footer_line": Field("text", True, "A one-line footer note",
                         "Independent physiotherapy in Hartfield."),
    "named_contact": Field("text", False, "A named person, when the record has one",
                           "Clinic manager: Sam Hartley", optional_wrapper=True),
    "area_served": Field("text", False, "Area covered (trades)", "Covering Hartfield and "
                         "surrounding villages", optional_wrapper=True),
}

IMAGE_SLOTS = {"hero": True, "about": False}   # slot -> required

# What each shape calls its sections and its button, and how it should feel.
# The section order and fields are the same for every shape.
SHAPE_LABELS = {
    "clinic": {"services": "Treatments", "about": "About the practice",
               "reviews": "Patient reviews", "hours": "Opening hours and location",
               "fonts": ("Source Serif 4", "Inter")},
    "professional": {"services": "Services", "about": "About the firm",
                     "reviews": "Client reviews", "hours": "Office hours and location",
                     "fonts": ("Lora", "Inter")},
    "trades": {"services": "Services", "about": "About us", "reviews": "Reviews",
               "hours": "Opening hours", "fonts": ("Archivo", "Inter")},
    "generic": {"services": "What we do", "about": "About", "reviews": "Reviews",
                "hours": "Opening hours and location", "fonts": ("Inter", "Inter")},
}

# Exported Collection Lists carry these classes; a master must have none.
_CMS_CLASSES = {"w-dyn-list", "w-dyn-items", "w-dyn-item", "w-dyn-empty", "w-dyn-bind-empty"}
_ATTRS = ("data-field", "data-field-href", "data-field-list", "data-field-image",
          "data-field-optional")


# -- check -----------------------------------------------------------------------

@dataclass
class Report:
    folder: Path
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    found: dict[str, int] = field(default_factory=dict)   # field -> elements
    accent_vars: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def _css_files(folder: Path) -> list[Path]:
    return sorted(p for p in folder.rglob("*.css") if p.is_file())


def accent_variables(folder: Path) -> tuple[list[str], list[str]]:
    """CSS custom properties that look like the accent and accent-text
    variables, by name. Webflow may prefix variable names with their
    collection, so this matches on the ending rather than the whole name."""
    accent, on_accent = set(), set()
    for css in _css_files(folder):
        text = css.read_text(encoding="utf-8", errors="replace")
        for name in re.findall(r"(--[A-Za-z0-9_-]+)\s*:", text):
            low = name.lower()
            if re.search(r"accent[-_]+text$", low):
                on_accent.add(name)
            elif re.search(r"(^|[-_])accent$", low):
                accent.add(name)
    return sorted(accent), sorted(on_accent)


def check(folder: Path) -> Report:
    """Hold a master export to the schema. Errors stop fill.py working;
    warnings are things that will look wrong rather than break."""
    from bs4 import BeautifulSoup

    folder = Path(folder)
    report = Report(folder=folder)
    index = folder / "index.html"
    if not index.is_file():
        report.errors.append(f"No index.html in {folder} — unzip the Webflow export here.")
        return report
    soup = BeautifulSoup(index.read_text(encoding="utf-8", errors="replace"), "html.parser")

    for el in (e for e in soup.find_all(class_=True) if set(e.get("class")) & _CMS_CLASSES):
        report.errors.append("A CMS Collection List was exported ("
                             f"<{el.name} class=\"{' '.join(el.get('class', []))}\">) — "
                             "masters must be built from static elements only.")
        break

    known = set(FIELDS)
    list_wrappers = soup.find_all(attrs={"data-field-list": True})
    inside_lists = set()
    for wrapper in list_wrappers:
        name = wrapper["data-field-list"]
        spec = FIELDS.get(name)
        report.found[name] = report.found.get(name, 0) + 1
        if spec is None or spec.kind != "list":
            report.errors.append(f"data-field-list=\"{name}\" is not a list field "
                                 f"(lists: {', '.join(k for k, f in FIELDS.items() if f.kind == 'list')}).")
            continue
        children = wrapper.find_all(recursive=False)
        if not children:
            report.errors.append(f"List \"{name}\" has no item inside it to use as the template.")
            continue
        template = children[0]
        inner = {el["data-field"] for el in template.find_all(attrs={"data-field": True})}
        if template.has_attr("data-field"):
            inner.add(template["data-field"])
        for missing in [i for i in spec.items if i not in inner]:
            report.errors.append(f"List \"{name}\": its first item has no "
                                 f"data-field=\"{missing}\".")
        for extra in sorted(inner - set(spec.items)):
            report.warnings.append(f"List \"{name}\": data-field=\"{extra}\" inside an item "
                                   f"isn't one of its fields ({', '.join(spec.items)}).")
        for el in wrapper.find_all(attrs={"data-field": True}):
            inside_lists.add(id(el))

    for el in soup.find_all(attrs={"data-field": True}):
        if id(el) in inside_lists:
            continue
        name = el["data-field"]
        if name not in known:
            report.errors.append(f"Unknown field data-field=\"{name}\".")
            continue
        if FIELDS[name].kind != "text":
            report.errors.append(f"\"{name}\" is a {FIELDS[name].kind} field — use "
                                 f"data-field-{'href' if FIELDS[name].kind == 'href' else 'list'}.")
            continue
        report.found[name] = report.found.get(name, 0) + 1
        if el.find(True) is not None:
            report.warnings.append(f"data-field=\"{name}\" is on a <{el.name}> that contains "
                                   "other elements; filling it replaces them. Put the "
                                   "attribute on the innermost text element.")

    for el in soup.find_all(attrs={"data-field-href": True}):
        name = el["data-field-href"]
        if FIELDS.get(name) is None or FIELDS[name].kind != "href":
            report.errors.append(f"data-field-href=\"{name}\" is not a link field.")
            continue
        if el.name != "a":
            report.errors.append(f"data-field-href=\"{name}\" is on a <{el.name}>, not a link.")
            continue
        report.found[name] = report.found.get(name, 0) + 1

    for name, spec in FIELDS.items():
        if spec.required and not report.found.get(name):
            report.errors.append(f"Missing required field \"{name}\" — {spec.what}.")

    optional = {el["data-field-optional"] for el in soup.find_all(attrs={"data-field-optional": True})}
    for name in sorted(optional - known):
        report.errors.append(f"data-field-optional=\"{name}\" names no field.")
    for name, spec in FIELDS.items():
        if spec.optional_wrapper and report.found.get(name) and name not in optional:
            report.warnings.append(f"\"{name}\" isn't inside a data-field-optional=\"{name}\" "
                                   "wrapper, so a business without it will show an empty "
                                   "section.")

    slots = [el["data-field-image"] for el in soup.find_all(attrs={"data-field-image": True})]
    for slot in slots:
        if slot not in IMAGE_SLOTS:
            report.warnings.append(f"Image slot \"{slot}\" isn't a known slot "
                                   f"({', '.join(IMAGE_SLOTS)}).")
    for slot, required in IMAGE_SLOTS.items():
        if required and slot not in slots:
            report.errors.append(f"Missing required image slot data-field-image=\"{slot}\".")
        report.found[f"image:{slot}"] = slots.count(slot)

    accent, on_accent = accent_variables(folder)
    report.accent_vars = accent + on_accent
    if not accent:
        report.errors.append("No colour variable named 'accent' in the exported CSS. Create a "
                             "Webflow colour variable called accent and use it for buttons "
                             "and links. (If you did, Webflow's export format may differ from "
                             "what this expects — flag it.)")
    if not on_accent:
        report.warnings.append("No 'accent-text' colour variable found; button text colour "
                               "won't follow the accent.")
    return report


def format_report(report: Report) -> str:
    lines = [f"Master: {report.folder}", ""]
    width = max(len(n) for n in list(FIELDS) + [f"image:{s}" for s in IMAGE_SLOTS])
    for name, spec in FIELDS.items():
        n = report.found.get(name, 0)
        mark = "ok " if n else ("-- " if not spec.required else "MISSING")
        lines.append(f"  {mark:<7} {name:<{width}}  {n or ''}")
    for slot in IMAGE_SLOTS:
        n = report.found.get(f"image:{slot}", 0)
        lines.append(f"  {'ok ' if n else ('MISSING' if IMAGE_SLOTS[slot] else '-- '):<7} "
                     f"{'image:' + slot:<{width}}  {n or ''}")
    if report.accent_vars:
        lines.append(f"\n  colour variables: {', '.join(report.accent_vars)}")
    if report.errors:
        lines += ["", "Errors (fill.py can't use this master until these are fixed):"]
        lines += [f"  - {e}" for e in report.errors]
    if report.warnings:
        lines += ["", "Warnings:"] + [f"  - {w}" for w in report.warnings]
    lines += ["", "PASS — ready for fill.py." if report.ok else "FAIL"]
    return "\n".join(lines)


# -- the build prompt ----------------------------------------------------------------

def build_prompt(shape: str, *, site_name: Optional[str] = None) -> str:
    """Instructions for Claude, with Webflow's connector, to build this
    shape's master in an empty Webflow site — structure, styles, variables
    and every data-field attribute."""
    from .mockup import PLANS, text_on

    if shape not in SHAPE_LABELS:
        raise ValueError(f"unknown shape {shape!r}; one of {', '.join(SHAPE_LABELS)}")
    plan, labels = PLANS[shape], SHAPE_LABELS[shape]
    accent = plan["palette"]
    heading_font, body_font = labels["fonts"]
    f = FIELDS

    def sample(name: str) -> str:
        return str(f[name].sample)

    def items(name: str) -> str:
        return "; ".join(" / ".join(str(v) for v in item.values()) for item in f[name].sample)

    site = f"the Webflow site \"{site_name}\"" if site_name else "my empty Webflow site"
    fonts = (f"\"{heading_font}\" for headings and \"{body_font}\" for everything else"
             if heading_font != body_font else f"\"{body_font}\" throughout")
    return f"""Using the Webflow connector, build a one-page master template in {site}, \
for {shape} businesses. A script will later export this site's code and fill it per \
business, so the structure rules below matter more than the sample content. Work \
section by section, and tell me when each is done.

HARD RULES
- Static elements only. Do NOT create any CMS Collections or Collection Lists.
- One page (the Home page). No blog, no extra pages, no forms.
- No Interactions or animations.
- Create two colour variables, named exactly "accent" ({accent}) and "accent-text" \
({text_on(accent)}). Every button background and every link colour uses "accent"; \
text on a button uses "accent-text". No other place hard-codes those colours.
- Give elements custom attributes exactly as listed below (use the attribute tool; \
the names are case-sensitive). Put a text attribute on the innermost text element \
itself, never on a wrapper that contains other elements.
- Give classes plain, descriptive names (hero, hero-heading, service-card…).

DESIGN
- {plan["style"]}
- Fonts: {fonts}. Body text 18px, line height 1.6; H1 about 52px on desktop and 34px \
on phones; H2 about 34px; H3 about 22px.
- Colours besides the accent: text #1d2127, muted text #5d6673, page #ffffff, soft \
section background #f4f6f8, borders #e3e7ec.
- Content max width 1120px, centred; section padding 96px top and bottom on desktop, \
56px on phones. Generous whitespace; one accent colour used sparingly.
- Buttons: 14px 24px padding, 8px radius, weight 600.
- Mobile-first: check every section at the tablet and both phone breakpoints, and \
stack columns on phones.
- Image areas: use a plain light-grey placeholder image block with a sensible aspect \
ratio — real photos are added per business.

SECTIONS (top to bottom) — attributes in [square brackets]
1. Header, sticky, white with a bottom border:
   - Business name, text "{sample('business_name')}" [data-field=business_name]
   - On the right: a text link "{sample('phone')}" to "{sample('phone_href')}", with \
both [data-field=phone] and [data-field-href=phone_href] on the link itself
   - A Button "{sample('cta_label')}" linking to "{sample('phone_href')}", with both \
[data-field=cta_label] and [data-field-href=phone_href] on the button itself
2. Hero, two columns (text left, image right; stacked on phones):
   - H1 "{sample('headline')}" [data-field=headline]
   - Paragraph "{sample('subheadline')}" [data-field=subheadline]
   - The same Button as the header's: [data-field=cta_label] and \
[data-field-href=phone_href] on the button itself
   - A small line "{sample('rating_line')}" [data-field=rating_line], inside its own \
div [data-field-optional=rating_line]
   - Image [data-field-image=hero], landscape 4:3
3. "{labels['services']}" section (soft background):
   - H2 "{labels['services']}" (static text, no attribute)
   - A grid wrapper [data-field-list=services], 3 columns desktop, 1 on phones, \
holding three cards. Each card: H3 [data-field=title] and paragraph [data-field=body]. \
Sample cards: {items('services')}
4. "{labels['about']}" section, two columns (image left, text right):
   - H2 "{labels['about']}" (static)
   - A wrapper div [data-field-list=about] holding two paragraphs, each \
[data-field=text]. Sample: {items('about')}
   - A small line "{sample('named_contact')}" [data-field=named_contact] inside its own \
div [data-field-optional=named_contact]
   - Image [data-field-image=about], portrait 4:5
5. "{labels['reviews']}" section — the whole section is \
[data-field-optional=review_quotes]:
   - H2 "{labels['reviews']}" (static)
   - A grid wrapper [data-field-list=review_quotes] holding two quote cards. Each card: \
the quote paragraph [data-field=text], and below it a static small line "Google review". \
Sample quotes: {items('review_quotes')}
6. "{labels['hours']}" section, two columns:
   - Left, a div [data-field-optional=hours] containing H3 "Opening hours" (static) and \
a wrapper [data-field-list=hours] of rows; each row has two text elements side by side, \
day [data-field=day] and time [data-field=time]. Sample rows: {items('hours')}
   - Right: H3 "Find us" (static); address "{sample('address')}" [data-field=address]; \
a link "View on Google Maps" [data-field-href=maps_href], href "{sample('maps_href')}"; \
a line "{sample('area_served')}" [data-field=area_served] inside a div \
[data-field-optional=area_served]
7. Contact strip with an "accent" background and "accent-text" text (the one place \
the colours invert): a short static heading "Get in touch", the phone text link again \
([data-field=phone] and [data-field-href=phone_href] on the link) in "accent-text", and \
the Button again with an "accent-text" background and "accent" text.
8. Footer: business name [data-field=business_name], "{sample('footer_line')}" \
[data-field=footer_line], address [data-field=address].

WHEN YOU'VE FINISHED
- List every element you gave a data-field, data-field-href, data-field-list, \
data-field-image or data-field-optional attribute, as a table (section, element, \
attribute, value), so I can check none is missing.
- Confirm there are no CMS Collections in the site and that "accent" and \
"accent-text" exist as colour variables and are used by the buttons and links.
"""
