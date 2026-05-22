"""tag - add or update tags on one resource."""
import boto3
from botocore.exceptions import ClientError

from commands._common import parse_kv


def _to_tags(set_args):
    """Convert ['k=v'] arguments to boto3 tag dicts."""
    tags = []
    for item in set_args:
        key, value = parse_kv(item)
        tags.append({"Key": key, "Value": value})
    return tags


def _tag_ec2(rid, tags):
    boto3.client("ec2").create_tags(Resources=[rid], Tags=tags)


def _tag_rds(rid, tags):
    rds = boto3.client("rds")
    db = rds.describe_db_instances(DBInstanceIdentifier=rid)["DBInstances"][0]
    rds.add_tags_to_resource(ResourceName=db["DBInstanceArn"], Tags=tags)


def _tag_s3(rid, tags):
    s3 = boto3.client("s3")
    try:
        existing = s3.get_bucket_tagging(Bucket=rid).get("TagSet", [])
    except ClientError as exc:
        code = exc.response.get("Error", {}).get("Code")
        if code not in ("NoSuchTagSet", "NoSuchTagSetError", "NoSuchBucketTagging"):
            raise
        existing = []

    merged = {tag["Key"]: tag.get("Value", "") for tag in existing}
    merged.update({tag["Key"]: tag.get("Value", "") for tag in tags})
    s3.put_bucket_tagging(
        Bucket=rid,
        Tagging={"TagSet": [{"Key": key, "Value": value} for key, value in merged.items()]},
    )


def _tag_volume(rid, tags):
    boto3.client("ec2").create_tags(Resources=[rid], Tags=tags)


DISPATCH = {
    "ec2": _tag_ec2,
    "rds": _tag_rds,
    "s3": _tag_s3,
    "volume": _tag_volume,
}


def run(args):
    """Entry point called by costctl.py."""
    tags = _to_tags(args.set)
    DISPATCH[args.type](args.id, tags)
    tag_text = ", ".join(f"{tag['Key']}={tag['Value']}" for tag in tags)
    print(f"Applied {len(tags)} tag(s) to {args.type} {args.id}: {tag_text}")
