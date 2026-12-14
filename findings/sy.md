# SY: event selection and event context (lci main 6a2dd183 vs GitHub Actions)

lci builds: Windows `lci` abdb238b, WSL `~/.local/bin/lci` 6a2dd183 (same tree as main 6a2dd183). Source main 138b83f2:
the code of both findings below is unchanged there (`internal/planner/events.go:21`, `internal/runner/event.go:364` at 138b83f2).
Commands: `lci run --json --os-policy strict --no-cache --parallel 1` in a clone of the fixture branch, with the branch
unpushed (no `origin/fx/<name>`), as the harness does.

## 1. (low) Synthetic `create` payload of a push that creates a branch has `description: null`; GitHub gives the repository description

- OS: both (Windows and WSL).
- Minimal fixture: `sy-min-create`.
- GitHub run (create event of the new branch `fx/sy-min-create`): https://github.com/sankalphs/lci-difftest/actions/runs/49224090034
  (jobs https://github.com/sankalphs/lci-difftest/actions/runs/49224090034/job/151432215558 and
  https://github.com/sankalphs/lci-difftest/actions/runs/49224090034/job/151432215997). Also in `sy-ev1` (6 `create`
  workflows, run https://github.com/sankalphs/lci-difftest/actions/runs/49222830020).

```yaml
# .github/workflows/create.yml
on: create
jobs:
  show:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        run: |
          echo "DIFF::event=${{ github.event_name }}"
          echo "DIFF::description=${{ toJSON(github.event.description) }}"
          echo "DIFF::has_description=${{ github.event.description != null }}"
```

Reproduce: `git clone -b fx/sy-min-create https://github.com/sankalphs/lci-difftest && cd lci-difftest`,
`git branch --unset-upstream; git update-ref -d refs/remotes/origin/fx/sy-min-create` (a push that creates the branch),
then `lci run --json --os-policy strict --no-cache`. `lci run --json --no-cache --event create` gives the same
`description=null` (checked with a main 138b83f2 build on Windows).

- Expected (GitHub): `description="Differential test fixtures: lci vs GitHub Actions"` (the repository description),
  `has_description=true`. GitHub's create webhook payload has `description` = the repository's current description.
  The same holds for the create event of a tag push (`sy-tagc`, tag `fxtag-sy-c1`, run
  https://github.com/sankalphs/lci-difftest/actions/runs/49224434158; lci `--tag fxtag-sy-c1` runs the create
  workflows with `description: null`).
- Actual (lci): `description=null`, `has_description=false`. `event=create` matches, and so do `github.ref`,
  `ref_name`, `ref_type`, `event.ref` (short name), `event.ref_type`, `event.master_branch` and `event.pusher_type`.
- With `--hosted` lci already has the value and still writes null. In the clone above, with one more line
  `echo "DIFF::repo_description_set=${{ github.event.repository.description != null }}"` committed locally,
  `GITHUB_TOKEN=$(gh auth token) lci run --json --no-cache --parallel 1 --hosted --secret GITHUB_TOKEN --event create
  --workflow create.yml` (main 138b83f2 build, Windows) gives `repo_description_set=true` (the API repository object,
  ADR 0085/0104) but `description=null`.
- Likely cause: `internal/planner/events.go:21` (`EventPayload`) sets `"description": nil` and does not read
  `repository.description` of the payload repository object (`repo`, which is the API object with the hosted
  identity, `internal/runner/identity.go` `Identity.Repo`). Without an API read, lci cannot know the description;
  ADR 0133 says the synthetic payload holds "only the fields above" (it does not name `description`). GitHub gives
  `null` only for a repository without a description.
- Severity: low (a `create` workflow that reads `github.event.description`).
- Duplicate check: none on sankalphs/lci or Sathvikar01/lci (searched `create description`, `create payload`,
  `event.description`). Related: #48 and #186 (create runs and `--event create`, both closed).

## 2. (low) Push payload `head_commit` / `commits[]` `author.username` and `committer.username` are `""`; GitHub omits them (null) for an email with no GitHub account

- OS: both.
- Minimal fixture: `sy-min-username`.
- GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/49224098031 (jobs
  https://github.com/sankalphs/lci-difftest/actions/runs/49224098031/job/151432242554 and
  https://github.com/sankalphs/lci-difftest/actions/runs/49224098031/job/151432242066). Also every push job of `sy-ev1`
  (`toJSON(github.event.head_commit.author.username)`: GitHub `null`, lci `""`).

```yaml
# .github/workflows/user.yml
on: push
jobs:
  show:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        run: |
          echo "DIFF::author_username=${{ toJSON(github.event.head_commit.author.username) }}"
          echo "DIFF::committer_username=${{ toJSON(github.event.commits[0].committer.username) }}"
          echo "DIFF::username_is_null=${{ github.event.head_commit.author.username == null }}"
```

The commit has author and committer `difftest <difftest@example.invalid>` (no GitHub account).

Reproduce: `git clone -b fx/sy-min-username https://github.com/sankalphs/lci-difftest && cd lci-difftest`,
`lci run --json --os-policy strict --no-cache`.

- Expected (GitHub): `author_username=null`, `committer_username=null`, `username_is_null=true`. GitHub adds
  `username` only when the email belongs to a GitHub account (then it is that login).
- Actual (lci): `author_username=""`, `committer_username=""`, `username_is_null=false` (in GitHub expressions `'' == null`
  is false). `toJSON(github.event.head_commit)` and an action that tests `'username' in author` differ too.
- Likely cause: `internal/runner/event.go:364` (`headCommit`, `person`) always writes `"username": ""`. Leaving the key
  out (no account known) matches GitHub for every email without an account; an account email gives the login on GitHub,
  which lci cannot know without an API call.
- Severity: low.
- Duplicate check: none on sankalphs/lci or Sathvikar01/lci (searched `username`). Related: Sathvikar01/lci#20
  (head_commit had only `id`; its fix added the author/committer maps with `username: ""`). A note of an earlier round
  (TS, not filed) said "head_commit.author gets an empty username". Not a regression: 5b2d0a9 also writes
  `"username": ""` (`internal/runner/event.go:170` there). Not in an ADR.

## Fixtures

| fixture | windows | linux |
|---|---|---|
| sy-ev1 (`on:` string/list/null-map, 6 create forms, `[push, create]`, dispatch-only, delete-only, `.github/**` paths) | identity diffs only (ADR 0085) + create `description` null + empty `username`; `[push, create]` create run = ADR 0133 | same |
| sy-disp (push run; jobs gated on dispatch) | MATCH | MATCH |
| sy-disp--def / --given / --ctrue / --reqempty (dispatch inputs) | key order (#65), null key (#110) + identity | same |
| sy-disp--nocase / --badc / --wsval | null keys (#110); badc refused by both; wsval = #635 (fixed on main 138b83f2) | same |
| sy-disp--tagl / --taga (dispatch on a lightweight / annotated tag, `--tag`) | MATCH (only identity/key-order diffs) | same |
| sy-upd (fast-forward push of 2 commits that change only `.github/` files; 9 workflows) | MATCH (identity diffs only) | same |
| sy-onforms (20 odd `on:` forms + control) | MATCH (Windows legs are ubuntu-only: os-mismatch) | `push: ''`, `workflow_dispatch: ''` run (comment #159) |
| sy-min-create | create `description` null | same |
| sy-min-username | empty `username` | same |
| sy-tagc (tag push `fxtag-sy-c1`: `on: create`, create + branch-only push, create + `tags-ignore`, `tags: [fxtag-sy-*]`, `fxtag-sy-c*` vs `fxtag-sy-c**`) | create `description` null only | create `description` null only |

## Comment candidates

- **#159** (checked on main 6a2dd183): an empty-string event value is still accepted (also on a main 138b83f2 build,
  Windows). `on: {push: ''}` and `on: {push: , workflow_dispatch: ''}` run their jobs in lci (`DIFF::ran=push`, exit 0
  for those workflows); GitHub refuses both files ("This run likely failed because of a workflow file issue", runs
  https://github.com/sankalphs/lci-difftest/actions/runs/49224084828 and
  https://github.com/sankalphs/lci-difftest/actions/runs/49224090281, fixture `sy-onforms`, files
  `p-push-str-null.yml` and `q-wd-str.yml`). lci reads `''` as a null event value. The other non-mapping forms of #159
  and `on: ''`, `on: {}`, `on: []`, `[push, ~]`, `[[push]]`, `push: [branches]`, `[push, 1]`, `[push, nosuchevent]`,
  a duplicate `branches:` key, a duplicate `on`/`'on'` key and `true: push` are refused by both (11 files).
- **#65** (checked on main 6a2dd183): (also on a main 138b83f2 build) `inputs.*` of a **workflow_dispatch** run still lists the
  values sorted by input name; GitHub uses the declaration order. Workflow inputs declared `case, s, b, bq, n, nq, c, e, r`:
  `join(inputs.*, ',')` on GitHub `def,dflt,true,false,1.5,1.50,green,rdef`
  (https://github.com/sankalphs/lci-difftest/actions/runs/49223219800, fixture `sy-disp`, `gh workflow run d.yml
  --ref fx/sy-disp -f case=def`), lci (`lci run --json --no-cache --event workflow_dispatch --workflow d.yml --inputs
  '{"case":"def"}'`) `true,false,green,def,,1.5,1.50,rdef,dflt` (b, bq, c, case, e, n, nq, r, s). ADR 0117 gives
  declaration order for composite action `inputs.*` only. `toJSON(inputs)` / `toJSON(github.event.inputs)` key order
  differs in the same way.
- **#110** (checked on main 6a2dd183): (also on a main 138b83f2 build) a dispatch input with no value and no default is
  a key with value `null` in lci; GitHub leaves the key out of `inputs` and `github.event.inputs`. Fixture `sy-disp`
  (`d.yml`, inputs `case: {type: string}` and `e: {type: environment, required: false}`, both without a default).
  `gh workflow run d.yml --ref fx/sy-disp` with no fields (https://github.com/sankalphs/lci-difftest/actions/runs/49225190591):
  `toJSON(inputs)` on GitHub has neither `"case"` nor `"e"`; lci (`lci run --json --no-cache --event workflow_dispatch
  --workflow d.yml`) has `"case": null` and `"e": null`, in `toJSON(inputs)` and `toJSON(github.event.inputs)`.
  With `-f case=def` (https://github.com/sankalphs/lci-difftest/actions/runs/49223219800) GitHub has no `"e"`, lci
  `"e": null`, and `join(inputs.*, ',')` has one more (empty) item in lci. `inputs.e` and `github.event.inputs.e` are
  `null` on both. #110 fixed the value (`null`, not `""`), not the key presence.

## Notes

- #635 (closed after 6a2dd183): a whitespace-only dispatch value (`s: '   '`, `r: '  '`) is still a value on 6a2dd183
  (GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/49225191353: default `dflt`/`rdef`; lci `"   "`/`"  "`);
  a main 138b83f2 build gives the defaults, and keeps `' x '`. Fixed on main, no comment.
- A choice value not in the options (`c: blue`): GitHub HTTP 422 `Provided value 'blue' for input 'c' not in the list of
  allowed values`; lci exit 2 `usage.flag_value` `input c is choice: "blue" is not one of red, green, 1.50, true`. Match.
- Identity fields are design (ADR 0085, no `--hosted`): `github.actor` is empty in lci, so `github.event.pusher.name ==
  github.actor` is false on push (GitHub true) and true on create/dispatch (null == '' in lci; GitHub false);
  `sender` is absent (`sender.type` null; GitHub "User"); `repository.master_branch` is absent (GitHub "main").
- `on: [push, create]` (and `[create, push]`) on a new branch: GitHub starts two runs (push and create), lci one (push).
  ADR 0133 "Consequences" documents it.

- GitHub runs used: sy-ev1 push/create runs 49222829858-49222830974; sy-disp dispatch runs 49223219800 (def),
  49223219962 (given), 49223219818 (ctrue), 49223219837 (reqempty); tag dispatch 49223928127 (lightweight
  `fxtag-sy-t1`), 49223926041 (annotated `fxtag-sy-a1`); sy-upd runs 49223672415, 49223672502, 49223672546,
  49223672556; sy-onforms runs 49224083474-49224101725; sy-tagc runs 49224434158-49224435188.
- Helpers: `findings/sy_gen.py` (fixtures), `findings/sy_pub.py` (fast-forward publish), `findings/sy_tag.py`
  (dispatch on a tag), `findings/sy_tagpush.py` (tag push with `--parallel 1`). Cases: `sy_cases_disp.json`, `sy_cases_tag.json`.
- Left behind: branches `fx/sy-disp`, `fx/sy-ev1`, `fx/sy-min-create`, `fx/sy-min-username`, `fx/sy-onforms`,
  `fx/sy-upd` on sankalphs/lci-difftest (one small commit each; `fx/sy-upd` has 3). Tags `fxtag-sy-t1`, `fxtag-sy-a1`,
  `fxtag-sy-c1` are deleted (their runs stay queryable by SHA); `sy-tagc` was published only as tag `fxtag-sy-c1`: to
  rerun it, push a new `fxtag-sy-*` tag with `findings/sy_tagpush.py`. Local and WSL clones, `%TEMP%\\sy-scratch` (main
  138b83f2 builds), the one `--hosted` lci-slots entry and the `ufx-`/`umsg-` temp dirs are deleted. No secrets,
  variables or environments were created. Free commit memory stayed above 15 GB.

## Checked and matching

All on Windows and WSL; markers in `findings/sy_gen.py` (`CTX`, `DISP_X`).
- Selection: `on: push`, `on: [push, workflow_dispatch]`, `on: {push: , workflow_dispatch: }`, `on: [push, push]`,
  `push: {}`, `branches: 'fx/**'` and `paths: '**'` as scalars, `branches` + `tags` on a branch push; a
  dispatch-only and a delete-only workflow start nothing on a push (both); `on: create`, `on: [create]`,
  `create:` + a push filter that does not match, `create:` + `push.tags` (branch push), `create: {branches: [x]}`
  (GitHub accepts it and ignores the filter; lci too): all run as `create` on a new branch on both.
- Create context (branch and tag): `github.event_name`, `ref`, `ref_name`, `ref_type`, `event.ref` (short name),
  `event.ref_type`, `event.master_branch`, `event.pusher_type`, no `before`/`created`/`commits`/`head_commit`,
  `GITHUB_BASE_REF`/`GITHUB_HEAD_REF` set and empty, `workflow_ref`.
- Push context of a new branch (root commit) and of a fast-forward (2 commits): `before` (zeros / old tip), `created`,
  `deleted`, `forced`, `base_ref` null, `compare` (commit URL / `compare/<b12>...<a12>`), `commits` ids, messages
  (multi-line) and `distinct`, `head_commit` message/author name/committer name/url/tree_id, `sha == after`,
  `ref_protected` false (unprotected branches only), `GITHUB_REF_*`.
- Paths on a fast-forward whose commits change only `.github/notes.md` and `.github/ISSUE_TEMPLATE/x.md`:
  `.github/**`, `.github/*`, `.github/notes.md` run; `src/**`, `.github/workflows/**`, `paths-ignore: ['.github/**']`,
  `['**', '!.github/**']` do not run; a `create` workflow does not run for the update (both).
- Tag push filters: `tags: [fxtag-sy-*]`, `fxtag-sy-c*`, `fxtag-sy-c**`; branch-only `push` + `create` and
  `tags-ignore` + `create` run only `create` (both).
- Dispatch inputs (4 cases): string default, `''` given (default), `' x '` kept, boolean `'true'`/`'false'` given,
  quoted boolean default `'false'`, number default `1.50` (`"1.5"`), quoted `'1.50'`, given `1.50`, `01.5`, `-0`,
  choice option `'1.50'` and `'true'`, `inputs.c == true` false, `''` for a required input with a default (default),
  `inputs.b` boolean vs `github.event.inputs.b` string (`== true`, `== 'true'`, `!github.event.inputs.bq`),
  `inputs.n == 1.5`, environment input with no value (`null`).
- Dispatch on a lightweight and an annotated tag (`gh workflow run --ref <tag>` vs `lci run --tag <tag> --event
  workflow_dispatch`): `ref`, `ref_name`, `ref_type` tag, `sha`, `event.ref`, inputs.

## Ruled out

- `pusher`, `sender`, `github.actor`, `triggering_actor`, `repository.master_branch`: identity design (ADR 0085).
- `on: [push, create]` runs once in lci: ADR 0133.
- Key order of `toJSON(...)` objects: ADR 0117 / #65 (comment above for `inputs.*`).
- `branches` + `branches-ignore` in one `push` (GitHub refuses the file): not rerun, covered by earlier rounds (ZL/XM,
  refused by both). Tag `base_ref` at a branch head: #271 (closed), not rerun.
- Not tested: `ref_protected: true` (needs a ruleset on the shared repo), `delete` (runs on the default branch only),
  pusher/author emails (private; only "is set" printed).
