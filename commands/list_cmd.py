"""list - list AWS resources by type, filter by tag / missing-tag."""
import boto3
from botocore.exceptions import ClientError

from commands._common import parse_kv, tags_to_dict, tags_match


def _list_ec2(want, missing):
    """Return EC2 instances matching tag filters."""
    ec2 = boto3.client("ec2")
    rows = []
    for page in ec2.get_paginator("describe_instances").paginate():
        for reservation in page.get("Reservations", []):
            for instance in reservation.get("Instances", []):
                tags = tags_to_dict(instance.get("Tags"))
                if tags_match(tags, want, missing):
                    rows.append((
                        instance["InstanceId"],
                        instance.get("InstanceType", ""),
                        instance.get("State", {}).get("Name", ""),
                        tags,
                    ))
    return rows


def _list_rds(want, missing):
    """Return RDS DB instances matching tag filters."""
    rds = boto3.client("rds")
    rows = []
    for db in rds.describe_db_instances().get("DBInstances", []):
        tag_list = rds.list_tags_for_resource(
            ResourceName=db["DBInstanceArn"],
        ).get("TagList", [])
        tags = tags_to_dict(tag_list)
        if tags_match(tags, want, missing):
            rows.append((
                db["DBInstanceIdentifier"],
                db.get("DBInstanceClass", ""),
                db.get("DBInstanceStatus", ""),
                tags,
            ))
    return rows


def _list_s3(want, missing):
    """Return S3 buckets matching tag filters."""
    s3 = boto3.client("s3")
    rows = []
    for bucket in s3.list_buckets().get("Buckets", []):
        name = bucket["Name"]
        try:
            tag_set = s3.get_bucket_tagging(Bucket=name).get("TagSet", [])
        except ClientError:
            tag_set = []
        tags = tags_to_dict(tag_set)
        if tags_match(tags, want, missing):
            rows.append((name, "bucket", "active", tags))
    return rows


def _list_volume(want, missing):
    """Return EBS volumes matching tag filters."""
    ec2 = boto3.client("ec2")
    rows = []
    for page in ec2.get_paginator("describe_volumes").paginate():
        for volume in page.get("Volumes", []):
            tags = tags_to_dict(volume.get("Tags"))
            if tags_match(tags, want, missing):
                rows.append((
                    volume["VolumeId"],
                    f"{volume.get('VolumeType', '')}-{volume.get('Size', 0)}GB",
                    volume.get("State", ""),
                    tags,
                ))
    return rows


DISPATCH = {
    "ec2": _list_ec2,
    "rds": _list_rds,
    "s3": _list_s3,
    "volume": _list_volume,
}


def run(args):
    """Entry point called by costctl.py."""
    want = [parse_kv(tag) for tag in args.tag]
    missing = args.missing_tag
    rows = DISPATCH[args.type](want, missing)

    filters = [f"{k}={v}" for k, v in want] + [f"missing:{k}" for k in missing]
    label = " ".join(filters) if filters else "all"
    print(f"{args.type.upper()} {label} - {len(rows)} found:")
    print("-" * 78)
    for rid, kind, state, tags in rows:
        tag_text = ", ".join(f"{k}={v}" for k, v in sorted(tags.items())) or "-"
        print(f"  {rid:<28} {kind:<16} {state:<14} {tag_text}")
