# 06 — Guardrails, in three layers

The gate in the code is only a third of the protection. The other two thirds are **platform
configuration** and **human rules**, and neither can be substituted by better code.

A useful way to see the split: layer 1 stops the agent from doing the wrong thing, layer 2 stops
**Google** from doing the wrong thing, and layer 3 stops **you** from doing the wrong thing. All
three fail differently, so all three are needed.

---

## Layer 1 — In the code

| Guardrail | Why |
| --- | --- |
| **Simulating is the default; applying is a deliberate act** | The only guardrail here that does not depend on human discipline, and therefore the most important one. Everything else in this document is a reminder; this one is a mechanism. |
| **One operation per script** | Small blast radius. When a simulation shows something strange, the universe of possible causes fits in fifty lines. |
| **Confirm by read after applying** | The API's success response does **not** guarantee the field changed. See [the field-mask trap](03-write-gate.md#the-field-mask-trap). |
| **One commit per change** | Without it you cannot answer "why did this campaign's bid strategy change on the 9th?" three weeks later — and you will be asked. |
| **Secrets outside the repository** | The developer token and the refresh token grant **full write access to every account under the MCC**. That is a password, and it gets handled as one. |

---

## Layer 2 — On the platform

**Half of your guardrails are not in your code — they are in the account's configuration.** Some
you can switch off by script. One exists only in the interface.

### Auto-apply recommendations — off, and never re-enabled

**This is the one that exists only in the UI.** There is no API surface for the auto-apply toggle,
so it becomes a **mandatory manual check on every account that enters the operation**, and a line
in the client memory file recording that it was checked and when.

Left on, it will:

- **remove negative keywords you added deliberately** — because from Google's side, a negative that
  suppresses volume looks like a mistake;
- push the bidding strategy toward whatever signal the system measures;
- widen match types and add keywords that never passed any of your rules.

Google optimises Google's metric. You optimise the client's business. Those are not the same thing,
and where they diverge is exactly where auto-apply operates.

> Onboarding step, non-negotiable: open the account UI → Recommendations → auto-apply → confirm
> **everything is off**, screenshot it, and record the date in `clients/<slug>/CLAUDE.md`.

### Ad and keyword expansion automations — off by decision, not by default

These *are* reachable by script, and the pattern is:

- **New campaigns are created opted out** of automatic text/asset generation, in the create script.
- **Existing campaigns** get a dedicated mutation (`core/mutations/asset_automation.py`) to opt out
  after the fact.

Left on, they generate traffic and creative that **passed through none of your rules** — a headline
you did not write, sent to a query you never approved.

> **Verify the field names against your installed API version before writing this script.** The
> surface for automated assets, final-URL expansion and AI-driven match expansion has changed names
> more than once. The concepts to look for on the campaign resource are the asset-automation
> settings (opting out of automatically created text assets) and final-URL / search-term expansion
> opt-outs. Do not guess a field name to make a script compile — grep the installed library.

### Written daily budget ceilings

Per campaign, **inside the client memory file**, alongside the target CPA where one exists. The
agent knows the numbers and does not exceed them. A change that would exceed the ceiling is not an
approval request — it is a separate conversation about whether the ceiling moves.

### The trusted-data date

If tracking was ever broken there is a date from which the data is sound. **Write it in bold in the
client file.** Nothing before it steers a bid or a budget.

Without it the agent will justify today's bid with data from three years ago, and it will do so
with enormous confidence.

### Read and write on separate paths

The official Google Ads MCP for investigating and discussing state; scripts for writing. The
limitation that forced this whole system into existence became the guarantee that **the lane you
explore in has no capacity to change anything, even by accident**.

Whoever reads does not write.

---

## Layer 3 — In the human

These are the ones no code can enforce, and they are where the expensive mistakes live.

### A named person approves

Not "the client." The **name**, written in the file. If the named approver is unavailable, the
change waits. Approval by someone else is a change to the client file first, then a change to the
account.

### Do not cut a keyword based on the intent you infer from its text

When the conversion is a WhatsApp tap or a form submit, the platform rewards **whoever clicks, not
whoever buys**. Conversion counts do not rank quality.

Cut only with a **confirmed closing rate from whoever handles the leads.** "This term looks
low-intent to me" is a hypothesis, and it goes to the field source of truth in the client file
before it goes into a negative list.

### Ask about the ticket before optimising for cost per lead

Profile, product, value. Without it you will pause the campaign that brings the cheap lead that
closes and keep the one that brings the expensive lead that evaporates — and the dashboard will
show you doing a great job the entire time.

This is also the whole argument for LTV over CAC in
[`08-strategy-playbook.md`](08-strategy-playbook.md#1--strategic-mindset): the correct CPL is
derived from what a client is worth, and nobody in the ads account knows that number.

### A confirmed bad lead profile is not automatically a keyword lever

If the term that separates good from bad **does not exist in the search**, the filter belongs in
the funnel, not in the auction. No amount of negative keywords separates two buyers who type the
same thing.

The accurate sentence to the client is **"isso não se separa no leilão"** — this cannot be
separated at the auction — and never "there's no way to separate that." The first is a true
statement about where the filter goes. The second sounds like the channel is broken, and it is what
gets the budget cancelled.

### Do not revert a correction that is already recorded

Keep the **do-not-revert list** in the client file: decisions that look wrong and are not, each
with its reason. Without it, you — or the agent — will "fix" the same thing every three weeks, and
each fix will look perfectly reasonable in isolation.

### A winnable auction before volume

A conquesting campaign on a competitor's brand term **starts at Quality Score 1 by the system's own
design** — your landing page is not about their brand, so relevance is structurally low. A new
account does not open there.

This is auction design, not an execution error, and saying so plainly saves a month of trying to
optimise something that cannot be optimised.

---

## New-account onboarding checklist

Run this before the first read that leads to a recommendation.

- [ ] Account is linked **through the MCC**, not by individual invitation.
- [ ] `core/doctor.py` passes against this customer ID.
- [ ] **Auto-apply recommendations: confirmed off in the UI.** Date recorded in the client file.
- [ ] Auto-tagging is enabled (otherwise offline conversion import cannot work).
- [ ] Conversion actions inventoried; primary action identified by ID; each checked for whether it
      recorded anything in the last 90 days.
- [ ] **Trusted-data date** established and written in bold.
- [ ] Campaign map built from IDs, paused campaigns included.
- [ ] Shared budgets checked for `reference_count > 1`.
- [ ] Daily budget ceiling per campaign agreed and written down.
- [ ] Named approver recorded.
- [ ] Field source of truth for lead quality recorded — the person who knows which leads closed.
- [ ] Existing automations (asset automation, URL expansion) inventoried; opt-outs proposed through
      the gate like any other change.
