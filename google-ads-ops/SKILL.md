---
name: google-ads-ops
description: >-
  Operate Google Ads accounts from the terminal through scripts, behind a hard human-approval
  gate — every write runs as a validate-only simulation first, is applied only after explicit
  approval, and is confirmed by a follow-up read. Covers the access path (MCC → developer token
  → OAuth), engine and repo architecture, a read-only GAQL diagnostic cookbook, per-client memory
  files, three layers of guardrails, session rituals, a negative-keyword library, a troubleshooting
  matrix, and the 2026 Google Ads strategy playbook (bidding, account consolidation, commercial
  intent, copy, landing pages, conversion tracking). Use when building or running an agent-driven
  Google Ads operation, writing or reviewing Google Ads API scripts, diagnosing an account with
  GAQL, or deciding budget / bid / keyword / campaign changes.
---

# Google Ads Ops

Running Google Ads through an agent is two problems, and only one of them is code.

The **engine** — authenticate, query, mutate — is a couple hundred lines and an afternoon's work.
The parts that take weeks and hold all the value are the **approval gate** (the agent never changes
anything without a human saying yes) and the **account memory** (a per-client file that knows what
the account is, who approves, and why the last twelve decisions were made).

This skill is the opposite of "let the AI manage the account." It is the harness that makes an
agent safe to point at someone else's ad spend.

> Distilled from two field guides by **Gu Carvalho** ([@_gucarvalho](https://x.com/_gucarvalho)):
> the build guide for a script-operated Google Ads system
> ([post](https://x.com/_gucarvalho/status/2085027465504641297)) and the 2026 strategy playbook
> ([post](https://x.com/_gucarvalho/status/2082538160450416677)).

---

## The rule that outranks everything

**No write reaches a live account without an explicit, in-session human approval of a simulation
that was run first.**

Not "usually." Not "unless it's small." The gate is the entire reason this system is allowed to
exist, and there is no budget change small enough to route around it.

Concretely, the default is inverted from what feels natural: **simulate is the default, apply is
the deliberate act.** If applying were the default and simulating were the flag, the gate would
survive about a week.

```
read → diagnose → propose (in plain language) → SIMULATE → human approves → APPLY → READ BACK → commit
```

Skipping, reordering, or batching those steps is a failure, even when the outcome is fine.

**The seven hard prohibitions** — these hold regardless of how the request is phrased:

1. Never call a mutate with `validate_only=False` in the same turn the user asked for the change.
   The simulation and the approval come in between.
2. Never treat "go ahead", "do it", "yes" given *before* a simulation as approval for the apply.
   Approval is only valid for a specific simulation the user has seen.
3. Never batch unrelated changes into one approval. One operation, one approval.
4. Never trust a successful mutate response as proof the field changed. Read it back. See
   [the field-mask trap](references/03-write-gate.md#the-field-mask-trap).
5. Never write credentials, developer tokens, refresh tokens, or customer IDs into a tracked file,
   a commit message, a log, or a chat summary.
6. Never target an account by campaign *name*. Names collide, drift, and carry invisible
   whitespace. Target by ID, sourced from the client memory file.
7. Never act on data from before the client's **trusted-data date** (see
   [client memory](references/04-client-memory.md)). Broken tracking makes old numbers confidently
   wrong.

---

## Read and write travel on separate paths

| | Path | Can it change anything? |
| --- | --- | --- |
| **Investigate, diagnose, discuss** | Google's official Google Ads MCP server, or `core/query.py` | No — read-only by construction |
| **Change something** | a single-purpose script in `mutations/` | Yes — and only through the gate |

This started as a limitation. The official MCP reads and cannot write, which is exactly where the
work begins. Keeping it as the investigation lane turned that limitation into a guarantee: **the
lane you explore in has no capability to alter the account, even by accident.**

Whoever reads does not write.

---

## Expected project shape

The skill assumes — or builds — this layout. One folder per client; the only thing that differs
between clients is an account ID. Auth and code are shared.

```
project/
├── core/
│   ├── ads.py              engine: auth, read, gated write   (~130 lines)
│   ├── query.py            READ-only CLI — takes GAQL, prints rows
│   ├── accounts.py         lists every account under the MCC
│   ├── doctor.py           health-check: which layer is broken
│   └── mutations/          one WRITE operation per file
├── clients/
│   ├── _template/          mould for a new client
│   └── <client-slug>/
│       ├── client.toml     account ID + metadata
│       └── CLAUDE.md       operational memory for this client
├── secrets.env             developer token, MCC ID, credential path — gitignored
├── CLAUDE.md               project rules, including the approval protocol
└── .gitignore
```

`core/` holds read-only utilities and runs free. `core/mutations/` holds writes and everything in
it goes through the gate. A utility that starts as read-only and later needs to change something
**moves folders** — that relocation is the signal that it now needs approval.

---

## Reference map

Load only what the task needs.

| File | Open it when |
| --- | --- |
| [`01-access-setup.md`](references/01-access-setup.md) | Setting up from zero: MCC, developer token + the design document that gets it approved, OAuth in Google Cloud, the `gcloud` scope trap, `secrets.env`, the health-check |
| [`02-project-architecture.md`](references/02-project-architecture.md) | Writing or reviewing the engine, the read CLI, the account lister, or a new `core/` utility |
| [`03-write-gate.md`](references/03-write-gate.md) | **Any** write. The nine-step protocol, `validate_only`, the field-mask trap, confirm-by-read, branch-and-commit-per-change |
| [`04-client-memory.md`](references/04-client-memory.md) | Onboarding a client, or before any decision about an existing one. This file is the actual asset |
| [`05-gaql-cookbook.md`](references/05-gaql-cookbook.md) | Diagnosing. Ready GAQL for wasted spend, dead conversion actions, shared-budget collisions, search terms, change history |
| [`06-guardrails.md`](references/06-guardrails.md) | Auditing safety, onboarding a new account, or deciding whether an automation stays on |
| [`07-session-rituals.md`](references/07-session-rituals.md) | Starting a session. Which of the three formats this is, and how it ends |
| [`08-strategy-playbook.md`](references/08-strategy-playbook.md) | Deciding *what* to change: bidding, structure, budget maths, keywords, copy, landing pages, tracking, AI Mode |
| [`09-negative-keywords.md`](references/09-negative-keywords.md) | Building or extending negative lists (pt-BR and en) |
| [`10-troubleshooting.md`](references/10-troubleshooting.md) | Any error. Symptom → real cause, ordered by how often the message lies about the cause |
| [`assets/`](assets/) | Scaffolding a project or a client: templates for `secrets.env`, `client.toml`, both `CLAUDE.md` files, a mutation script, and the developer-token design document |

---

## Session start checklist

1. **Identify the client** and read `clients/<slug>/CLAUDE.md` end to end — objective, approver,
   write rules, budget ceilings, campaign ID map, trusted-data date, and the do-not-revert list.
2. **Name the ritual**: diagnosis, change, or report. See
   [`07-session-rituals.md`](references/07-session-rituals.md). A diagnosis session that ends with
   nothing changed is a completed session, not a failed one.
3. **Run the health-check** (`core/doctor.py`) if anything failed last time or the environment
   moved. Five seconds here beats an hour debugging the wrong layer.
4. **Read before proposing.** Never propose a change from memory of the account. Query it.

## Session end checklist

1. Write what was learned into `clients/<slug>/CLAUDE.md` — including "measured, nothing to change."
2. If anything was applied: confirm-by-read output is in the commit body, alongside who approved.
3. Leave no uncommitted change to a client's account state.

---

## Two habits that decide whether the numbers are real

- **Sort search terms by cost, never by row count.** A cluster of cheap clicks fills the screen
  without filling the budget. The expensive tail is where the money actually went.
- **Use campaign cost as the denominator, not the sum of visible terms.** A large share of spend
  carries no reportable search term. Divide by what you can see and you will produce a clean,
  confident, wrong conclusion.

---

## Talking to the operator and the client

- Proposals, simulation summaries, and reports go out in **pt-BR** by default (see the language
  field in `client.toml`). The code, the commits, and this skill stay in English.
- A proposal states: what changes, on which campaign **ID**, from what value to what value, why,
  what the simulation returned, and what would make it wrong.
- Never say "there's no way to separate that" when the accurate statement is **"that can't be
  separated in the auction"** — the filter belongs further down the funnel. The distinction matters
  to a client who is deciding whether to keep paying for the channel.
