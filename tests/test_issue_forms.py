"""The default issue forms parse and require the fields the team relies on."""

from pathlib import Path

import pytest
import yaml

FORMS = Path(__file__).resolve().parents[1] / ".github/ISSUE_TEMPLATE"

REQUIRED = {
    "feature.yml": ["Done when", "Out of scope", "Owner", "Client impact"],
    "bug.yml": ["What happened", "Expected", "Where (repo, client)", "Evidence link"],
}


def missing(form, fields):
    """The fields this form does not ask for as required."""
    required = {
        item["attributes"].get("label")
        for item in form["body"]
        if item.get("validations", {}).get("required") is True
    }
    return [field for field in fields if field not in required]


def load(name):
    return yaml.safe_load((FORMS / name).read_text())


def test_every_form_is_listed_here():
    assert sorted(p.name for p in FORMS.glob("*.y*ml")) == sorted(REQUIRED)


@pytest.mark.parametrize("name", REQUIRED)
def test_form_has_the_keys_github_needs_and_the_required_fields(name):
    form = load(name)
    assert form["name"] and form["description"]
    assert missing(form, REQUIRED[name]) == []


@pytest.mark.parametrize(
    "name, field", [(name, field) for name, fields in REQUIRED.items() for field in fields]
)
@pytest.mark.parametrize("break_it", ["drop", "optional"])
def test_check_reports_a_form_that_lost_a_field(name, field, break_it):
    form = load(name)
    [item] = [i for i in form["body"] if i["attributes"].get("label") == field]
    if break_it == "drop":
        form["body"].remove(item)
    else:
        item["validations"]["required"] = False
    assert missing(form, REQUIRED[name]) == [field]
