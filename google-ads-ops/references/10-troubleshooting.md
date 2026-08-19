# 10 — Troubleshooting

The organising fact: **there are four candidate layers — credential, scope, developer token,
account permission — and the error the API returns rarely names the right one.** This file is the
translation table.

Run `core/doctor.py` first, always. It isolates the layer in five seconds, before you spend an hour
debugging a different one.

---

## Decision tree

```
Something failed
│
├─ Does core/doctor.py pass?
│  ├─ No → the failing layer is named in its output. Jump to that section below.
│  └─ Yes → the environment is fine; the problem is this account, this query, or this mutate.
│
├─ Is it an auth-shaped message (permission, scope, token, credential)?
│  └─ It is almost never the layer the message names. See "Auth failures" below.
│
├─ Is it a query error?
│  └─ Version drift or an illegal field combination. See "Query failures".
│
├─ Did the mutate succeed but nothing changed?
│  └─ Field mask. See "Silent failures" — this one produces no error at all.
│
└─ Is the account simply not serving?
   └─ Not an API problem. See "The account is not serving".
```

---

## Auth failures

| Message / symptom | Actual cause | Fix |
| --- | --- | --- |
| `DEVELOPER_TOKEN_NOT_APPROVED` | The token is still on Test access, or is pending an upgrade | Nothing in the code is wrong. Wait, or request the upgrade. [Step 2](01-access-setup.md#step-2--the-developer-token-and-the-patience-it-demands) |
| `Request had insufficient authentication scopes` / `ACCESS_TOKEN_SCOPE_INSUFFICIENT` | Someone ran `gcloud auth application-default login` **without `--scopes`**, overwriting the credential with a valid token that lacks `adwords` | Re-run the **scoped** command. It is in caps in the project `CLAUDE.md` for this reason. [Step 3.5](01-access-setup.md#35--mint-the-refresh-token--and-the-trap) |
| `gcloud` says a scope is missing — **the exact scope you just passed** | PowerShell split the comma-separated list into two arguments | Quote the scope list: `--scopes="https://…/adwords,https://…/cloud-platform"` |
| `USER_PERMISSION_DENIED` | Usually **not** the credential. Either `login_customer_id` is not the MCC, or the account is linked by individual invitation rather than through the MCC | Check `login_customer_id` in `secrets.env` (digits only, no dashes). Then verify the account appears in [the `customer_client` query](05-gaql-cookbook.md#accounts-under-the-mcc). If it does not, redo the link |
| `AuthenticationError.NOT_ADS_USER` | You authorised with the wrong Google account in the browser — typically a personal account instead of the one with MCC access | Re-run the scoped `gcloud` command and pick the right account at the first prompt |
| `AuthorizationError.DEVELOPER_TOKEN_PROHIBITED` | The developer token belongs to a different MCC than the one in `login_customer_id` | Both must come from the same manager account |
| `Google Ads API has not been used in project … before or it is disabled` | Step 3.2 was skipped | Enable the Google Ads API in the Cloud project's API Library |
| **Access dies every 7 days** | The OAuth consent screen is still in **Testing** mode, which expires refresh tokens weekly | Publish the app to **In production**. [Step 3.3](01-access-setup.md#33-configure-the-oauth-consent-screen) |
| `invalid_grant` | The refresh token was revoked, the Google password changed, or the consent screen went back to testing | Re-run the scoped `gcloud` command |
| Engine exits: credential is type `service_account` / fields missing | You pointed `GOOGLE_ADS_CREDENTIALS_PATH` at the **downloaded** `client_secret.json` instead of the file `gcloud` **generated** | Point it at `%APPDATA%\gcloud\application_default_credentials.json`. [The two JSON files](01-access-setup.md#the-two-json-files-and-the-next-mistake-in-the-queue) |
| `CUSTOMER_NOT_ENABLED` | The account is cancelled or suspended, usually for billing | Not fixable from here. Tell the client |

---

## Query failures

| Message / symptom | Actual cause | Fix |
| --- | --- | --- |
| `QueryError.UNRECOGNIZED_FIELD` | Version drift — the field was renamed or removed, or never existed under that name | Check your library version and grep the installed package. **Never invent a field name to make it compile.** See the warning in [`02`](02-project-architecture.md) |
| `PROHIBITED_FIELD_COMBINATION_IN_SELECT_CLAUSE` | A metric or segment is not available on the resource you selected `FROM` | GAQL has no JOINs. Change the resource, or split into two queries |
| `REQUESTED_METRICS_FOR_MANAGER` | You asked for metrics while querying the **MCC** customer ID | Manager accounts hold no metrics of their own. Run the query per child account |
| `search_term_view` returns nothing / errors | It **requires** a date filter in `WHERE` | Add `segments.date DURING LAST_30_DAYS` |
| `change_event` errors immediately | `LIMIT` is **mandatory**, and the window cannot exceed 30 days back | Add `LIMIT 1000` and keep the range inside 30 days |
| Row counts explode unexpectedly | You added a `segments.*` field. Segments split rows; they do not filter them | Remove the segment, or aggregate downstream |
| A campaign you expect is missing from results | It had **zero impressions** in the window, so the row may be omitted entirely | "Absent" and "zero" are different findings. Re-run without the date-bound metrics to confirm the campaign exists |
| Numbers are ~1,000,000x too large | `*_micros` fields | Divide by 1,000,000 |
| `KeywordPlanIdeaService` does not answer | Requires **Standard** developer-token access | Not a code problem. [Step 2](01-access-setup.md#the-three-access-levels) |
| `RESOURCE_EXHAUSTED` / `QuotaError` | Daily operation ceiling on Basic access (~15k/day), or a per-minute burst limit | Batch reads, cache locally, back off. If it is chronic, that is the argument for Standard |

---

## Mutate failures

| Message / symptom | Actual cause | Fix |
| --- | --- | --- |
| `MutateError.RESOURCE_NOT_FOUND` | The resource ID belongs to a **different account**, or you built the resource name with the wrong customer ID | Verify with a read against the same customer ID before mutating. This is usually a wrong-client mistake, which is why the engine prints the account at the top of every run |
| `FieldMaskError.FIELD_HAS_SUBFIELDS` / `FIELD_NOT_FOUND` | An update-mask path is wrong. Paths are **relative to the resource** (`status`, not `campaign.status`) and dotted for nested messages | [The field-mask section](03-write-gate.md#the-field-mask-trap) |
| `Partial failure is not supported with validate only` | `partial_failure=True` alongside `validate_only=True` | Keep `partial_failure = False`. One script does one thing; a partial success is a failure you want raised |
| `INVALID_ARGUMENT` with no useful detail | The detail **is** there — in `error.location.field_path_elements` | Make sure the engine's error translator prints the field path. `INVALID_ARGUMENT` at `operations[0].update.campaign_budget` is a fixable message; `INVALID_ARGUMENT` alone is not |
| `OPERATION_NOT_PERMITTED_FOR_CONTEXT` / campaign-type errors | The field does not apply to this campaign type — e.g. a Search-only setting on Performance Max | Check `campaign.advertising_channel_type` first |
| The simulation passes but the apply fails | Genuinely rare. Usually a state change between the two runs, or a budget/entity limit only enforced on write | Re-read, re-simulate, re-propose. Do **not** retry the apply blind |

---

## Silent failures — no error at all

**This category is why step 7 of the gate exists.**

| Symptom | Cause | Fix |
| --- | --- | --- |
| Mutate returns success, **field unchanged** | The auto-generated update mask diffs against protobuf defaults, so turning a boolean **off**, clearing a string, or zeroing a number falls out of the mask entirely | Declare `update_mask.paths` explicitly. [The field-mask trap](03-write-gate.md#the-field-mask-trap) |
| "I turned that automation off last month" and it is still running | Same cause, and the report said it worked | Read the field back. **The API response is not proof** |
| A negative keyword you added is gone | **Auto-apply recommendations** removed it — from Google's side, a negative that suppresses volume looks like a mistake | Confirm auto-apply is off in the **UI**; there is no API for it. [`06`](06-guardrails.md#auto-apply-recommendations--off-and-never-re-enabled) |
| A new campaign is buying obvious junk | New campaigns **do not inherit shared negative lists** | Attach the list. [`09`](09-negative-keywords.md#maintenance) |
| Settings changed and nobody on your side did it | Someone edited in the UI, an old agency still has access, or a Google automation acted | [`change_event` query](05-gaql-cookbook.md#change-history--who-touched-this-account) — `client_type` separates UI edits from API calls from Google's own changes |
| Conversions dropped to zero on one action | The tag broke; the API reports the action as `ENABLED` regardless | [Conversion action checks](05-gaql-cookbook.md#which-actions-actually-recorded-anything), then update the **trusted-data date** |

---

## The account is not serving

Not an API problem, and the API will not tell you. Check in this order:

1. **Ad policy** — `ad_group_ad.policy_summary.approval_status`. A disapproved ad in the only ad
   group stops the campaign dead.
2. **Budget** — `campaign_budget.amount_micros`, and whether the budget is
   [shared with another campaign](05-gaql-cookbook.md#shared-budget-collisions).
3. **Geo targeting** — a location set that excludes the actual audience.
4. **Ad schedule** — a schedule that leaves the campaign off during the hours that matter.
5. **Bidding** — a tCPA or tROAS set far too aggressively will simply stop buying. This is the
   [premature-target failure](08-strategy-playbook.md#do-not-set-targets-at-launch), and it looks
   exactly like a broken campaign.
6. **Billing** — `CUSTOMER_NOT_ENABLED`, or the account simply out of funds.

---

## Environment failures (Windows)

| Symptom | Cause | Fix |
| --- | --- | --- |
| `ModuleNotFoundError: google.ads` after a successful `pip install` | The agent ran a **different Python** than the one you installed into — Store shim, another venv, a stale 3.x | Pin the **full executable path** in the project `CLAUDE.md`, in caps, and use it in every command |
| `USER_PERMISSION_DENIED` on an account you definitely manage | `login_customer_id` still has dashes | Digits only: `1234567890`, not `123-456-7890` |
| `secrets.env` values not loading | `load_dotenv()` called from a different working directory | Load by absolute path, or resolve relative to the engine file |
| Accented characters mangled in output | Console encoding | Read and write files with `encoding="utf-8"` explicitly; do not rely on the system default |

---

## When you are genuinely stuck

1. **Run `core/doctor.py`** — against the MCC, then against the specific client. Whichever fails
   first is the layer.
2. **Reproduce with the simplest possible query.** `SELECT customer.id FROM customer` against the
   account in question. If that fails, it is auth or permission, not your query.
3. **Print `ex.request_id`.** It is the only identifier that means anything if you escalate to
   Google.
4. **Re-read the error's `field_path_elements`** before re-reading the message. The path is the
   information; the message is often a category.
5. **Do not retry a failed apply blind.** Go back to step 4 of the gate and simulate again. A retry
   that succeeds for a reason you do not understand is worse than the failure.
