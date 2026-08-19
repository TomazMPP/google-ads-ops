# Templates

Files meant to be **copied into a target project**, not read as instructions. The reasoning behind
each lives in the numbered reference it links back to.

| Template | Copy to | Reference |
| --- | --- | --- |
| [`secrets.env.template`](secrets.env.template) | `secrets.env` (project root, gitignored) | [`01`](../references/01-access-setup.md#step-36--secretsenv-and-what-is-deliberately-not-in-it) |
| [`gitignore.template`](gitignore.template) | `.gitignore` (project root) | [`01`](../references/01-access-setup.md) |
| [`project-CLAUDE.md.template`](project-CLAUDE.md.template) | `CLAUDE.md` (project root) | [`02`](../references/02-project-architecture.md#project-claudemd) |
| [`client.toml.template`](client.toml.template) | `clients/<slug>/client.toml` | [`04`](../references/04-client-memory.md#clienttoml--short-and-only-facts) |
| [`client-CLAUDE.md.template`](client-CLAUDE.md.template) | `clients/<slug>/CLAUDE.md` | [`04`](../references/04-client-memory.md#claudemd--the-memory) |
| [`mutation-script.template.py`](mutation-script.template.py) | `core/mutations/<operation>.py` | [`03`](../references/03-write-gate.md) |
| [`design-document-template.md`](design-document-template.md) | Submitted with the developer-token upgrade request | [`01`](../references/01-access-setup.md#getting-to-standard) |

## Order to use them

1. `gitignore.template` → **first**, before any credential touches the folder.
2. `secrets.env.template` → fill after [step 3](../references/01-access-setup.md#step-3--oauth-and-the-one-command-that-destroys-everything).
3. `project-CLAUDE.md.template` → fill the pinned Python path and the `gcloud` command immediately;
   the rest is already correct.
4. `design-document-template.md` → submit early. Approval takes days to weeks, and you can build
   the whole system while you wait.
5. `client.toml.template` + `client-CLAUDE.md.template` → once per client, into `clients/_template/`
   first so a new client is a copy rather than a rewrite.
6. `mutation-script.template.py` → once, then every write script is a copy of the previous one.

## The one thing to verify before the first commit

```bash
git check-ignore -v secrets.env      # must print a matching .gitignore rule
```

If it prints nothing, stop and fix `.gitignore` before continuing. A developer token and a refresh
token in git history grant full write access to every account under the MCC, and rewriting history
after a push is not a fix.
