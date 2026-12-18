#!/usr/bin/env python3
"""Add a family member to the allowlist, so their calls ring straight through.

    python3 scripts/add_contact.py "+91 98765 43210" Rahul

Run it where AWS credentials are set up, such as AWS CloudShell.
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

from pehredaar.phones import normalise  # noqa: E402
from pehredaar.store import CallStore  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("phone", help="their number; Indian numbers can leave out +91")
    parser.add_argument("name", help="the name Maa hears, e.g. Rahul")
    parser.add_argument("--stack", default="pehredaar")
    parser.add_argument("--region", default="us-east-1")
    args = parser.parse_args()

    phone = normalise(args.phone)
    if len(phone) < 8:
        sys.exit(f"{args.phone!r} doesn't look like a phone number.")

    import boto3

    stack = boto3.client("cloudformation", region_name=args.region).describe_stacks(StackName=args.stack)
    outputs = {o["OutputKey"]: o["OutputValue"] for o in stack["Stacks"][0]["Outputs"]}
    store = CallStore(contacts_table=outputs["ContactsTableName"],
                      dynamodb=boto3.resource("dynamodb", region_name=args.region))
    store.add_family(phone, args.name)
    print(f"Added {args.name} ({phone}). Their calls now ring straight through.")


if __name__ == "__main__":
    main()
