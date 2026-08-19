# 01 — Access setup: MCC, developer token, OAuth

This is where most attempts die. Nothing here is clever; it is pure bureaucracy, and it is
mandatory. Budget days-to-weeks of *waiting*, not of work.

Work through it in order. Each step ends with a concrete deliverable and a note on how it breaks —
because in almost every case the error message points at the wrong layer.

---

## Prerequisites on the machine

You do not need to know how to program. You need four things present, and an agent can install
three of them for you.

| # | Thing | Note |
| --- | --- | --- |
| 1 | **Python 3.9+** | Write down the **full path to the executable** and pin it in the project `CLAUDE.md`. On Windows an agent will otherwise pick the wrong Python — the Store shim, a stale 3.8, a venv from another project — roughly every other session. |
| 2 | **`google-ads`** (official Python client) | `pip install google-ads` |
| 3 | **`python-dotenv`** | `pip install python-dotenv` — loads `secrets.env` |
| 4 | **`gcloud` CLI** | Only needed to mint the refresh token in step 3. [cloud.google.com/sdk](https://cloud.google.com/sdk/docs/install) |
| 5 | **Git** | Not optional. This is the audit log. See [`03-write-gate.md`](03-write-gate.md#step-9--branch-and-commit-per-change). |
| 6 | **A terminal agent** with permission to run commands in the project folder | Claude Code, Codex, whichever. What matters is that it runs in your terminal and auto-loads a project context file (`CLAUDE.md`, `AGENTS.md` — the name varies, the function does not). |

> **Pin the Python path.** In the project `CLAUDE.md`, in caps:
> `ALWAYS USE C:\Users\<you>\AppData\Local\Programs\Python\Python312\python.exe — NEVER bare "python".`

---

## Step 1 — One MCC, with every account linked under it

Every account you intend to operate must sit under a single **manager account (MCC)**. This is not
an architectural preference. It is what makes **one credential serve every client**, with only the
customer ID changing between them.

**The MCC cannot be created from inside an ads account**, which is why people cannot find it. The
path is:

> **[business.google.com/br/ad-tools/manage-accounts](https://business.google.com/br/ad-tools/manage-accounts)**

That is where you create your MCC or open the one you already have, and where you send the link
invitation to each client account.

If you already manage client accounts you probably already have an MCC. **If your access to an
account came from an individual user invitation rather than from your MCC, redo the link before
continuing.**

- **Deliverable:** your MCC ID (`123-456-7890`, stored without dashes) and the list of child accounts.
- **Where it breaks:** an account reached by individual invitation returns
  `USER_PERMISSION_DENIED`, and you will spend two hours convinced the credential is wrong.

**Ask your agent:**

> "Write a script that lists every account under my MCC, showing ID, name, currency, status and
> whether it is a manager account. It is going to be how I discover and verify client account IDs."

It cannot run until step 3, when authentication exists. Write it now, run it later. Implementation
notes are in [`02-project-architecture.md`](02-project-architecture.md#coreaccountspy).

---

## Step 2 — The developer token, and the patience it demands

Without an approved developer token none of this exists. **The token does not live in an ads
account — it exists only inside the MCC.** Looking for it in the client account is the first dead
end of the journey.

**Path**, with the MCC open: left sidebar → the **Adm.** (Admin) gear icon → **Central de API**
(API Center). That opens a screen titled *Acesso à API* / *API access* carrying the two things that
matter: the **developer token**, revealed by clicking **Ver token** / *View token*, and your
**access level**.

### The three access levels

| Level | What it does | Verdict |
| --- | --- | --- |
| **Test** (`Acesso de teste`) | Works only against test accounts, never a real one | Useless for anything in this skill |
| **Basic** (`Acesso básico`) | Operates real accounts; ceiling around **15,000 operations/day** | Enough for one or two accounts |
| **Standard** (`Acesso padrão`) | Real operation, many accounts, no practical ceiling | What you actually want |

Some services are gated by level, not just quota — notably `KeywordPlanIdeaService` (keyword
research), which does not answer on Basic access. Plan around that; see
[`05-gaql-cookbook.md`](05-gaql-cookbook.md#keyword-planner-standard-access-only).

### Getting to Standard

You fill the upgrade request form right there in the API Center. The form itself is short. What
decides the outcome is the **design document** it asks for: a written description of the tool.
**Write it in English** and cover these nine sections.

| # | Section | What to put in it |
| --- | --- | --- |
| 1 | **Company and contact** | Legal name, website, country, MCC ID, contact email, and requester type (e.g. independent developer, internal-use tool) |
| 2 | **Tool overview** | What it does, in two sentences. Say explicitly: internal, command-line, **not sold, not resold, not white-labelled**, no public interface |
| 3 | **Who uses it** | Internal operators only. The advertisers whose accounts you manage have **no access** to the tool — you operate on their behalf, through the MCC |
| 4 | **Architecture** | Shared engine; OAuth + developer token; login customer ID is **always the MCC**; only the customer ID varies per client |
| 5 | **API services and resources used** | Name them: `GoogleAdsService.SearchStream` for reporting, `CustomerService` for account listing, `CampaignService` / `CampaignBudgetService` for writes. **And state what you do not use** |
| 6 | **Write safety — the human approval gate** | The section that does the work. Every write runs first in validate-only mode; the result goes to a human; the change is applied only after explicit approval. Nothing automatic, nothing bulk, nothing unattended. And that this is the **engine's default behaviour, not an option** |
| 7 | **Data handling** | The tool does not collect or store end-user personal data. It reads campaign configuration and aggregated metrics for reporting and management. Credentials stay local, never in version control, handled as passwords |
| 8 | **Scale and level requested** | How many accounts, low or high volume, and which level you are asking for |
| 9 | **Interface examples** | Three or four representative commands, **including a write that shows the validation step before the apply step** |

A ready-to-fill template is at [`../assets/design-document-template.md`](../assets/design-document-template.md).

**Ask your agent:**

> "Write the design document for the developer token request, in English, with the nine sections
> above. It is an internal command-line tool, read and write, on my own and client accounts under a
> single MCC, operated by a single user, with no public interface and no distribution to third
> parties. Weight the write-safety section heavily: every operation runs first in validate-only mode
> and is applied only after explicit human approval, and that is the engine's default behaviour.
> Use these details: [your details]."

- **Deliverable:** the token, copied, and the access level you hold today.
- **Timeline, honestly:** days to weeks, and it can be denied. **Build everything while you wait** —
  when the token levels up, your system is already finished.
- **Where it breaks:** you build the whole thing, run the first command, and get
  `DEVELOPER_TOKEN_NOT_APPROVED`. Nothing in the code is wrong. It is just waiting.

---

## Step 3 — OAuth, and the one command that destroys everything

The token from step 2 says *which tool* is talking to Google. It does not say *who* is talking:
you, with the permissions you hold on those accounts. That is OAuth, and it does not come from
Google Ads. It comes from the **Google Cloud Console** ([console.cloud.google.com](https://console.cloud.google.com)),
in four UI steps.

### 3.1 Create a project

Any name. It is just a container.

### 3.2 Enable the Google Ads API

*APIs & Services* → **Library** → search **Google Ads API** → **Enable**.

Skip this and everything downstream returns "API not enabled" — a message that arrives long after
you have forgotten this screen existed.

### 3.3 Configure the OAuth consent screen

User type **External**, with your own email added as a **test user**.

**And the part nobody warns you about: publish the app to "In production."** Left in testing mode,
**your refresh token expires every 7 days** and you will redo this entire step weekly without
understanding why.

### 3.4 Create the credential

*Credentials* → **Create credentials** → **OAuth client ID**. Application type: **Desktop app**.

The choice is not arbitrary. The list offers Web application, Android, iOS, Desktop app and others.
You want Desktop because the tool runs on your machine, in your terminal. It has no website, no
redirect URI to register, no domain to verify. **Pick Web application and Google will demand
redirect URLs you do not have**, and you will stall there.

On save you get the client ID, the client secret, and a **download JSON** button. Download it.

> **That file is a password.** Store it somewhere safe **outside the project folder**. `.gitignore`
> protects you from git's carelessness. It does not protect you from your own — from dropping the
> file into the repo in the first place.

### 3.5 Mint the refresh token — and the trap

The refresh token is what keeps access alive without logging in again. It comes from one command.
And this is where the single most expensive mistake in the whole project lives.

The **correct** command declares the scopes and points at the JSON you just downloaded:

```powershell
gcloud auth application-default login --client-id-file="C:\PATH\TO\YOUR\client_secret.json" --scopes="https://www.googleapis.com/auth/adwords,https://www.googleapis.com/auth/cloud-platform"
```

**Note the quotes around the scope list.** On Windows PowerShell, without them the comma makes the
shell split the argument in two, `gcloud` receives only the first scope, and it returns an error
saying you are missing exactly the scope you just passed. The message makes no sense on first
reading. The cause is punctuation.

The command opens a browser and asks two things:

1. **Which Google account** — this is what defines the token's permissions, so pick the one with
   access to the MCC, **not your personal account**.
2. **Authorization** — and it is worth reading before clicking. Google states, in plain words, that
   you are granting permission to **see, edit, create and delete your Google Ads data and
   accounts**, plus **see, edit, configure and delete your Google Cloud data**.

That is not read access. It is total access, and it has to be: **the API offers no middle ground.**
The brake is not on that screen. The brake is the gate in
[`03-write-gate.md`](03-write-gate.md), and that is precisely why it is not optional.

### The command that quietly breaks everything

```powershell
# NEVER RUN THIS — the version in almost every tutorial
gcloud auth application-default login
```

Without the `--scopes` part it **overwrites your credential file with a token that has no
`adwords` scope**. It does not error. It returns a perfectly valid token. And everything stops
working, with a message about insufficient scope that never mentions the command you just ran.

> Put the correct command **in caps in the project `CLAUDE.md`**, with a warning never to run the
> scope-less version. You will need it again in six months, and you will have forgotten.

### The two JSON files, and the next mistake in the queue

| File | Contains | Identifies | Where |
| --- | --- | --- | --- |
| **Downloaded from the console** | `client_id`, `client_secret` | the **application** | wherever you saved it |
| **Generated by the command** | `client_id`, `client_secret`, `refresh_token`, `"type": "authorized_user"` | **you** | Windows: `%APPDATA%\gcloud\application_default_credentials.json`<br>macOS/Linux: `~/.config/gcloud/application_default_credentials.json` |

**The engine reads the second one.** Its full path is what goes into `secrets.env`.

---

## Step 3.6 — `secrets.env`, and what is deliberately not in it

At the end of this step the secrets file at the project root has **three lines**:

```dotenv
GOOGLE_ADS_DEVELOPER_TOKEN=your_developer_token_here
GOOGLE_ADS_LOGIN_CUSTOMER_ID=1234567890
GOOGLE_ADS_CREDENTIALS_PATH=C:\Users\<you>\AppData\Roaming\gcloud\application_default_credentials.json
```

- `LOGIN_CUSTOMER_ID` is the **MCC**, digits only, no dashes. It stays the same for every client.
- The **client ID, client secret and refresh token are never copied anywhere.** The engine opens
  the credential file and reads them from there, every time. One less secret circulating in
  plaintext.

Template: [`../assets/secrets.env.template`](../assets/secrets.env.template).

- **Deliverable:** a working credential with the right scope, and a filled secrets file.
- **Where it breaks:** exactly where this section says, and you will be certain it is something else.

**Ask your agent:**

> "Write the project engine. It loads client ID, client secret and refresh token from the credential
> file, and the developer token and MCC ID from the secrets file. If the credential file is not of
> the expected type or a field is missing, exit with a clear message instead of continuing. Then
> write into the project context file, prominently, the correct credential-regeneration command with
> the scopes declared, and a warning never to run the scope-less version."

---

## Step 4 — A health-check before anything else

A small script asking three questions: does the credential exist and is it the right type, are the
token and MCC ID in place, and does a trivial query succeed.

It looks superfluous. It is not. When something breaks there are **four candidate layers** —
credential, scope, developer token, account permission — and the error the API returns rarely
points at the right one. The health-check isolates the layer in five seconds, before you start
debugging the wrong one.

What it checks, in order (stop at the first failure — later checks depend on earlier ones):

| Layer | Check | Typical failure |
| --- | --- | --- |
| 1. Credential file | Exists, parses, `"type" == "authorized_user"`, has `client_id` + `client_secret` + `refresh_token` | Wrong file (the downloaded one, not the generated one), or `gcloud` overwrote it |
| 2. Secrets | `GOOGLE_ADS_DEVELOPER_TOKEN` and `GOOGLE_ADS_LOGIN_CUSTOMER_ID` present; login ID is 10 digits, no dashes | Dashes left in the MCC ID |
| 3. Scope | Token carries `https://www.googleapis.com/auth/adwords` | The scope-less `gcloud` command |
| 4. Developer token | A trivial query against the MCC returns without `DEVELOPER_TOKEN_NOT_APPROVED` | Still waiting on approval, or the token was copied from the wrong MCC |
| 5. Account access (optional, when given a client alias) | A trivial query against that client's customer ID | Account linked by individual invitation rather than through the MCC |

**Ask your agent:**

> "Write a health-check that validates the credential file, validates the secrets variables, and
> runs a trivial query. It optionally takes a client alias, and in that case also tests that
> account. It never writes anything. At the end, print a summary saying which layer passed and
> which failed."

- **Deliverable:** you know whether the problem is yours or the account's.

Symptom-to-cause table: [`10-troubleshooting.md`](10-troubleshooting.md).

---

## Checkpoint before moving on

You are ready for [`02-project-architecture.md`](02-project-architecture.md) when all five are true:

- [ ] `core/accounts.py` lists your child accounts and the IDs match what you expect.
- [ ] `core/doctor.py` passes every layer.
- [ ] `secrets.env` is gitignored and `git status` proves it.
- [ ] The correct `gcloud` command is written in caps in the project `CLAUDE.md`.
- [ ] The downloaded `client_secret.json` lives **outside** the repo folder.
