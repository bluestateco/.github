"""The default issue forms parse and require the fields the team relies on."""

import subprocess
import sys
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


def invalid(form, tmp_path):
    """Why GitHub would reject this form; empty when it would not."""
    path = tmp_path / "form.yml"
    path.write_text(yaml.safe_dump(form))
    schema = subprocess.run(
        [sys.executable, "-m", "check_jsonschema", "--builtin-schema", "vendor.github-issue-forms", path],
        capture_output=True,
        text=True,
    )
    ids = [item["id"] for item in form["body"] if "id" in item]
    # The schema does not compare ids with each other.
    duplicates = sorted({i for i in ids if ids.count(i) > 1})
    reason = f"exit {schema.returncode}: {schema.stdout}{schema.stderr}" if schema.returncode else ""
    return reason + (f"duplicate ids: {duplicates}" if duplicates else "")


def load(name):
    return yaml.safe_load((FORMS / name).read_text())


def test_every_form_is_listed_here():
    assert sorted(p.name for p in FORMS.glob("*.y*ml")) == sorted(REQUIRED)


@pytest.mark.parametrize("name", REQUIRED)
def test_form_has_the_keys_github_needs_and_the_required_fields(name):
    form = load(name)
    assert form["name"] and form["description"]
    assert missing(form, REQUIRED[name]) == []


@pytest.mark.parametrize("name", REQUIRED)
def test_form_is_one_github_accepts(name, tmp_path):
    assert invalid(load(name), tmp_path) == ""


@pytest.mark.parametrize(
    "key, value, reason",
    [("type", "textfield", "textfield"), ("id", "two words", "two words"), ("id", "expected", "duplicate ids")],
)
def test_check_reports_a_form_github_would_reject(key, value, reason, tmp_path):
    form = load("bug.yml")
    form["body"][1][key] = value
    assert reason in invalid(form, tmp_path)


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


def test_check_reports_a_schema_tool_that_failed_without_output(tmp_path, monkeypatch):
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, 2, "", ""))
    assert invalid(load("bug.yml"), tmp_path) != ""
