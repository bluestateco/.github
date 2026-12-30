# bluestateco/.github

Org-level configuration. This repository is public: no client names, no secrets.

## Dependabot auto-merge

[`.github/workflows/dependabot-auto-merge.yml`](.github/workflows/dependabot-auto-merge.yml)
is the one auto-merge policy for the Gather repos.

| Dependabot pull request | Auto-merge is armed |
|---|---|
| Patch or minor | when it is opened or updated |
| Major, or update type unknown | on an approving review |
| Commented or "changes requested" review | never by that review |

Arming is not merging. The calling repo's branch protection decides the merge:
set required status checks, or an approval merges even when CI is red.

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
