"""Which events arm auto-merge, read from the workflow's own `if:` expressions."""

import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github/workflows/dependabot-auto-merge.yml"
README = ROOT / "README.md"

DEPENDABOT = "dependabot[bot]"
PATCH = "version-update:semver-patch"
MINOR = "version-update:semver-minor"
MAJOR = "version-update:semver-major"

# The subset of GitHub's expression syntax the workflow uses. Anything else
# raises, so an expression this cannot read fails the tests.
TOKEN = re.compile(r"\s+|(?P<str>'[^']*')|(?P<op>==|!=|&&|\|\||\(|\))|(?P<path>[A-Za-z_][\w.-]*)")
PYTHON_OPERATORS = {"&&": "and", "||": "or"}


def evaluate(expression, context):
    python, position = [], 0
    while position < len(expression):
        match = TOKEN.match(expression, position)
        if not match:
            raise ValueError(f"unsupported syntax: {expression[position:]!r}")
        position = match.end()
        if match["str"]:
            python.append(repr(match["str"][1:-1].lower()))  # GitHub ignores case
        elif match["op"]:
            python.append(PYTHON_OPERATORS.get(match["op"], match["op"]))
        elif match["path"]:
            value = context
            for key in match["path"].split("."):
                value = (value or {}).get(key)
            python.append(repr((value or "").lower()))
    return bool(eval(" ".join(python), {"__builtins__": {}}))


def workflow_job():
    jobs = yaml.safe_load(WORKFLOW.read_text())["jobs"]
    assert list(jobs) == ["auto-merge"]
    return jobs["auto-merge"]


def steps_using(job, text):
    return [s for s in job["steps"] if text in s.get("uses", "") + s.get("run", "")]


def arms(event, update_type, author=DEPENDABOT, review=None):
    context = {
        "github": {
            "event_name": event,
            # A review event runs as the reviewer, not as Dependabot.
            "actor": "a-reviewer" if event == "pull_request_review" else author,
            "event": {"pull_request": {"user": {"login": author}}, "review": {"state": review}},
        },
        "steps": {"metadata": {"outputs": {"update-type": update_type}}},
    }
    job = workflow_job()
    (merge,) = steps_using(job, "gh pr merge")
    return evaluate(job["if"], context) and evaluate(merge.get("if", "'x' == 'x'"), context)


@pytest.mark.parametrize("update_type", [PATCH, MINOR])
def test_patch_and_minor_arm_when_opened(update_type):
    assert arms("pull_request", update_type)


@pytest.mark.parametrize("update_type", [MAJOR, ""])
def test_major_or_unknown_waits_for_approval(update_type):
    assert not arms("pull_request", update_type)


@pytest.mark.parametrize("update_type", [PATCH, MINOR, MAJOR, ""])
def test_any_update_arms_on_approval(update_type):
    assert arms("pull_request_review", update_type, review="approved")


@pytest.mark.parametrize("review", ["commented", "changes_requested", "dismissed"])
@pytest.mark.parametrize("update_type", [PATCH, MAJOR])
def test_other_reviews_arm_nothing(review, update_type):
    assert not arms("pull_request_review", update_type, review=review)


@pytest.mark.parametrize(
    "event,review", [("pull_request", None), ("pull_request_review", "approved")]
)
def test_other_authors_are_never_armed(event, review):
    assert not arms(event, PATCH, author="octocat", review=review)


def test_unreadable_expression_fails():
    with pytest.raises(ValueError):
        evaluate("contains(github.event_name, 'pull')", {})


def test_actions_are_pinned_and_run_takes_values_through_env():
    for step in workflow_job()["steps"]:
        if "uses" in step:
            assert re.search(r"@[0-9a-f]{40}$", step["uses"]), step["uses"]
        assert "${{" not in step.get("run", ""), step["run"]


def test_the_wiring_the_conditions_depend_on():
    assert "workflow_call" in yaml.safe_load(WORKFLOW.read_text())[True]
    job = workflow_job()
    (metadata,) = steps_using(job, "dependabot/fetch-metadata@")
    assert metadata["id"] == "metadata"
    (merge,) = steps_using(job, "gh pr merge")
    assert merge["run"] == 'gh pr merge --auto --squash "$PR_URL"'
    assert merge["env"] == {
        "PR_URL": "${{ github.event.pull_request.html_url }}",
        "GH_TOKEN": "${{ secrets.GITHUB_TOKEN }}",
    }


def test_readme_caller_passes_both_events_and_the_token_permissions():
    (block,) = re.findall(r"```yaml\n(.*?)```", README.read_text(), re.S)
    caller = yaml.safe_load(block)
    triggers = caller[True]  # PyYAML reads the `on` key as a boolean
    assert "pull_request" in triggers
    assert triggers["pull_request_review"] == {"types": ["submitted"]}
    assert caller["permissions"] == workflow_job()["permissions"]
