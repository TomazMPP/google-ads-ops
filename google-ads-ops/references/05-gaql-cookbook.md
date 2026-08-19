# 05 — GAQL cookbook (read-only)

Everything in this file is a **read**. None of it can change an account, so none of it needs the
gate. This is where you should be spending most of your time.

Run through `core/query.py` (or the official read-only MCP):

```bash
python core/query.py --client acme "SELECT ..."
```

---

## GAQL in ninety seconds

| Rule | Detail |
| --- | --- |
| One resource per query | `FROM campaign`. There are **no JOINs** — the resource you pick determines which fields are reachable. |
| `SELECT` fields, `metrics.*`, `segments.*` | Metrics are aggregated over the date range; **segments split the rows**. Adding `segments.date` turns one row per campaign into one row per campaign per day. |
| Date filters | `WHERE segments.date DURING LAST_30_DAYS` or `WHERE segments.date BETWEEN '2026-07-01' AND '2026-07-31'`. Some resources (`search_term_view`, `change_event`) **require** one. |
| Money is in micros | `metrics.cost_micros = 80000000` is R$ 80.00. Divide by 1,000,000. Same for `*_micros` bid and budget fields. |
| Enums | Written `'ENABLED'` here; the bare form is also accepted. |
| `LIMIT` | Optional everywhere except `change_event`, where it is **required**. |
| Zeros | A row with no impressions in the window may be omitted entirely. "Not in the result" and "zero" are different findings — check both ways before concluding. |

**Verify field names against your installed library version** before trusting any of the queries
below. See the version-drift warning in [`02-project-architecture.md`](02-project-architecture.md).

---

## Two reading rules that decide whether the numbers are real

These are not style preferences. Ignoring either produces a clean, confident, wrong conclusion.

### 1. Sort search terms by cost, never by row count

A cluster of cheap clicks fills the screen without filling the budget. `ORDER BY
metrics.cost_micros DESC`, always. The waste that matters is in the expensive tail, and it is
usually four rows long.

### 2. Use campaign cost as the denominator, not the sum of visible terms

A large share of spend carries **no reportable search term** (privacy thresholds, low-volume
queries). Divide by the sum of what you can see and every percentage you produce is inflated.

Get the true denominator first:

```sql
SELECT campaign.id, campaign.name, metrics.cost_micros
FROM campaign
WHERE segments.date DURING LAST_30_DAYS
  AND campaign.id = 2100000002
```

…then divide the search-term costs by *that*, and state the coverage gap out loud:
"termos identificados cobrem R$ 2.140 dos R$ 3.480 gastos (61%)."

---

## Account and structure

### Accounts under the MCC

Run against the **MCC** customer ID.

```sql
SELECT
  customer_client.id,
  customer_client.descriptive_name,
  customer_client.currency_code,
  customer_client.time_zone,
  customer_client.manager,
  customer_client.status,
  customer_client.level
FROM customer_client
WHERE customer_client.status = 'ENABLED'
ORDER BY customer_client.descriptive_name
```

### Account settings sanity check

```sql
SELECT
  customer.id,
  customer.descriptive_name,
  customer.currency_code,
  customer.time_zone,
  customer.auto_tagging_enabled,
  customer.test_account,
  customer.manager
FROM customer
```

`auto_tagging_enabled = false` is worth flagging immediately — without it, GCLID never reaches the
site and offline conversion import cannot work.

### Campaign inventory

The source for the campaign map in [`04-client-memory.md`](04-client-memory.md#6-campaign-map-with-ids).
**Includes paused campaigns on purpose** — those are the ones resurrected by mistake.

```sql
SELECT
  campaign.id,
  campaign.name,
  campaign.status,
  campaign.advertising_channel_type,
  campaign.advertising_channel_sub_type,
  campaign.bidding_strategy_type,
  campaign.start_date,
  campaign.end_date,
  campaign_budget.id,
  campaign_budget.name,
  campaign_budget.amount_micros,
  campaign_budget.explicitly_shared
FROM campaign
WHERE campaign.status != 'REMOVED'
ORDER BY campaign.status, campaign.name
```

### Near-duplicate campaign names

The pair that gets confused. Sort by name and read with your eyes — a double space or a different
accent will not sort adjacent to itself in any automated check, but it will be obvious here.

```sql
SELECT campaign.id, campaign.name, campaign.status
FROM campaign
WHERE campaign.status != 'REMOVED'
ORDER BY campaign.name
```

### Shared budget collisions

One budget attached to two campaigns means neither has the budget you think it has.

```sql
SELECT
  campaign_budget.id,
  campaign_budget.name,
  campaign_budget.amount_micros,
  campaign_budget.explicitly_shared,
  campaign_budget.reference_count,
  campaign_budget.status
FROM campaign_budget
WHERE campaign_budget.status = 'ENABLED'
ORDER BY campaign_budget.reference_count DESC
```

`reference_count > 1` is the flag. Then find which campaigns share it with the campaign inventory
query above, matching on `campaign_budget.id`.

---

## Conversion tracking — check this before anything else

Every recommendation downstream is worthless if this section is wrong.

### Conversion action inventory

```sql
SELECT
  conversion_action.id,
  conversion_action.name,
  conversion_action.status,
  conversion_action.type,
  conversion_action.category,
  conversion_action.primary_for_goal,
  conversion_action.counting_type,
  conversion_action.click_through_lookback_window_days
FROM conversion_action
WHERE conversion_action.status != 'REMOVED'
```

### Which actions actually recorded anything

The one that finds the action sitting at zero for ninety days. This never appears as an alert in
the UI.

```sql
SELECT
  segments.conversion_action_name,
  segments.conversion_action_category,
  metrics.all_conversions,
  metrics.all_conversions_value
FROM campaign
WHERE segments.date DURING LAST_90_DAYS
ORDER BY metrics.all_conversions DESC
```

An action that is `ENABLED` and `primary_for_goal = true` but absent from this result is a broken
tag that is actively steering Smart Bidding with nothing.

### Conversion volume by month — is the account out of the learning phase?

Smart Bidding needs roughly **15–30 conversions per campaign per month** before a target is worth
setting. See [`08-strategy-playbook.md`](08-strategy-playbook.md#3--bidding-strategy).

```sql
SELECT
  campaign.id,
  campaign.name,
  segments.month,
  metrics.conversions,
  metrics.cost_micros
FROM campaign
WHERE segments.date DURING LAST_6_MONTHS
  AND campaign.status = 'ENABLED'
ORDER BY segments.month DESC, metrics.conversions DESC
```

---

## Finding waste

### Search terms by cost

The single most valuable query in the file.

```sql
SELECT
  campaign.name,
  ad_group.name,
  search_term_view.search_term,
  search_term_view.status,
  metrics.cost_micros,
  metrics.clicks,
  metrics.conversions,
  metrics.impressions
FROM search_term_view
WHERE segments.date DURING LAST_30_DAYS
  AND metrics.cost_micros > 0
ORDER BY metrics.cost_micros DESC
LIMIT 200
```

`search_term_view.status` tells you whether the term is already added as a keyword or already
excluded — check it before proposing a negative that already exists.

### Expensive terms with zero conversions

```sql
SELECT
  campaign.name,
  search_term_view.search_term,
  metrics.cost_micros,
  metrics.clicks
FROM search_term_view
WHERE segments.date DURING LAST_30_DAYS
  AND metrics.conversions = 0
  AND metrics.clicks > 3
ORDER BY metrics.cost_micros DESC
LIMIT 100
```

The `clicks > 3` floor keeps single-click noise out. **Cost with zero conversions is a candidate
for investigation, not an automatic negative** — see
[`09-negative-keywords.md`](09-negative-keywords.md) and the human guardrails in
[`06-guardrails.md`](06-guardrails.md#layer-3--in-the-human).

### Keywords: spend, quality score, and what they are actually buying

```sql
SELECT
  campaign.name,
  ad_group.name,
  ad_group_criterion.criterion_id,
  ad_group_criterion.keyword.text,
  ad_group_criterion.keyword.match_type,
  ad_group_criterion.status,
  ad_group_criterion.quality_info.quality_score,
  ad_group_criterion.quality_info.creative_quality_score,
  ad_group_criterion.quality_info.post_click_quality_score,
  ad_group_criterion.quality_info.search_predicted_ctr,
  metrics.cost_micros,
  metrics.clicks,
  metrics.conversions
FROM keyword_view
WHERE segments.date DURING LAST_30_DAYS
  AND ad_group_criterion.status = 'ENABLED'
ORDER BY metrics.cost_micros DESC
LIMIT 100
```

The three quality sub-scores localise a low score: `post_click_quality_score` low means the landing
page, not the keyword. That routes to
[`08-strategy-playbook.md`](08-strategy-playbook.md#7--post-click-experience), not to a bid change.

### Enabled campaigns with no impressions

Silent in the UI. Usually a disapproved ad, an empty ad group, a zeroed budget, or geo targeting
that excludes everyone.

```sql
SELECT
  campaign.id,
  campaign.name,
  campaign.status,
  metrics.impressions,
  metrics.cost_micros
FROM campaign
WHERE segments.date DURING LAST_30_DAYS
  AND campaign.status = 'ENABLED'
ORDER BY metrics.impressions ASC
```

### Where the impression share is going

Distinguishes "needs more budget" from "needs a better ad or a higher bid" — two very different
recommendations that get confused constantly.

```sql
SELECT
  campaign.id,
  campaign.name,
  metrics.search_impression_share,
  metrics.search_budget_lost_impression_share,
  metrics.search_rank_lost_impression_share,
  metrics.cost_micros
FROM campaign
WHERE segments.date DURING LAST_30_DAYS
  AND campaign.advertising_channel_type = 'SEARCH'
ORDER BY metrics.cost_micros DESC
```

- **Lost to budget** high → raising the budget buys real volume.
- **Lost to rank** high → more budget buys nothing. Fix relevance, landing page, or bid.

---

## Ads and assets

### Responsive search ad inventory and strength

```sql
SELECT
  campaign.name,
  ad_group.name,
  ad_group_ad.ad.id,
  ad_group_ad.ad.type,
  ad_group_ad.status,
  ad_group_ad.ad_strength,
  ad_group_ad.policy_summary.approval_status,
  ad_group_ad.ad.responsive_search_ad.headlines,
  ad_group_ad.ad.responsive_search_ad.descriptions,
  ad_group_ad.ad.final_urls
FROM ad_group_ad
WHERE ad_group_ad.status != 'REMOVED'
```

`policy_summary.approval_status` is the first thing to check on a campaign that stopped serving.

### Landing pages actually being sent traffic

Congruence check: does the page the ad points at match what the ad promised?

```sql
SELECT
  campaign.name,
  landing_page_view.unexpanded_final_url,
  metrics.clicks,
  metrics.cost_micros,
  metrics.conversions
FROM landing_page_view
WHERE segments.date DURING LAST_30_DAYS
ORDER BY metrics.cost_micros DESC
LIMIT 50
```

---

## Targeting and negatives

### Campaign-level negatives already in place

```sql
SELECT
  campaign.id,
  campaign.name,
  campaign_criterion.criterion_id,
  campaign_criterion.keyword.text,
  campaign_criterion.keyword.match_type,
  campaign_criterion.type,
  campaign_criterion.negative
FROM campaign_criterion
WHERE campaign_criterion.negative = TRUE
  AND campaign_criterion.type = 'KEYWORD'
```

### Shared negative keyword lists and what they contain

```sql
SELECT shared_set.id, shared_set.name, shared_set.type, shared_set.status,
       shared_set.member_count, shared_set.reference_count
FROM shared_set
WHERE shared_set.type = 'NEGATIVE_KEYWORDS'
```

```sql
SELECT shared_criterion.shared_set, shared_criterion.keyword.text,
       shared_criterion.keyword.match_type, shared_criterion.type
FROM shared_criterion
```

```sql
SELECT campaign.id, campaign.name, campaign_shared_set.shared_set,
       campaign_shared_set.status
FROM campaign_shared_set
```

Three queries because the answer to "is this list actually attached to that campaign?" lives in the
third one, and a list existing is not a list being used.

### Geo, device and schedule performance

```sql
SELECT campaign.name, segments.device,
       metrics.cost_micros, metrics.clicks, metrics.conversions
FROM campaign
WHERE segments.date DURING LAST_30_DAYS
ORDER BY metrics.cost_micros DESC
```

```sql
SELECT campaign.name,
       geographic_view.country_criterion_id,
       geographic_view.location_type,
       metrics.cost_micros, metrics.conversions
FROM geographic_view
WHERE segments.date DURING LAST_30_DAYS
ORDER BY metrics.cost_micros DESC
LIMIT 50
```

```sql
SELECT campaign.name,
       ad_schedule_view.resource_name,
       campaign_criterion.ad_schedule.day_of_week,
       campaign_criterion.ad_schedule.start_hour,
       campaign_criterion.ad_schedule.end_hour,
       metrics.cost_micros, metrics.conversions
FROM ad_schedule_view
WHERE segments.date DURING LAST_30_DAYS
```

---

## Change history — who touched this account

The monthly drift audit from [`04-client-memory.md`](04-client-memory.md#maintenance). Catches
changes made in the UI, by an agency that still has access, or by an automation you believed was
off.

```sql
SELECT
  change_event.change_date_time,
  change_event.user_email,
  change_event.client_type,
  change_event.change_resource_type,
  change_event.resource_change_operation,
  change_event.changed_fields,
  change_event.campaign,
  change_event.old_resource,
  change_event.new_resource
FROM change_event
WHERE change_event.change_date_time DURING LAST_14_DAYS
ORDER BY change_event.change_date_time DESC
LIMIT 1000
```

Constraints that will bite you: the window **cannot reach further back than 30 days**, and `LIMIT`
is **mandatory** (max 10,000). `client_type` distinguishes a UI edit from an API call from a Google
automated change — which is exactly the distinction you are looking for.

---

## Keyword Planner (Standard access only)

`KeywordPlanIdeaService.GenerateKeywordIdeas` is a service call, not GAQL. It takes seed keywords
and/or a URL and returns ideas with average monthly searches, competition, and a bid range.

**On Basic developer-token access it does not answer.** If keyword research is core to your
workflow, that alone is the argument for requesting Standard in
[`01-access-setup.md`](01-access-setup.md#getting-to-standard).

Wrap it as `core/keywords.py` — read-only, so no gate. Cross the output against what the account
already buys (the `keyword_view` query above) before proposing anything.

---

## A first-pass diagnostic sweep

Run in this order on an unfamiliar account. Each step can invalidate everything after it, which is
why the order is not negotiable.

1. **Account settings** — auto-tagging on? currency and timezone as expected?
2. **Conversion actions** — which exist, which are primary, which recorded anything in 90 days.
3. **Trusted-data date** — confirm with the client memory file before reading a single metric.
4. **Campaign inventory** — including paused. Build the ID map.
5. **Shared budget collisions** — `reference_count > 1`.
6. **Enabled campaigns with no impressions.**
7. **Impression share lost to budget vs rank.**
8. **Search terms by cost**, with the campaign cost as denominator.
9. **Keywords by cost**, with quality sub-scores.
10. **Change history**, 14 days — did anyone else touch this?

Write the findings into `clients/<slug>/CLAUDE.md`. **Change nothing.** A first session that ends
with a complete diagnosis and zero writes is the correct outcome.
