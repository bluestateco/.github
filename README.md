# bluestateco/.github

Org-level configuration. This repository is public: no client names, no secrets.

## Default community files

GitHub shows these in any `bluestateco` repository that has none of its own:

| File | Replaced when a repository has |
|---|---|
| [Issue forms](.github/ISSUE_TEMPLATE) | its own templates or `config.yml` in `.github/ISSUE_TEMPLATE` |
| [`SECURITY.md`](SECURITY.md) | its own `SECURITY.md` |

[`CODEOWNERS`](.github/CODEOWNERS) covers this repository only.

## Dependabot auto-merge

[`.github/workflows/dependabot-auto-merge.yml`](.github/workflows/dependabot-auto-merge.yml)
is the one auto-merge policy for the Gather repos.

| Dependabot pull request | Auto-merge is armed |
|---|---|
| Patch or minor | when it is opened or updated |
| Major, or no readable update type | on an approving review |
| Commented or "changes requested" review | never by that review |

Arming is not merging. The calling repo's branch protection decides the merge,
so it must require:

- an approving review: the workflow arms on anyone's approval, and only branch
  protection checks that the reviewer has write access;
- status checks: without them an approval merges even when CI is red.

A grouped pull request reports its highest readable update type.

The merge is made with `GITHUB_TOKEN`, so it starts no `push` workflows
(deploys and image builds included).

### Call it

`.github/workflows/dependabot-auto-merge.yml` in the calling repo, with
`<sha>` set to a commit on this repo's `main`:

```yaml
name: Dependabot auto-merge

on:
  pull_request:
  pull_request_review:
    types: [submitted]

permissions:
  contents: write
  pull-requests: write

jobs:
  auto-merge:
    uses: bluestateco/.github/.github/workflows/dependabot-auto-merge.yml@<sha>
```

The calling repo also needs "Allow auto-merge" and squash merging turned on.

### Test

```bash
pip install -r tests/requirements.txt && pytest tests
```
