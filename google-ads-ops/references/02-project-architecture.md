# 02 — Project architecture

The engine is the small part. It is roughly 130 lines and an afternoon of work, and this file
describes what those lines must do. What takes weeks is everything in
[`03-write-gate.md`](03-write-gate.md) and [`04-client-memory.md`](04-client-memory.md).

> **Version drift warning.** The Google Ads API ships a new version several times a year and
> retires old ones on a fixed schedule. Resource and field names in this skill are the ones that
> have been stable across many versions, but **verify against the version your installed library
> actually speaks** before assuming a field exists. The cheap check:
> `python -c "import google.ads.googleads; print(google.ads.googleads.VERSION)"`, then
> grep the installed package for the resource. Never invent a field name to make a script compile.

---

## Layout

```
project/
├── core/
│   ├── ads.py              engine: auth, read, gated write
│   ├── query.py            READ-only CLI
│   ├── accounts.py         lists every account under the MCC
│   ├── doctor.py           health-check
│   ├── geo.py              (example utility) city name → geo target constant ID
│   ├── keywords.py         (example utility) keyword ideas — Standard access only
│   └── mutations/          one WRITE operation per file
│       ├── campaign_status.py
│       ├── campaign_budget.py
│       ├── add_keywords.py
│       ├── attach_negative_list.py
│       ├── ad_schedule.py
│       └── ...
├── clients/
│   ├── _template/
│   │   ├── client.toml
│   │   └── CLAUDE.md
│   └── <client-slug>/
│       ├── client.toml
│       └── CLAUDE.md
├── secrets.env             gitignored
├── CLAUDE.md               project rules, including the approval protocol
└── .gitignore
```

**The rule that keeps this organised over time:** a new utility is born in `core/`, read-only, and
runs free. The day it needs to change something, **it changes address** — it moves to
`core/mutations/` and goes through the gate like everything else. The folder is the permission model.

---

## `core/ads.py` — the engine

Four responsibilities, and nothing else. Resist every temptation to put business logic here.

### 1. Load configuration from two places

| Value | Source |
| --- | --- |
| `client_id`, `client_secret`, `refresh_token` | the ADC JSON at `GOOGLE_ADS_CREDENTIALS_PATH` |
| `developer_token`, `login_customer_id` | `secrets.env` |

```python
import json, os, sys
from dotenv import load_dotenv
from google.ads.googleads.client import GoogleAdsClient

load_dotenv("secrets.env")

def _load_credentials() -> dict:
    path = os.environ.get("GOOGLE_ADS_CREDENTIALS_PATH")
    if not path or not os.path.isfile(path):
        sys.exit(f"[auth] credential file not found: {path!r}\n"
                 f"       regenerate it with the scoped gcloud command in CLAUDE.md")

    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)

    # Fail loudly and specifically. A wrong-but-valid JSON here is the single
    # most misdiagnosed failure in the project: the API answers with an
    # unrelated scope/permission error dozens of lines downstream.
    if data.get("type") != "authorized_user":
        sys.exit(f"[auth] credential is type {data.get('type')!r}, expected 'authorized_user'.\n"
                 f"       you are probably pointing at the client_secret.json you downloaded\n"
                 f"       from the console, not the file the gcloud command generated.")

    missing = [k for k in ("client_id", "client_secret", "refresh_token") if not data.get(k)]
    if missing:
        sys.exit(f"[auth] credential is missing {missing}.\n"
                 f"       this is what a scope-less 'gcloud auth application-default login'\n"
                 f"       leaves behind. rerun it WITH --scopes.")
    return data
```

Every exit path names **which layer failed and what to do about it**. That is the whole point; see
[`10-troubleshooting.md`](10-troubleshooting.md) for why.

### 2. Build the client

```python
def get_client() -> GoogleAdsClient:
    creds = _load_credentials()
    config = {
        "developer_token": _require_env("GOOGLE_ADS_DEVELOPER_TOKEN"),
        "client_id":       creds["client_id"],
        "client_secret":   creds["client_secret"],
        "refresh_token":   creds["refresh_token"],
        # login_customer_id is ALWAYS the MCC, for every client. Digits only.
        "login_customer_id": _require_env("GOOGLE_ADS_LOGIN_CUSTOMER_ID").replace("-", ""),
        "use_proto_plus": True,
    }
    return GoogleAdsClient.load_from_dict(config)
```

`login_customer_id` being the MCC on every call is what makes one credential serve every client.
Getting it wrong produces `USER_PERMISSION_DENIED`, which reads like a credential problem and is not.

### 3. Read

```python
def search(customer_id: str, query: str) -> list:
    client = get_client()
    service = client.get_service("GoogleAdsService")
    rows = []
    for batch in service.search_stream(customer_id=customer_id, query=query):
        rows.extend(batch.results)
    return rows
```

`search_stream` over `search` for anything that might return more than a page — it avoids manual
pagination entirely.

### 4. Write — always through one function

This is the gate in code form. Full protocol in [`03-write-gate.md`](03-write-gate.md).

```python
def write(customer_id: str, service_name: str, method_name: str,
          operations: list, apply: bool = False):
    """The only path to a mutate in this project.

    apply defaults to False. With False the request goes out with
    validate_only=True: Google fully validates it and changes nothing.
    """
    client = get_client()
    service = client.get_service(service_name)

    request = client.get_type(_request_type_for(method_name))
    request.customer_id = customer_id
    request.operations.extend(operations)
    request.validate_only = not apply
    # partial_failure is incompatible with validate_only, and it is the wrong
    # posture here anyway: one script does one thing, so a partial success is
    # a failure we want to see, not absorb.
    request.partial_failure = False

    mode = "APPLY — THIS CHANGES THE ACCOUNT" if apply else "SIMULATION — nothing will change"
    print(f"\n{'='*64}\n  MODE:    {mode}\n  ACCOUNT: {customer_id}\n"
          f"  OP:      {method_name} x{len(operations)}\n{'='*64}\n")

    try:
        response = getattr(service, method_name)(request=request)
    except GoogleAdsException as ex:
        _explain(ex)      # translated, with the failing field path
        raise SystemExit(1)

    if not apply:
        print("Validation passed. NOTHING WAS CHANGED. "
              "Re-run with --apply after approval.")
    return response
```

**Printing the mode and the account at the top of every run, every time**, is not decoration. It is
what makes an accidental `--apply` visible in the terminal before the operator scrolls past it.

### 5. Resolve a client alias to a customer ID

Every CLI in the project — read and write alike — accepts either a client slug or a raw customer
ID, with **the raw ID taking precedence** when both are given. One resolver, in the engine, so that
rule cannot drift between scripts.

```python
import tomllib   # tomli on Python < 3.11

def resolve_account(client: str | None = None, account: str | None = None) -> str:
    """Return a customer ID. A raw --account always wins over --client."""
    if account:
        return account.replace("-", "")
    if not client:
        sys.exit("[args] pass --client <slug> or --account <customer id>")

    path = Path("clients") / client / "client.toml"
    if not path.is_file():
        sys.exit(f"[client] no such client: {client!r} (looked in {path})")

    with open(path, "rb") as fh:
        cfg = tomllib.load(fh)
    return str(cfg["account"]["customer_id"]).replace("-", "")
```

The dash-stripping happens here and only here. A customer ID with dashes reaches the API as an
unrelated-looking `USER_PERMISSION_DENIED`.

### 6. Translate errors

```python
def _explain(ex: GoogleAdsException) -> None:
    print(f"\n[google ads] request {ex.request_id} failed:")
    for error in ex.failure.errors:
        code = error.error_code._pb.WhichOneof("error_code")   # which error family
        detail = getattr(error.error_code, code)
        field = ".".join(e.field_name for e in error.location.field_path_elements if e.field_name)
        print(f"  - {code}.{detail}")
        print(f"    field:   {field or '(request level)'}")
        print(f"    message: {error.message}")
```

The **field path** is the part worth extracting. `INVALID_ARGUMENT` on its own tells you nothing;
`INVALID_ARGUMENT` at `operations[0].update.campaign_budget` tells you exactly what to fix.

**Ask your agent:**

> "Write the project engine. It loads client ID, client secret and refresh token from the credential
> file, and the developer token and MCC ID from the secrets file. If the credential file is not of
> the expected type or a field is missing, exit with a clear message instead of continuing."

---

## `core/query.py` — the read CLI

Takes GAQL as a text argument, targets a client by alias or a customer ID directly, prints rows.
Nothing else.

```
python core/query.py --client acme "SELECT campaign.id, campaign.name, metrics.cost_micros FROM campaign WHERE segments.date DURING LAST_30_DAYS"
python core/query.py --account 1234567890 "SELECT ..."
```

Requirements:

- Accepts **client alias** or **direct customer ID**, with the **ID taking precedence** when both
  are given.
- Prints rows readably. Add `--csv` / `--json` when you need to pipe.
- **Has no write path, not even by accident.** It does not import `write`. This is enforceable and
  worth enforcing: a grep for `write(` in `core/query.py` returning nothing is a real guarantee.

Isolating this is why you can safely spend weeks in read-only mode letting the agent ransack the
account — cross search terms against cost, find near-duplicate campaigns, check whether each
conversion action actually recorded anything — with zero risk of touching something.

**Ask your agent:**

> "Write the read CLI. It takes the query as a text argument and accepts a client alias or a direct
> account ID, with the ID taking precedence. It prints rows readably. It has no write path, not
> even by accident."

---

## `core/accounts.py` — the account lister

Discovering and verifying client customer IDs. Runs against the **MCC** as the customer ID.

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

- `customer_client.level = 0` is the MCC itself; `1` is a direct child.
- `customer_client.manager = true` marks a sub-MCC, which will have children of its own.
- If an account you expect is missing here, the link is wrong — you were probably invited as an
  individual user rather than through the MCC. Go back to
  [step 1](01-access-setup.md#step-1--one-mcc-with-every-account-linked-under-it).

`CustomerService.ListAccessibleCustomers` is the alternative, but it answers a different question:
it returns accounts *your login* can reach, not the MCC's tree. For verifying a hierarchy, use the
GAQL above.

---

## `core/mutations/` — one operation per file

The temptation to build one script that does everything, with twenty parameters, is strong and
wrong. **A small script has a small blast radius:** when the simulation shows something strange,
the universe of possible causes fits in fifty lines.

A working set looks like this — each of these is its own file:

| Script | Does exactly |
| --- | --- |
| `campaign_status.py` | pause / enable one campaign |
| `campaign_budget.py` | change one campaign's daily budget |
| `add_keywords.py` | add keywords to one ad group |
| `pause_keywords.py` | pause specific keyword criteria |
| `add_negative_keywords.py` | add campaign-level or ad-group-level negatives |
| `attach_negative_list.py` | attach a shared negative list to a campaign |
| `ad_schedule.py` | set ad scheduling on a campaign |
| `create_rsa.py` | create one responsive search ad |
| `bidding_strategy.py` | change bidding strategy / target on one campaign |
| `location_targeting.py` | set geo targets on a campaign |
| `asset_automation.py` | opt a campaign out of automated asset/text generation |

The template every one of them follows is at
[`../assets/mutation-script.template.py`](../assets/mutation-script.template.py). Ask for the
template once; every later script inherits it.

**Ask your agent:**

> "Write the first write script, the one that pauses and re-enables a campaign, and treat it as the
> template for the rest. It accepts a client alias or an account ID, the campaign ID and the status.
> It builds the operation and calls the engine's write function, which already defaults to
> simulation. From here on, every new write script follows exactly this format."

---

## Growing the system: new utilities

Everything past the base is born the same way — you hit a wall during a read, describe the utility
in one sentence, and it becomes another file in `core/`. Two real examples, both read-only:

### `core/geo.py` — city name → geo target constant ID

Targeting dozens of cities means Google will not accept city names; it wants the internal location
ID for each. The utility reads a file of `City, State` lines and returns the canonical ID for each,
**flagging ambiguous matches for manual review** rather than guessing. Backed by
`GeoTargetConstantService.SuggestGeoTargetConstants`. Five minutes of conversation, and you never
hunt for a city ID again.

### `core/keywords.py` — keyword research without the Keyword Planner UI

Search volume, competition and CPC range over a list of terms.
`KeywordPlanIdeaService.GenerateKeywordIdeas` takes seeds and returns ideas with growth trend, ready
for the agent to cross against what the account already buys. **Requires Standard developer-token
access** — on Basic, the planning service does not answer.

Note what both have in common: **neither writes anything**, so neither passes the gate.

**Ask your agent:**

> "I need [what you want to find out] and I could not get it out of a normal query. Write a
> read-only utility in `core/` that does it, in the same pattern as the others: it accepts a client
> alias or an account ID, and it changes nothing in the account."

---

## Project `CLAUDE.md`

The project context file is loaded on every session and carries the rules the agent must not have
to re-derive. Template: [`../assets/project-CLAUDE.md.template`](../assets/project-CLAUDE.md.template).
It must contain, at minimum:

1. **The pinned full path to the Python executable**, in caps.
2. **The approval protocol** — the nine steps, verbatim.
3. **The correct scoped `gcloud` regeneration command**, in caps, with the warning never to run the
   scope-less version.
4. **The update-mask rule** — see [`03-write-gate.md`](03-write-gate.md#the-field-mask-trap).
5. **The confirm-by-read rule** — the API's success response is not proof.
6. **Where secrets live and that they are never committed, logged or pasted.**
7. **The branch-and-commit-per-change rule.**
