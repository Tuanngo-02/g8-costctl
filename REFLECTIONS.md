# REFLECTIONS

## 1. `clean --apply` blast radius

If I accidentally ran `clean --tag Environment=dev --apply` in an AWS account shared with another team, I would want multiple safeguards in place before the command could delete anything. The most important safeguards are a dry-run by default, an explicit `--apply` flag, a printed deletion plan, and a second confirmation that includes the exact number of EC2 instances and EBS volumes affected.

For a production-style version, I would also require a narrower ownership tag such as `Owner`, `Team`, or `Application`, not just a broad environment tag. I would add IAM permissions that only allow termination for resources with approved tags, CloudTrail monitoring, and maybe an allowlist of account IDs or resource prefixes to reduce the blast radius.

## 2. AI assistance

AI assistance was useful for quickly translating the command docstrings and tests into boto3 implementation logic. The generated logic still needed active review because AWS APIs have different tagging behavior across services, especially S3 where `put_bucket_tagging` replaces the full tag set instead of merging automatically.

I actively checked the tests, verified the command behavior with `python -m pytest -v tests/`, and adjusted the implementation around safety behavior such as S3 refusing to delete non-empty buckets and `terminate` catching `ClientError` without crashing. I would not treat AI-generated AWS automation code as production-ready without tests, dry-run behavior, and least-privilege IAM controls.
