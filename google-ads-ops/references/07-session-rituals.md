# 07 — Session rituals

Having the tool is not having the routine. The week has **three session formats**, and they are
different on purpose. Name the format at the start; it determines what counts as a finished
session.

---

## Ritual 1 — Diagnosis

**Can, and often should, end with no write at all.**

Open, read, cross-reference, conclude, write the conclusion into the client file, close.

> A session that ends with *"medido, e não há o que mexer"* — measured, and there is nothing to
> change — **is a delivery**.

If every one of your sessions ends in a change, you are not optimising. You are fiddling. Accounts
die that way: each individual change is defensible, the accumulation is not, and Smart Bidding
spends its life back in the learning phase.

### Shape

1. Read `clients/<slug>/CLAUDE.md` end to end. Note the trusted-data date before looking at a
   single metric.
2. Pick a question. Not "let's look at the account" — a question. *Where did last month's money
   actually go? Is the primary conversion action still firing? Which campaign is losing impression
   share, and to what?*
3. Run the relevant queries from [`05-gaql-cookbook.md`](05-gaql-cookbook.md). Obey the two reading
   rules: **cost order**, and **campaign cost as denominator**.
4. Write the conclusion into **History** in the client file, with the date and the numbers that
   support it — including "nothing to change."
5. If something warrants a change, it becomes a **separate ritual-2 session**. Do not slide from
   diagnosis into a write because you happen to be in the terminal.

That last point is the one that gets broken. The whole value of a diagnosis session is that its
conclusions were reached without the pressure of a change already half-made.

---

## Ritual 2 — Change, with the full gate

Nine steps to change one budget. It looks like overkill until the first time **step 7** catches
something the other eight let through.

Branch → diagnose → propose in plain language → simulate → approve → apply → **confirm by read** →
commit → merge.

Full protocol, with the wording of a good proposal and the field-mask trap that step 7 exists to
catch: [`03-write-gate.md`](03-write-gate.md#the-nine-steps).

### One change per session

Not one *session* per change — one *change* per session, and if there are five, that is five
approvals and five commits. When one of them turns out to be wrong you need to know which, and a
batched commit cannot tell you.

---

## Ritual 3 — Periodic report

A closed-window read, a comparison against the previous window, and the period's decisions with
their reasons.

Because it comes out of **the same place as the operation** — the query CLI and the client file's
History section — there is no discrepancy between what was done and what you tell the client was
done. That property is the reason to generate the report this way rather than from the UI.

### Shape

1. **Closed window.** Full months or full weeks, never "the last 30 days" against "the 30 before
   that" on a partial day. Set explicit dates:
   `WHERE segments.date BETWEEN '2026-07-01' AND '2026-07-31'`.
2. **Same query, previous window.** Comparison, not a snapshot.
3. **Decisions from History**, with reasons and approvers, in the client's language.
4. **Open caveats** — anything the trusted-data date or a pending integration makes provisional.
   State them; do not let a clean-looking table imply certainty you do not have.
5. **What comes next**, and what would change that plan.

### Do not report what you did not measure

If offline conversions have not been imported for the period, the report says so on the first page.
A CPA computed from form fills, presented next to a revenue target, is a number that will be quoted
back at you for a year.

---

## Choosing the format

| Signal | Ritual |
| --- | --- |
| "How is the account doing?" / something looks off / new account | **1 — Diagnosis** |
| A specific change is proposed and justified by a read that already happened | **2 — Change** |
| End of month / week, or the client asks for a summary | **3 — Report** |
| "Just fix it" / "do whatever you think is best" | **1 first.** Then propose. A blank cheque is not an approval, and it is not valid for step 5 of the gate |

---

## What a week looks like

There is no fixed cadence that fits every account, but the shape is stable:

- **Most sessions are ritual 1.** Reading is cheap, safe, and where the findings come from.
- **Ritual 2 is rare and deliberate.** A well-run account changes slowly. Smart Bidding needs
  stability more than it needs your attention.
- **Ritual 3 is on a calendar**, not on a whim, and it uses closed windows.

The failure mode this ordering prevents: an operator who opens the terminal, sees a number they
dislike, and changes something — every time. That is the behaviour that keeps a campaign
permanently in the learning phase, and it is indistinguishable from work.

---

## Session log discipline

Every session, regardless of ritual, ends with an entry in the client file's **History**:

```markdown
- **2026-08-19** — Diagnóstico. Termos de busca dos últimos 30 dias, ordenados por custo.
  Cobertura: R$ 2.140 de R$ 3.480 (61%). Nada acima de R$ 90 sem conversão. CPA em R$ 262
  contra meta de R$ 250. **Nada alterado** — dentro da faixa, e a variação está no ruído
  de um mês com 13 conversões.
```

The value of the "nothing changed" entry is not bookkeeping. It is what stops the next session —
or the next agent, or you in four months — from re-diagnosing the same thing and reaching a
different conclusion from the same data.
