<!--
Design document for a Google Ads API developer token upgrade request
(Test → Basic, or Basic → Standard).

Submitted through the MCC: Adm. (Admin) → Central de API (API Center) → the
access-level request form.

HOW TO USE THIS FILE
- Write in ENGLISH. Replace every <PLACEHOLDER>.
- Delete the HTML comments before submitting.
- Section 6 is the section that does the work. Do not shorten it. A reviewer's
  main concern is unattended, unbounded writes against advertiser accounts; that
  section is where you demonstrate the system is structurally incapable of them.
- Only claim what is true. If your tool does something this template says it
  does not, change the template, not the tool's behaviour on the day of review.
- Timeline: days to weeks, and it can be denied. Build the whole system while
  you wait -- when the token levels up, you are already finished.

Reference: references/01-access-setup.md, "Getting to Standard".
-->

# Google Ads API — Developer Token Access Request

**Requested access level:** <Basic | Standard>
**Current access level:** <Test | Basic>
**Manager account (MCC) ID:** <123-456-7890>
**Date:** <YYYY-MM-DD>

---

## 1. Company and contact

| Field | Value |
| --- | --- |
| Legal entity name | <Legal name, or "individual / sole proprietor" if applicable> |
| Website | <https://example.com> |
| Country | <Brazil> |
| Manager account (MCC) ID | <123-456-7890> |
| Contact name | <Full name> |
| Contact email | <email@example.com> |
| Requester type | <Independent developer building an internal-use tool> |

<!-- Be precise about requester type. "Internal tool, single operator, not
     distributed" is a materially different review from "agency platform". -->

---

## 2. Tool overview

<TOOL NAME> is an internal command-line tool used by <COMPANY / OPERATOR> to manage the Google Ads
accounts we operate on behalf of our advertiser clients, all of which are linked under our single
manager account (MCC <123-456-7890>).

Explicitly:

- It is an **internal tool**. It is **not sold, not resold, not white-labelled**, and not
  distributed to any third party.
- It runs on the **command line**, on operator workstations. There is **no public interface**, no
  hosted web application, no mobile application, and no self-service sign-up.
- It performs both **read and write** operations. Every write passes through a mandatory human
  approval gate described in section 6.

---

## 3. Users

The only users are **internal operators** — currently <N> person/people.

The advertisers whose accounts we manage **do not have access to the tool** and cannot invoke it.
We operate their accounts on their behalf through our manager account, under the account access
they have granted us.

There is no user registration, no multi-tenant access model, and no path by which a third party can
run an operation.

---

## 4. Architecture

| Component | Description |
| --- | --- |
| **Engine** | A single shared Python module wrapping the official `google-ads` client library. All API access, read and write, goes through it. |
| **Authentication** | OAuth 2.0 (installed-application / desktop flow) plus our developer token. The OAuth credential belongs to an operator with manager-account access. |
| **Account targeting** | `login_customer_id` is **always our MCC**. Only the target `customer_id` changes between clients. One credential, one code path, one operator. |
| **Per-client configuration** | A small configuration file per client holding the customer ID and metadata. It contains no credentials. |
| **Credential storage** | Local to the operator workstation, outside version control, handled as password material. |
| **Auditability** | Every account change is committed to a Git repository with the reason, the verification read, and the name of the person who approved it. |

---

## 5. API services and resources used

**Read:**

- `GoogleAdsService.SearchStream` / `Search` — all reporting and account inspection. Resources
  queried include `customer`, `customer_client`, `campaign`, `campaign_budget`, `ad_group`,
  `ad_group_ad`, `ad_group_criterion`, `keyword_view`, `search_term_view`, `conversion_action`,
  `campaign_criterion`, `shared_set`, `shared_criterion`, `campaign_shared_set`,
  `landing_page_view`, `geographic_view` and `change_event`.
- `CustomerService.ListAccessibleCustomers` — account discovery.
- <`KeywordPlanIdeaService.GenerateKeywordIdeas` — keyword research. Delete if not requesting Standard.>
- <`GeoTargetConstantService.SuggestGeoTargetConstants` — resolving city names to location IDs.>

**Write:**

- `CampaignService.MutateCampaigns` — status and campaign settings.
- `CampaignBudgetService.MutateCampaignBudgets` — daily budgets.
- `AdGroupService.MutateAdGroups`, `AdGroupAdService.MutateAdGroupAds`,
  `AdGroupCriterionService.MutateAdGroupCriteria` — ad groups, ads and keywords.
- `CampaignCriterionService.MutateCampaignCriteria` — negative keywords, locations, ad scheduling.
- `SharedSetService` / `SharedCriterionService` / `CampaignSharedSetService` — shared negative
  keyword lists.

**We do not use:**

- Any bulk or batch job service for unattended mass mutation.
- <Any service outside the list above — name the notable ones you are not using, e.g. offline user
  data / customer match, billing setup, account creation.>
- Any automated scheduling. The tool is invoked manually by an operator; there is no cron, no
  daemon, and no unattended process.

---

## 6. Write safety — the human approval gate

**This is the core design property of the tool.**

Every write operation is implemented as a small, single-purpose script. All of them call one shared
write function in the engine, and that function accepts an `apply` parameter which **defaults to
`false`**.

- With `apply = false` (the default), the request is sent with the API's **`validate_only` flag set
  to `true`**. Google validates the operation in full and **nothing is changed**. The tool prints
  the validation result and exits.
- Only with `apply = true` — which requires the operator to pass an explicit `--apply` flag — is the
  request sent for execution.

**This is the engine's default behaviour, not an option a caller may forget to enable.** A script
that omits the flag simulates. There is no code path that writes without it.

The operating protocol around it:

1. The operator diagnoses using read-only queries.
2. The proposed change is written out in plain language: which account, which entity ID, the current
   value, the new value, and the reason.
3. The write script is run **in validation mode**. Nothing changes.
4. The validation output is reviewed by a **named human approver**.
5. Only after explicit approval of that specific validated operation is the script re-run with
   `--apply`.
6. After execution, the tool performs a **verification read** of the same field and displays the
   value returned by the API, because a successful mutate response alone does not prove the field
   changed.
7. The change is committed to version control with the reason, the verification read, and the name
   of the approver.

Additional constraints, by design:

- **One operation per script.** There is no general-purpose mutation command and no scripted
  chaining of operations.
- **No bulk mutation.** Operations act on a single named entity, identified by ID.
- **No unattended execution.** Every run is initiated interactively by an operator.
- **`partial_failure` is disabled.** A partially applied operation is treated as a failure to be
  surfaced, not absorbed.
- **Written per-account limits.** Daily budget ceilings are recorded per client and enforced by the
  operator before a change is proposed.

---

## 7. Data handling

- The tool **does not collect or store end-user personal data.** It reads campaign configuration and
  **aggregated** performance metrics, for reporting and account management.
- No end-user identifiers are uploaded. <We do not use Customer Match or offline user-data upload —
  delete or amend if untrue.>
- Retrieved data is used solely to manage the advertiser accounts it came from, and to produce
  reports for those same advertisers.
- **Credentials** — the developer token, OAuth client secret and refresh token — are stored locally
  on operator workstations, **excluded from version control**, and handled as password material.
- The tool transmits data only to Google's API endpoints. There is no third-party data sharing and
  no external analytics.

---

## 8. Scale and requested level

| Field | Value |
| --- | --- |
| Accounts managed under the MCC | <N> |
| Expected daily API operations | <low / moderate — give an order of magnitude, e.g. "under 2,000"> |
| Growth expectation | <e.g. "up to 20 accounts within 12 months"> |
| Requested access level | **<Basic | Standard>** |
| Reason for the level | <e.g. "Our reporting volume across N accounts exceeds the Basic daily operation limit", or "Keyword research via KeywordPlanIdeaService requires Standard access."> |

---

## 9. Interface examples

Representative commands. Note that example 3 shows the **validation step**, which is the default,
and example 4 shows the **separate, explicit apply step** that follows human approval.

**1. List the accounts under the manager account (read):**

```
$ python core/accounts.py
1234567890  ACME Advocacia          BRL  America/Sao_Paulo  ENABLED
2345678901  Beta Serviços           BRL  America/Sao_Paulo  ENABLED
```

**2. Report on campaign spend (read):**

```
$ python core/query.py --client acme \
    "SELECT campaign.id, campaign.name, metrics.cost_micros, metrics.conversions
     FROM campaign WHERE segments.date DURING LAST_30_DAYS"

2100000001  Marca                    R$   842.00   17.0
2100000002  Trabalhista — Genérico   R$ 3,480.00    4.0
```

**3. Change a campaign budget — DEFAULT MODE, validation only, nothing changes:**

```
$ python core/mutations/campaign_budget.py --client acme --campaign 2100000002 --daily 80

================================================================
  MODE:    SIMULATION — nothing will change
  ACCOUNT: 1234567890
  OP:      mutate_campaign_budgets x1
================================================================
Validation passed. NOTHING WAS CHANGED. Re-run with --apply after approval.
```

**4. The same change, applied after explicit human approval, then verified by a read:**

```
$ python core/mutations/campaign_budget.py --client acme --campaign 2100000002 --daily 80 --apply

================================================================
  MODE:    APPLY — THIS CHANGES THE ACCOUNT
  ACCOUNT: 1234567890
  OP:      mutate_campaign_budgets x1
================================================================

--- confirmation read -------------------------------------------
  campaign 2100000002 · Trabalhista — Genérico · daily budget = R$ 80.00
-----------------------------------------------------------------
```
