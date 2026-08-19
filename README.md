# skills

Personal collection of [Claude Code Agent Skills](https://docs.claude.com/en/docs/claude-code/skills).

Each skill is a folder containing a `SKILL.md` (the entry point, loaded by name) plus optional
`references/` and `assets/` folders that the agent reads on demand — progressive disclosure, so the
entry point stays cheap and the depth is there when the task needs it.

## Skills

| Skill | What it does |
| --- | --- |
| [`google-ads-ops`](google-ads-ops/) | Operate Google Ads accounts from the terminal through scripts, behind a hard human-approval gate — simulate, approve, apply, confirm by read, commit. Includes the API access path (MCC → developer token → OAuth), a read-only GAQL diagnostic cookbook, per-client memory files, three layers of guardrails, and the 2026 strategy playbook. |

## Installing a skill

Skills are discovered from `~/.claude/skills/<name>/SKILL.md` (personal) or
`<project>/.claude/skills/<name>/SKILL.md` (project-scoped). Copy or symlink the folder:

```powershell
# Windows — personal scope
Copy-Item -Recurse .\google-ads-ops "$env:USERPROFILE\.claude\skills\google-ads-ops"
```

```bash
# macOS / Linux — personal scope, symlinked so the repo stays the source of truth
ln -s "$PWD/google-ads-ops" ~/.claude/skills/google-ads-ops
```

Then invoke it with `/google-ads-ops`, or just describe the task and let the agent route to it.

## Conventions used here

- **`SKILL.md` frontmatter** carries `name` and `description`. The description is the routing
  text — it states both *what the skill does* and *when to use it*, because that is all the agent
  sees before deciding to load it.
- **`references/`** holds the long-form material, numbered in the order you would actually need it.
  `SKILL.md` links to each file with a one-line summary of when to open it.
- **`assets/`** holds copy-paste templates and scaffolds — files meant to be written into a target
  project, not read as instructions.
- **No secrets, ever.** See [`.gitignore`](.gitignore); credential material stays on the operator's
  machine and outside version control.
