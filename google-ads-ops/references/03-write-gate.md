# 03 — The write gate

This is the file that makes the rest of the system safe to point at someone else's ad spend. Read
it in full before the first write, and re-read the nine steps before each one until they are muscle
memory.

---

## The rule

**Every write operation runs as a simulation by default.**

The Google Ads API has a request-level parameter that fully validates an operation without
executing it: `validate_only`. It is **on unless you say otherwise**.

The detail that makes this work is not the protocol — it is the **default**. If applying were the
normal behaviour and simulating were the flag, the gate would last about a week. Defaults are
policy; everything else is a reminder.

```python
request.validate_only = not apply     # apply defaults to False
```

---

## The nine steps

Nine steps to change one budget. It reads like overkill right up until the first time **step 7**
catches something the other eight let through.

### Step 1 — Branch

```bash
git switch -c acme/reduce-budget-brand-campaign
```

Named for the client and the change. Before anything else, so there is always a clean point to
return to and a name for what you were doing.

### Step 2 — Diagnose from live data

Query the account. **Never propose from memory of the account** — not from last week's session, not
from the client memory file's campaign map, not from the summary earlier in this conversation.
Pull the current values. Recipes: [`05-gaql-cookbook.md`](05-gaql-cookbook.md).

Check the client's **trusted-data date** first ([`04-client-memory.md`](04-client-memory.md)).
Nothing before it informs a bid or a budget.

### Step 3 — Propose, in plain language

To the operator, in **pt-BR** by default. A complete proposal states:

- **What** changes — the field, in words, not the API path.
- **On which campaign ID** — the ID, and the name only as a courtesy label. Names collide.
- **From what value to what value** — both, with currency and units spelled out.
- **Why** — grounded in a number that was just read, with its date window.
- **What would make this wrong** — the assumption that, if false, flips the recommendation.

> Campanha `2109887654` (*Institucional — Search*): orçamento diário de **R$ 120,00 → R$ 80,00**.
> Motivo: nos últimos 30 dias (01–30/07) gastou R$ 3.480 com 4 conversões — CPA de R$ 870 contra a
> meta de R$ 250 registrada no arquivo do cliente.
> O que tornaria isso errado: se as conversões offline de julho ainda não subiram para a conta. Não
> encontrei importação registrada depois de 12/07 — vale confirmar com quem envia o CRM antes.

### Step 4 — Simulate

Run the script **without** the apply flag. Google validates the full request and changes nothing.

```bash
python core/mutations/campaign_budget.py --client acme --campaign 2109887654 --daily 80
```

Show the operator what the validation returned, including a clean `partial_failure`/error section.
A silent pass is a result and should be stated as one.

### Step 5 — Get explicit approval

From the **named person** in the client memory file, not "the client."

Approval is **specific to the simulation just shown**. A "go ahead" given before step 4 does not
carry forward. If the proposal changed at all between the approval and the apply — a different
value, a different campaign, an extra operation — the approval is void and step 3 restarts.

### Step 6 — Apply

Re-run the same command with the apply flag. Same script, same arguments, one flag different.

```bash
python core/mutations/campaign_budget.py --client acme --campaign 2109887654 --daily 80 --apply
```

Never with the flag on the first run. Never.

### Step 7 — Confirm by reading it back

**The API's success response is not proof the field changed.** This is the step that earns the
other eight. See [the field-mask trap](#the-field-mask-trap) below.

```bash
python core/query.py --client acme "SELECT campaign.id, campaign.name, campaign_budget.amount_micros FROM campaign WHERE campaign.id = 2109887654"
```

Read the value back and **show it to the operator**. If it does not match what was requested, the
change did not happen, regardless of what the mutate returned.

### Step 8 — Commit

One commit per change. Title names the client and the change; body carries the reasoning, the
read-back result, and who approved.

```
fix(acme): reduce daily budget on campaign 2109887654 to R$ 80

Campaign "Institucional — Search" spent R$ 3,480 over the last 30 days
for 4 conversions — CPA R$ 870 against the R$ 250 target recorded in
clients/acme/CLAUDE.md.

Simulation: passed, no errors.
Read-back: campaign_budget.amount_micros = 80000000 (R$ 80.00). Confirmed.
Approved by: Marina Duarte (marketing lead), 2026-08-19 14:20 BRT.

Caveat carried forward: no offline conversion import registered after
2026-07-12. If July CRM data lands late the CPA above is overstated;
revisit before cutting further.
```

### Step 9 — Merge

Back to the main branch. The repository history is now the audit log of the account.

---

## The field-mask trap

The API will tell you it applied a change **even when nothing changed**.

This is not a bug. It is how the client library builds the update mask. The common idiom —

```python
client.copy_from(operation.update_mask, protobuf_helpers.field_mask(None, campaign._pb))
```

— diffs your object against the **protobuf defaults** and sends only what differs. The practical
consequence:

| Change | Proto default | In the mask? |
| --- | --- | --- |
| Set a boolean to `True` | `False` | yes |
| **Set a boolean to `False`** | `False` | **no** |
| Set a string to `"something"` | `""` | yes |
| **Clear a string to `""`** | `""` | **no** |
| Set a number to `80000000` | `0` | yes |
| **Zero a number** | `0` | **no** |

So: **turning something off, clearing a text field, or zeroing a number silently falls out of the
mask.** The operation goes up, Google accepts it, returns success, and the field is exactly as it
was.

The classic case is switching off a campaign automation. The response comes back positive, the
report says you turned it off, and the automation keeps running.

### The fix

Declare the mask **explicitly**, with the field path, whenever the change is off / empty / zero:

```python
operation = client.get_type("CampaignOperation")
campaign = operation.update
campaign.resource_name = campaign_service.campaign_path(customer_id, campaign_id)
campaign.network_settings.target_content_network = False        # a "turn off"

# DO NOT let the helper infer this one — False == default, so it would be dropped.
operation.update_mask.paths.append("network_settings.target_content_network")
```

Paths in an update mask are **relative to the resource being updated** (`status`, not
`campaign.status`), and dotted for nested messages
(`network_settings.target_content_network`).

**Ask your agent, once, and put it in the project `CLAUDE.md`:**

> "Whenever the change is turning off a boolean, clearing a text field or zeroing a number, declare
> the update mask explicitly with the field path instead of letting the library infer it. And after
> every applied write, run a read of the same field and show me the value that came back. Write this
> rule into the project context file."

---

## What the engine enforces on its own

Everything above is protocol, which means it depends on discipline. These four are enforced in
code, which means they do not:

1. **`apply` defaults to `False`.** The only guardrail in the entire system that does not depend on
   a human remembering something — and therefore the most important one.
2. **Mode and account printed at the top of every run.** `APPLY — THIS CHANGES THE ACCOUNT` next to
   the customer ID, before any output. Catches the wrong-account mistake, which is the one that
   actually happens.
3. **`partial_failure = False`.** It is incompatible with `validate_only` anyway, and it is the
   wrong posture: one script does one thing, so a partial success is a failure you want raised, not
   absorbed.
4. **Errors translated with the field path.** `INVALID_ARGUMENT` alone tells you nothing.
   `INVALID_ARGUMENT` at `operations[0].update.campaign_budget` tells you what to fix.

---

## Git as the audit log

One branch and one commit per intervention. This is worth the ceremony for three reasons, in this
order:

1. **You can revert.** Every change has a known-good predecessor and a diff.
2. **You can explain it to the client.** "Why did this campaign's bid strategy change on the 9th?"
   has an answer with a date, a reason, and a named approver.
3. **You do not repeat the mistake four months later.** Including the mistake of *undoing a correct
   decision* — see the do-not-revert list in [`04-client-memory.md`](04-client-memory.md).

**Ask your agent:**

> "Before any change to an account, open a branch with a descriptive name. After applying and
> confirming by read, make a commit whose title says the client and the change, and whose body says
> the reason, what the confirmation read returned, and who approved."

**Never in a commit message, a branch name, or a log:** the developer token, the refresh token, a
client's contact details, or anything from `secrets.env`. Customer IDs are fine — they are not
secret and they are the only reliable way to name what changed.

---

## When the gate feels like it is in the way

It will. Some honest answers to the arguments you will make to yourself:

| "But…" | Answer |
| --- | --- |
| "It's a tiny budget change." | The gate costs ninety seconds. A wrong budget on the wrong campaign ID costs a weekend. |
| "The client already said yes to the plan last week." | They approved a plan, not this request. Step 5 is approval of **a simulation they have seen**. |
| "I'm going to make five changes, one approval is fine." | Five approvals. When one of them turns out wrong you need to know which, and a batched commit cannot tell you. |
| "The simulation passed, so the apply will too." | Usually true, and irrelevant — step 7 is not about whether the apply errors, it is about whether the field moved. |
| "I'll run with --apply and just check after." | Then the account is already changed and the only remaining option is a second change to undo it. That is two entries in the audit log for one decision. |
