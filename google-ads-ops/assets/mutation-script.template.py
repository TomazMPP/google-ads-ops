#!/usr/bin/env python
"""core/mutations/campaign_status.py — pause or enable ONE campaign.

This file is the template every write script in core/mutations/ follows. Copy it,
change the four sections marked ``# >>> CHANGE``, and change nothing else. The
uniformity is the point: when a simulation looks wrong, you want the universe of
possible causes to fit in fifty lines you have already read.

    SIMULATE (default — changes nothing):
        python core/mutations/campaign_status.py --client acme \
            --campaign 2100000002 --status PAUSED

    APPLY (only after a human approved the simulation above):
        python core/mutations/campaign_status.py --client acme \
            --campaign 2100000002 --status PAUSED --apply

Rules this file exists to enforce, in order of how expensive they are to break:

1. ``--apply`` is opt-in. Without it the request goes to Google with
   ``validate_only=True``: fully validated, nothing changed.
2. One script, one operation. No "and also" flags.
3. Update-mask paths are declared EXPLICITLY. The usual
   ``field_mask(None, obj)`` idiom diffs against protobuf defaults, so turning a
   boolean off, clearing a string or zeroing a number silently drops out of the
   mask -- the mutate succeeds and the field never moves.
4. After an apply, the same field is READ BACK and printed. The API's success
   response is not proof.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Run from the project root, or from anywhere: put the root on sys.path so
# `core` imports resolve the same way in both cases.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from core.ads import get_client, resolve_account, search, write  # noqa: E402


# >>> CHANGE 1 — which service, which method, which request field
SERVICE = "CampaignService"
METHOD = "mutate_campaigns"

# >>> CHANGE 2 — the read that proves the change landed.
#     Query the SAME field the mutation writes. Anything else is theatre.
CONFIRM_QUERY = """
    SELECT campaign.id, campaign.name, campaign.status
    FROM campaign
    WHERE campaign.id = {campaign_id}
"""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])

    # Standard on every script in the project: alias or raw ID, ID wins.
    parser.add_argument("--client", help="client slug under clients/")
    parser.add_argument("--account", help="customer ID, digits only. Overrides --client.")

    # >>> CHANGE 3 — the arguments this one operation needs. Keep it minimal.
    parser.add_argument("--campaign", required=True, help="campaign ID (never the name)")
    parser.add_argument("--status", required=True, choices=["ENABLED", "PAUSED"])

    parser.add_argument(
        "--apply",
        action="store_true",
        help="actually change the account. Only after a human approved the simulation.",
    )
    return parser.parse_args()


def build_operations(client, customer_id: str, args: argparse.Namespace) -> list:
    """>>> CHANGE 4 — build the operation(s). Everything else stays as it is."""
    campaign_service = client.get_service("CampaignService")

    operation = client.get_type("CampaignOperation")
    campaign = operation.update
    campaign.resource_name = campaign_service.campaign_path(customer_id, args.campaign)
    campaign.status = client.enums.CampaignStatusEnum[args.status]

    # Explicit, always -- not only when the value happens to be a default.
    # Paths are relative to the resource: "status", not "campaign.status".
    operation.update_mask.paths.append("status")

    return [operation]


def confirm(customer_id: str, args: argparse.Namespace) -> None:
    """Read the field back and print it. This is step 7 of the gate."""
    print("\n--- confirmation read -------------------------------------------")
    rows = search(customer_id, CONFIRM_QUERY.format(campaign_id=args.campaign))
    if not rows:
        print("  !! the campaign did not come back from the account. "
              "Verify the ID and the customer ID before doing anything else.")
        return
    for row in rows:
        print(f"  campaign {row.campaign.id} · {row.campaign.name} · "
              f"status = {row.campaign.status.name}")
    print("  Compare this against what was requested. If it does not match, the")
    print("  change did NOT happen -- regardless of what the mutate returned.")
    print("-----------------------------------------------------------------\n")


def main() -> None:
    args = parse_args()
    customer_id = resolve_account(args.client, args.account)
    client = get_client()

    operations = build_operations(client, customer_id, args)

    # write() prints the mode and the target account before doing anything, and
    # sends validate_only=True unless apply is True.
    write(customer_id, SERVICE, METHOD, operations, apply=args.apply)

    if args.apply:
        confirm(customer_id, args)
        print("Applied. Now commit: title = client + change, body = reason, the")
        print("confirmation read above, and who approved it.")
    else:
        print("Simulation only. Show the operator what changes and what the")
        print("validation returned, get an explicit approval, THEN re-run with --apply.")


if __name__ == "__main__":
    main()
