# 04 — Client memory

This is the step that separates a toy from an operation, and the only one with nothing technical in
it.

**The code rewrites itself in an afternoon. This file is a year of the account.** Treat it as the
deliverable it is.

It lives in the *read* half of the system rather than the write half on purpose: it is the product
of looking at the account, not of changing it.

---

## Two files per client

```
clients/acme/
├── client.toml     configuration — machine-read
└── CLAUDE.md       operational memory — agent-read, auto-loaded in that folder
```

### `client.toml` — short, and only facts

```toml
[account]
slug              = "acme"
customer_id       = "1234567890"     # digits only, no dashes
descriptive_name  = "ACME Advocacia — Search"
currency          = "BRL"
time_zone         = "America/Sao_Paulo"
login_customer_id = "9876543210"     # the MCC. Same for every client.

[reporting]
language = "pt-BR"                   # language for proposals and reports
```

Template: [`../assets/client.toml.template`](../assets/client.toml.template).

### `CLAUDE.md` — the memory

Auto-loaded by the agent when working in that folder. Template:
[`../assets/client-CLAUDE.md.template`](../assets/client-CLAUDE.md.template).

Eight sections, each of which exists because its absence caused a specific failure.

---

## 1. Account and objective

Not "leads." **The exact event that counts as a lead**, named as it appears in the account, with a
target cost per lead if one exists.

> **Objective:** conversion action `Formulário — Consulta Trabalhista` (ID `987654321`), primary,
> counting `ONE_PER_CLICK`. Target CPL **R$ 250**. Ceiling before escalating: R$ 400.
>
> **Not** counted as an objective: `Clique WhatsApp` (ID `987654322`) — fires on tap, not on
> conversation. Kept as a secondary signal only; **never** optimise against it.

Why it matters: "leads" resolves to three different numbers in most accounts, and an agent
optimising against the wrong one will confidently destroy the campaign that works.

## 2. Business

The niche **at the precision the auction demands**. Labour law and social-security law are
different markets with different keywords. If the file says only "law firm," the agent will propose
both.

Include: what is actually sold, average ticket, sales cycle, who the buyer is, and where the client
can and cannot serve.

> Exclusively **labour law, employee side**. Does **not** take employer-side cases, does **not**
> take social-security (INSS) cases — these come in constantly through search and are pure waste.
> Average case fee R$ 4,000–12,000, closing takes 2–6 weeks. Serves Greater São Paulo only.

## 3. People

Names. Not roles, not "the client."

| Role | Person | Notes |
| --- | --- | --- |
| **Approves writes** | Marina Duarte | The only valid approver for step 5 of the gate |
| Receives reports | Marina Duarte, Ricardo Sá | Monthly, first business day |
| Field source of truth | Juliana (reception) | The only person who knows which leads actually closed |

That last row is not decoration. Conversion counts do not rank lead *quality* — the only source
that does is the person who answers the phone.

## 4. Write rules

What never gets changed, and the ceilings.

> - **Never** touch the `Marca` campaign (`2100000001`) without Marina explicitly naming it. It is
>   defensive; its CPA is supposed to look bad.
> - **Daily budget ceiling per campaign:** R$ 200. Anything above needs a separate conversation,
>   not an approval.
> - **Never** enable Broad match on any campaign until the account clears 30 conversions/month on
>   the primary action.
> - **Never** re-enable auto-apply recommendations. See
>   [`06-guardrails.md`](06-guardrails.md#layer-2--on-the-platform).

## 5. Trusted-data date

**In bold, at the top of the metrics section.**

> **Trusted data starts 2026-03-14.** Before that, the form on `/contato` fired the conversion tag
> on page load rather than on submit. Everything earlier is inflated by roughly 6x and **must not
> be used to justify a bid, a budget, or a pause.**

If tracking has ever been broken there is a date from which the data is sound, and nothing before
it informs a decision. Without this line the agent will use three-year-old data to justify today's
bid, and will do it with enormous confidence.

## 6. Campaign map, with IDs

**Names lie.** Old accounts accumulate near-homonymous campaigns, and a double space or a different
accent in a name is how you end up editing the wrong one. **The ID does not lie.**

| ID | Name | Type | Status | Daily budget | Bidding |
| --- | --- | --- | --- | --- | --- |
| `2100000001` | Marca | Search | ENABLED | R$ 30 | Maximize conversions |
| `2100000002` | Trabalhista — Genérico | Search | ENABLED | R$ 150 | Maximize conversions, tCPA R$ 250 |
| `2100000003` | Trabalhista — Genérico (antigo) | Search | PAUSED | R$ 0 | — |

Note rows 2 and 3. That is exactly the pair that gets confused.

Regenerate this section from the account rather than editing it by hand — see
[`05-gaql-cookbook.md`](05-gaql-cookbook.md#campaign-inventory). Include **paused** campaigns; they
are the ones that get resurrected by mistake.

Also map the conversion actions, with IDs, marking which are primary and which last recorded a
conversion.

## 7. History

Every relevant decision, dated, with the reason. Newest first.

> - **2026-08-19** — Cut `2100000002` daily budget R$ 120 → R$ 80. CPA R$ 870 over 30d against a
>   R$ 250 target. Approved by Marina. Caveat: no offline import after 2026-07-12.
> - **2026-08-05** — Measured, nothing changed. Search terms clean, CPA within target, impression
>   share lost to rank is 4%. No action warranted.
> - **2026-07-22** — Added `[advogado trabalhista sp]` exact. Term was already converting on phrase
>   at R$ 190 CPL.

A session that ends with "measured, nothing to change" **gets an entry**. It is evidence the
account was looked at, and it is what stops the next session from re-diagnosing the same thing.

## 8. Do-not-revert list

Decisions that look wrong and are not, each with the reason.

Without this, you — or the agent — will "fix" the same thing every three weeks.

> - **`Marca` campaign has a terrible CPA.** Intentional. It is defensive against a competitor
>   bidding on the brand name; the value is in the traffic *not* lost, which does not show up as a
>   conversion. Do not pause it.
> - **`[advocacia trabalhista gratuita]` is a negative even though it converts.** Those leads do
>   not close — confirmed with Juliana, 2026-05-30, 0 of 14 closed. The conversion count rewards it;
>   the business does not.
> - **We do not use Performance Max here.** Tried 2026-02 to 2026-04, cannibalised brand search and
>   the placement report was unusable. Marina's call, not a technical limitation.

---

## How it gets built

It does not start complete. **It is born from the reads in
[`05-gaql-cookbook.md`](05-gaql-cookbook.md) and it grows every week.**

**Ask your agent:**

> "Create the client template with the two files and the sections above. Then, for client X, read
> the account and fill in the campaign map with the ID, type, status, budget and bidding strategy of
> each one, and list the active conversion actions. Write nothing to the account. Leave everything
> that only I can answer blank, marked as pending."

That last clause matters. Sections 1 through 4 and 8 are **human knowledge** — the agent cannot
derive the average ticket, who approves, or which leads actually closed. It should mark them
`⚠️ PENDENTE` and ask, not guess. A confidently invented target CPA is worse than a blank one.

---

## Maintenance

| When | Do |
| --- | --- |
| Every session | Append to **History** — including "nothing changed" |
| After any applied write | Update the **Campaign map** row that changed |
| When a decision looks wrong but is deliberate | Add it to the **Do-not-revert list** immediately, while the reason is fresh |
| When tracking is fixed or breaks | Update the **Trusted-data date** in bold |
| Monthly | Regenerate the campaign map from the account and diff it — drift means something changed outside this system |

That last one is the audit that catches changes made in the UI by someone else, by an agency that
still has access, or by an automation you thought was off.
