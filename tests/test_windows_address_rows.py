"""Windows UIA names both address bars and ordinary form controls as fields."""

import pytest

from freefall.brain import done_proof
from freefall.brain.table_proof import Ran
from freefall.elements import parse_table

BACK = "go back to the previous page"
OPEN = "open the latest release of the project"
SEARCH = "search Google for blue flowers"
BAR = dict(role="field", title="Address and search bar", value="example.org/start")


def rows(*fields):
    items = [dict(el, n=i, x=10, y=i * 45, w=400, h=25) for i, el in enumerate(fields, 1)]
    table = parse_table(dict(table="t", frame_seq=1, frame=[1280, 800], elements=items))
    return list(table.elements.values())


@pytest.mark.parametrize(
    "field",
    [
        dict(role="field", title="Email address", value="name@example.invalid"),
        dict(role="combobox", title="Delivery address", value="Sample Street"),
        dict(role="field", title="Address line 2", value="Apt 5"),
        dict(role="field", title="Smart search filters", value="red"),
    ],
)
def test_form_values_do_not_stand_in_for_a_browser_address(field):
    form = rows(field)
    moved = Ran(1, "press", True, False, keys=("alt", "left"))
    assert done_proof.written_done_check(BACK, [moved], form, form) is None
    assert done_proof.address_unchanged(OPEN, form, form) is None
    assert done_proof.off_results_page(SEARCH, form) is None


def test_editing_the_email_field_after_opening_a_page_does_not_call_for_return():
    task = "open example.org and fill in my email address"
    form = dict(role="field", title="Email address")
    typed = Ran(2, "el_type", True, False, element=form, text="name@example.invalid")
    assert done_proof.address_not_submitted(task, [typed]) is None
    address = Ran(1, "el_type", True, False, element=dict(BAR, id="urlbar-input", title="网址"), text="example.org")
    assert done_proof.address_not_submitted(task, [address])


def test_the_wrong_page_hint_uses_the_address_bar_even_when_a_form_comes_first():
    form = dict(role="field", title="Email address", value="name@example.invalid")
    why = done_proof.off_results_page(SEARCH, rows(form, BAR))
    assert BAR["value"] in why
    assert form["value"] not in why


@pytest.mark.parametrize(
    "bar",
    [BAR, dict(BAR, role="combobox", title="Search or enter address"), dict(BAR, title="网址", id="urlbar-input")],
)
def test_editing_a_form_does_not_prove_that_the_browser_navigated(bar):
    before = rows(bar, dict(role="field", title="Email address", value="first@example.invalid"))
    after = rows(bar, dict(role="field", title="Email address", value="next@example.invalid"))
    assert done_proof.same_page(BACK, after, before)
    assert done_proof.address_unchanged(OPEN, after, before)
    assert bar["value"] in done_proof.off_results_page(SEARCH, after)


def test_the_real_bar_can_still_change_page_with_an_unchanged_form():
    form = dict(role="field", title="Delivery address", value="Sample Street")
    before = rows(form, BAR)
    after = rows(form, dict(BAR, value="www.google.com/search?q=blue+flowers"))
    assert done_proof.off_results_page(SEARCH, after) is None
    assert done_proof.same_page(BACK, after, before) is None
    assert done_proof.address_unchanged(OPEN, after, before) is None
