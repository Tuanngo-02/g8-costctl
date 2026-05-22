"""cost - show Cost Explorer totals for resources matching a tag."""
from collections import defaultdict
from datetime import date, timedelta

import boto3

from commands._common import parse_kv


def run(args):
    """Entry point called by costctl.py."""
    tag_key, tag_value = parse_kv(args.tag)
    end = date.today()
    start = end - timedelta(days=args.days)

    ce = boto3.client("ce")
    response = ce.get_cost_and_usage(
        TimePeriod={"Start": start.isoformat(), "End": end.isoformat()},
        Granularity="DAILY",
        Metrics=["UnblendedCost"],
        Filter={"Tags": {"Key": tag_key, "Values": [tag_value]}},
        GroupBy=[{"Type": "DIMENSION", "Key": "SERVICE"}],
    )

    totals = defaultdict(float)
    for day in response.get("ResultsByTime", []):
        for group in day.get("Groups", []):
            service = group.get("Keys", ["Unknown"])[0]
            amount = group.get("Metrics", {}).get("UnblendedCost", {}).get("Amount", "0")
            totals[service] += float(amount)

    print(
        f"Cost for {tag_key}={tag_value} over last {args.days} days "
        f"({start.isoformat()} -> {end.isoformat()}):"
    )
    print("-" * 60)

    total = 0.0
    for service, amount in sorted(totals.items(), key=lambda item: item[1], reverse=True):
        total += amount
        print(f"  {service:<46} ${amount:8.2f}")

    print("-" * 60)
    print(f"  {'TOTAL':<46} ${total:8.2f}")
