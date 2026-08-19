# 08 — The 2026 strategy playbook

The rest of this skill is about **how to change things safely**. This file is about **what to
change**, and it exists because a perfect approval gate in front of a bad decision is still a bad
decision.

Every section ends with an **Operationally** note tying the principle to a specific query in
[`05-gaql-cookbook.md`](05-gaql-cookbook.md) or a specific mutation.

---

## 1 — Strategic mindset

Google Ads is not a video game and you are not advertising to NPCs. You operate in a real market,
against real competitors, trying to convince real people who have judgement and decision-making
power. At the level that matters, Google Ads is not a traffic tool — it is a **precision
segmentation system**. Success does not belong to the smartest operator. It belongs to the most
relentless one.

### CAC versus LTV

The amateur is obsessed with driving **cost of acquisition down**. The strategist is focused on
driving **lifetime value up**.

The illustration that makes it concrete: a coffee chain's average transaction might be around $7,
while a loyal customer's lifetime value runs into the thousands. Once you understand that maths,
you gain the freedom to **dominate more expensive auctions**. If your customer is worth more, you
can afford a CAC that would bankrupt your competitors — which makes them irrelevant rather than
merely beaten.

The practical consequence for this system: **the correct target CPA is derived from what a customer
is worth, and that number does not exist anywhere in the ads account.** It has to come from the
client, and it belongs in the client memory file. An agent optimising CPA without it is optimising
a number with no denominator.

### Brand mode

Brand strength is the single biggest needle-mover on the platform. If you do not have decades to
build authority, **borrow it**: partnerships, influencer testimonials, and social proof from
established brands, placed in the ads and on the landing page. It works as a **cognitive shortcut
to trust**, cutting the buyer's perceived risk instantly.

### Volatility and resilience

Results fluctuate. Accept it. Emotional managers panic at a bad day and destroy months of
algorithmic learning with reactive changes. Strategic analysis operates on **weekly or monthly**
horizons.

> This is the same argument as [ritual 1](07-session-rituals.md#ritual-1--diagnosis) arriving from
> the strategy side: a session that ends with nothing changed is a delivery, and the discipline that
> makes it possible is ignoring daily noise.

**Operationally:** target CPA and average ticket are required fields in
[`client.toml` / the client memory file](04-client-memory.md#1-account-and-objective). Compare
periods in closed windows ([ritual 3](07-session-rituals.md#ritual-3--periodic-report)), never
day-over-day.

---

## 2 — Initial setup: optimise correctly from day 1

Training Google's algorithm is a learning process, and **optimising for clicks on a new account is
a training error**: it is like training a swimmer to run a marathon. They will have stamina and no
performance on the track.

### The click fallacy

**Never optimise for clicks.** Google is literal: ask for clicks and it will deliver clicks —
frequently accidental ones, or from habitually clicky users who will never buy. That **contaminates
the account's learning** with low-intent data, and the contamination outlives the campaign that
caused it.

### Conversion bidding from day one

Use **Maximize Conversions** or **Maximize Conversion Value** from the first day. Google holds
trillions of data points about businesses similar to yours; it uses engagement signals and market
intelligence to find buyers even with no prior history in your specific account.

### Choosing the entry vehicle

| Channel | When |
| --- | --- |
| **Search** | Capturing direct, conscious demand. The gold standard for intent. |
| **Shopping** | Physical products, where image and price drive the choice. |
| **Demand Gen** | You already have creative validated on a platform like Meta Ads and want visual scale inside Google's ecosystem. |

**Operationally:** verify the bidding strategy on every campaign with the
[campaign inventory query](05-gaql-cookbook.md#campaign-inventory) — `campaign.bidding_strategy_type`.
Anything on a click-based strategy (`MANUAL_CPC`, `TARGET_SPEND` / Maximize Clicks) on an account
with working conversion tracking is a finding. Changing it goes through
`core/mutations/bidding_strategy.py` and the gate.

---

## 3 — Bidding strategy

Bidding is the primary instruction you give the AI. It is the language that defines the **quality
of traffic you are buying**.

| Strategy | Focus | Use when |
| --- | --- | --- |
| **Maximize Conversions** | Volume of leads/sales | Volume is the priority and deal values are uniform |
| **Maximize Conversion Value** | ROI and profitability | Ticket size or LTV varies substantially between customers |

### Do not set targets at launch

**Do not set restrictive targets (tCPA / tROAS) when a campaign launches.** The algorithm needs
stability first. Wait for a stabilisation period — **a minimum of 30 days, or 15–30 consistent
conversions** — before switching a target on.

Premature targets **suffocate spend** and keep the account from ever leaving the learning phase.
This is one of the most common self-inflicted wounds in an account that "won't spend its budget."

### Scale targets progressively

Target adjustment is fine-tuning, not steering. If the account delivers 300% ROAS, move to 320%.
Forcing efficiency gradually lets the algorithm optimise without paralysing sales volume.

A target moved in one large step is functionally a new campaign: the system re-enters learning and
you lose the history you were trying to exploit.

**Operationally:** before proposing a target, run the
[conversion volume by month query](05-gaql-cookbook.md#conversion-volume-by-month--is-the-account-out-of-the-learning-phase).
If the campaign is not clearing 15–30 conversions/month, **the recommendation is to wait**, and
that is a complete, deliverable session outcome. Record the threshold check in the client file so
the next session does not re-litigate it.

---

## 4 — Account structure: the end of data fragmentation

Fragmentation is poison to Smart Bidding. Complex structures starve the AI of the statistical
volume it needs to make good decisions.

### The consolidation maths

If you have 8 campaigns generating 5 conversions each, every one of them is data-starved.
Consolidate into 2 and you have **20 conversions per entity**. That accelerates the AI's learning
and produces a far more robust machine. In modern architecture, **less is more**.

### Budget allocated from need, backwards

Calculate the investment from the outcome backwards, not from what feels right:

> Capacity for 30 clients → converts 1 in 4 leads → needs 120 leads → CPL R$ 40 →
> **required budget R$ 4,800.**

Do not base the budget on what you *think*. Base it on what the funnel *requires*. Running a budget
that cannot produce the lead volume the business needs is a strategy failure that looks like an
optimisation problem for months.

### Data moats

Accumulated history is a **defensive moat**. A mature account produces cheaper conversions and is
structurally resistant to new entrants. The more clean data you feed the AI, the higher your
competitive barrier — which is another way of saying that **churning the account structure destroys
an asset**, and consolidation is how you stop doing that.

**Operationally:** conversions-per-campaign-per-month is the fragmentation test — run the
[conversion volume query](05-gaql-cookbook.md#conversion-volume-by-month--is-the-account-out-of-the-learning-phase).
Consolidation is a **large, multi-step change** and must be proposed as a plan with a rollback
path, not executed as a run of individual mutations in one session. Every campaign that gets paused
in a consolidation is one entry in the client file's History, with the reason.

---

## 5 — Keywords and commercial intent

You are not buying words. You are buying **intents**. Google Ads is a tool for **capturing existing
demand**, not for creating desire.

### High-intent modifiers

Prioritise transactional modifiers: **comprar, preço, melhor, perto de mim, orçamento, contratar,
quanto custa** (buy, price, best, near me, quote, hire, how much). A user searching "melhor
[produto]" is one step from converting.

### Negatives are half the job

Excluding is as vital as including. A bakery must exclude "receitas" and "como manter bolos
frescos" to keep the curious out of a budget meant for buyers.

Three mandatory categories: **bargain hunters**, **information seekers**, and **job applicants**.
Full lists, pt-BR and English, with the rules for applying them:
[`09-negative-keywords.md`](09-negative-keywords.md).

### Match types in the AI era

Start with **Exact** and **Phrase** for full control. **Broad match is a scaling tool for mature
accounts** that already know exactly who the buyer is — it is not a starting position, and on an
account with thin conversion data it converts your budget into the algorithm's exploration budget.

**Operationally:** [search terms by cost](05-gaql-cookbook.md#search-terms-by-cost) is the query
that finds what you are really buying. Adding keywords or negatives goes through
`core/mutations/add_keywords.py` / `add_negative_keywords.py` and the gate — and remember the
layer-3 rule: **do not cut a keyword on inferred intent**, only on a confirmed closing rate from
whoever handles the leads ([`06-guardrails.md`](06-guardrails.md#layer-3--in-the-human)).

---

## 6 — Copywriting and the five levels of ads

Copy is an **audience filter** and a CTR lever at the same time. Generic ads attract useless
clicks; specific ads attract profit.

### The sophistication scale

| Level | Behaviour | Example |
| --- | --- | --- |
| **1** | Blind automation — dynamic keyword insertion producing nonsense phrases | eBay-style DKI |
| **2** | Generic brand arrogance with no clear offer | A big-name brand assuming recognition is an offer |
| **5** | **Surgical specificity** | Monday.com: dedicated landing pages for searches like *"Salesforce alternative"*, confronting the competitor directly and narrowing to the ideal avatar (SMBs) |

Level 5 is the target, and it is reachable without a big budget — it is a writing and page-building
discipline, not a spending one.

### The "[Recommended]" trick

Bracketed qualifiers in the headline — `[Recomendado]`, `(Oficial)` — are a tactical way to raise
perceived authority.

> **Caution, stated plainly:** this is a **grey-hat** technique. It is persuasive-by-implication,
> and Google may restrict it. Do not use `(Oficial)` on an account that is not the official source,
> and do not build a strategy that collapses if the tactic is disallowed. If you use it, note it in
> the client file so the next operator knows it was a deliberate choice.

### Ad assets are mandatory

Sitelinks, callouts, structured snippets and location assets are **non-negotiable**. They increase
your screen real estate by up to 3x for free and lift Quality Score. An account without them is
leaving the cheapest available gain on the table.

**Operationally:** inventory ads and their strength with the
[RSA query](05-gaql-cookbook.md#responsive-search-ad-inventory-and-strength) — and check
`policy_summary.approval_status` first on any campaign that stopped serving. New ads go through
`core/mutations/create_rsa.py` and the gate.

---

## 7 — Post-click experience

The landing page is where the sale happens. Spending 90% of the effort inside the platform and
neglecting the destination is a fatal engineering error.

### Ad-to-page congruence

If the ad promises *"Encanador 24h em São Paulo"*, the page must open with **that exact phrase**.
Any break in expectation activates the back button and destroys the click you just paid for.

### Friction reduction

Every extra step costs conversion. Use "use my location" buttons, short forms, and a mobile-first
design. The form field you cannot justify is the one that is costing you leads.

### Trust signals

The online buyer is sceptical. Reduce perceived risk with explicit guarantees, real testimonials,
and security seals. The objective is to move the visitor from problem to solution without friction.

**Operationally:** the [landing page query](05-gaql-cookbook.md#landing-pages-actually-being-sent-traffic)
shows where the money is actually landing. And when a keyword's Quality Score is low, check
`post_click_quality_score` in the [keyword query](05-gaql-cookbook.md#keywords-spend-quality-score-and-what-they-are-actually-buying) —
a low value there routes the fix to the **page**, not to the bid. That distinction saves a lot of
wasted bid tuning.

---

## 8 — Conversion tracking and attribution

Bad data leads to disastrous decisions. Relying only on default browser-side tracking is **data
blindness**.

### Server-side and CRM import

Importing offline conversions — sales closed by phone or recorded in the CRM — is what **closes the
loop**. Google needs to know **who actually paid**, not just who filled in a form. Without it, Smart
Bidding optimises toward form-fillers, which is exactly the population that contains your worst
leads.

### Value-based segmentation

Use conversion value rules to bid aggressively on high-value customers — for example device or
location segments with historically higher retention. This is how the LTV argument in section 1
becomes an actual bid.

**Operationally:** this is the section that gates everything else, which is why it comes first in
the [diagnostic sweep](05-gaql-cookbook.md#a-first-pass-diagnostic-sweep):

1. `customer.auto_tagging_enabled` must be **true**, or GCLID never reaches the site and offline
   import cannot work at all.
2. Every `primary_for_goal` conversion action must have **recorded something in 90 days**.
3. The **trusted-data date** in the client file must be current.

A report presenting a CPA computed from form fills next to a revenue target is a number that will
be quoted back at you for a year. Say what was measured.

---

## 9 — The Gemini horizon

Google Ads is moving from static search to a **conversational AI Mode experience**. Winning in 2027
will not come from bidding hacks — it will come from **dense assets and first-party data**.

### Optimising for AI Mode

Your **Merchant Center feed** and your site's **schema markup** are now targeting signals. The AI
recommends products based on structured data. **Your site's code is your new keyword.**

### Business Agent for Leads

Gemini-powered chat agents answering questions in real time inside the ad, removing the human wait
and capturing the lead at peak interest.

### Personal Intelligence

Targeting increasingly rests on Gemini connecting signals across Gmail, Calendar, Photos and
YouTube history to produce hyper-personalised recommendations.

> **Treat this section as direction, not as settled fact.** Ad-platform AI features ship, get
> renamed, and get withdrawn on short notice. Before acting on anything here, verify the feature
> exists in the account and in the API version you are running — and remember that a feature
> reachable by API is still a change, and still goes through the gate.

**Operationally:** the durable work here is not a setting. It is structured data on the client's
site and clean first-party conversion import — both of which are section 7 and section 8 work, and
both of which pay off regardless of which AI feature survives.

---

## Conclusion

Surviving in Google's ecosystem takes consistency, clean data, and continuous adaptation. Be
relentless in execution and strategic in vision.

And note the ordering this playbook implies, because it is the opposite of how most accounts get
worked on:

1. **Tracking** — nothing above this is real if this is broken.
2. **Structure and budget** — consolidate; size the budget from the funnel's requirement.
3. **Bidding** — conversion-based from day one; targets only after stabilisation.
4. **Intent** — keywords in, waste out.
5. **Copy and page** — the filter and the conversion.
6. **Then, and only then, tuning.**

Most operators start at 6.
