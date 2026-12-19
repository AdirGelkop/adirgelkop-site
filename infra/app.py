#!/usr/bin/env python3
"""CDK app for adirgelkop.com.

Context values (cdk.json, or -c key=value on the command line):
  domainName             apex domain, e.g. adirgelkop.com
  hostedZoneId           ID of the existing Route 53 public hosted zone (not a secret)
  githubRepo             owner/name of the repo allowed to deploy
  githubBranch           branch allowed to deploy
  githubSubPrefix        optional: OIDC sub claim prefix, for repos that use GitHub's immutable subjects
                         (gh api repos/<owner>/<repo>/actions/oidc/customization/sub -> sub_claim_prefix)
  budgetEmail            optional: creates a zero-spend budget that emails this address
  githubOidcProviderArn  optional: reuse an existing GitHub OIDC provider in the account
"""
import os

import aws_cdk as cdk

from site_stack import SiteStack

app = cdk.App()


def ctx(key: str, required: bool = True) -> str | None:
    value = app.node.try_get_context(key)
    if required and (not value or value == "FILL_ME"):
        raise SystemExit(f"Missing context value '{key}'. Set it in infra/cdk.json or pass -c {key}=...")
    return value


SiteStack(
    app,
    "AdirgelkopSite",
    domain_name=ctx("domainName"),
    hosted_zone_id=ctx("hostedZoneId"),
    github_repo=ctx("githubRepo"),
    github_branch=ctx("githubBranch"),
    github_sub_prefix=ctx("githubSubPrefix", required=False),
    budget_email=ctx("budgetEmail", required=False),
    github_oidc_provider_arn=ctx("githubOidcProviderArn", required=False),
    # CloudFront certificates and CLOUDFRONT-scope WAF must live in us-east-1.
    env=cdk.Environment(account=os.environ.get("CDK_DEFAULT_ACCOUNT"), region="us-east-1"),
    description="adirgelkop.com: private S3 + CloudFront (flat-rate Free plan) + Route 53 + GitHub OIDC deploy role",
)

cdk.Tags.of(app).add("project", "adirgelkop-site")
app.synth()
