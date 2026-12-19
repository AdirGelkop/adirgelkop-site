"""Infrastructure for adirgelkop.com.

Visitor -> Route 53 (ALIAS) -> CloudFront (Free flat-rate plan, WAF, ACM cert)
        -> Origin Access Control -> private S3 bucket.
GitHub Actions deploys site/ through an OIDC role (no stored AWS keys).
"""
from aws_cdk import (
    CfnOutput,
    Duration,
    RemovalPolicy,
    Stack,
    aws_budgets as budgets,
    aws_certificatemanager as acm,
    aws_cloudfront as cloudfront,
    aws_cloudfront_origins as origins,
    aws_iam as iam,
    aws_pricingplanmanager as ppm,
    aws_route53 as route53,
    aws_route53_targets as targets,
    aws_s3 as s3,
    aws_wafv2 as wafv2,
)
from constructs import Construct

GITHUB_OIDC_URL = "https://token.actions.githubusercontent.com"


class SiteStack(Stack):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        domain_name: str,
        hosted_zone_id: str,
        github_repo: str,
        github_branch: str,
        github_sub_prefix: str | None = None,
        budget_email: str | None = None,
        github_oidc_provider_arn: str | None = None,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)
        www_name = f"www.{domain_name}"
        # GitHub's OIDC "sub" claim starts with repo:<owner>/<repo>, or with
        # repo:<owner>@<owner_id>/<repo>@<repo_id> when the repo uses immutable subjects.
        sub_prefix = github_sub_prefix or f"repo:{github_repo}"

        # DNS: reuse the existing zone so the nameservers at GoDaddy stay the same.
        zone = route53.PublicHostedZone.from_public_hosted_zone_attributes(
            self, "Zone", hosted_zone_id=hosted_zone_id, zone_name=domain_name
        )

        # Content bucket: private, only CloudFront can read it.
        bucket = s3.Bucket(
            self,
            "SiteBucket",
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            object_ownership=s3.ObjectOwnership.BUCKET_OWNER_ENFORCED,
            encryption=s3.BucketEncryption.S3_MANAGED,
            enforce_ssl=True,
            removal_policy=RemovalPolicy.RETAIN,
        )

        certificate = acm.Certificate(
            self,
            "Certificate",
            domain_name=domain_name,
            subject_alternative_names=[www_name],
            validation=acm.CertificateValidation.from_dns(zone),
        )

        # A web ACL is required by CloudFront flat-rate plans. The Free plan allows 5 rules.
        def managed_rule(name: str, priority: int) -> wafv2.CfnWebACL.RuleProperty:
            return wafv2.CfnWebACL.RuleProperty(
                name=name,
                priority=priority,
                statement=wafv2.CfnWebACL.StatementProperty(
                    managed_rule_group_statement=wafv2.CfnWebACL.ManagedRuleGroupStatementProperty(
                        vendor_name="AWS", name=name
                    )
                ),
                override_action=wafv2.CfnWebACL.OverrideActionProperty(none={}),
                visibility_config=wafv2.CfnWebACL.VisibilityConfigProperty(
                    cloud_watch_metrics_enabled=True, metric_name=name, sampled_requests_enabled=True
                ),
            )

        web_acl = wafv2.CfnWebACL(
            self,
            "WebAcl",
            scope="CLOUDFRONT",
            default_action=wafv2.CfnWebACL.DefaultActionProperty(allow={}),
            visibility_config=wafv2.CfnWebACL.VisibilityConfigProperty(
                cloud_watch_metrics_enabled=True, metric_name="adirgelkop-site", sampled_requests_enabled=True
            ),
            rules=[
                managed_rule("AWSManagedRulesAmazonIpReputationList", 0),
                managed_rule("AWSManagedRulesCommonRuleSet", 1),
            ],
        )

        distribution = cloudfront.Distribution(
            self,
            "Distribution",
            comment=domain_name,
            domain_names=[domain_name, www_name],
            certificate=certificate,
            default_root_object="index.html",
            http_version=cloudfront.HttpVersion.HTTP2_AND_3,
            minimum_protocol_version=cloudfront.SecurityPolicyProtocol.TLS_V1_2_2021,
            web_acl_id=web_acl.attr_arn,
            default_behavior=cloudfront.BehaviorOptions(
                origin=origins.S3BucketOrigin.with_origin_access_control(bucket),
                viewer_protocol_policy=cloudfront.ViewerProtocolPolicy.REDIRECT_TO_HTTPS,
                cache_policy=cloudfront.CachePolicy.CACHING_OPTIMIZED,
                compress=True,
            ),
            # Unknown paths: S3 with OAC answers 403. Serve the home page with a real 404 status.
            error_responses=[
                cloudfront.ErrorResponse(
                    http_status=403, response_http_status=404, response_page_path="/index.html", ttl=Duration.minutes(5)
                )
            ],
        )

        for record_name in (domain_name, www_name):
            target = route53.RecordTarget.from_alias(targets.CloudFrontTarget(distribution))
            # ALIAS (not CNAME) keeps DNS queries unlimited under the Free plan.
            route53.ARecord(self, f"A-{record_name}", zone=zone, record_name=record_name, target=target)
            route53.AaaaRecord(self, f"AAAA-{record_name}", zone=zone, record_name=record_name, target=target)

        # Flat-rate Free plan: covers the distribution, WAF, and the attached hosted zone at $0.
        ppm.CfnSubscription(
            self,
            "FreePlan",
            plan_family="CloudFront",
            plan_tier="FREE",
            resource_arns=[distribution.distribution_arn, web_acl.attr_arn, zone.hosted_zone_arn],
        )

        # GitHub Actions deploy role: short-lived OIDC credentials, only for this repo and branch.
        if github_oidc_provider_arn:
            provider = iam.OidcProviderNative.from_oidc_provider_arn(self, "GitHubOidc", github_oidc_provider_arn)
        else:
            provider = iam.OidcProviderNative(
                self, "GitHubOidc", url=GITHUB_OIDC_URL, client_ids=["sts.amazonaws.com"]
            )

        deploy_role = iam.Role(
            self,
            "GitHubDeployRole",
            description=f"GitHub Actions deploy for {github_repo}@{github_branch}",
            max_session_duration=Duration.hours(1),
            assumed_by=iam.WebIdentityPrincipal(
                provider.oidc_provider_arn,
                conditions={
                    "StringEquals": {
                        "token.actions.githubusercontent.com:aud": "sts.amazonaws.com",
                        "token.actions.githubusercontent.com:sub": f"{sub_prefix}:ref:refs/heads/{github_branch}",
                    }
                },
            ),
        )
        # Least privilege: sync files into this one bucket and invalidate this one distribution.
        deploy_role.add_to_policy(iam.PolicyStatement(actions=["s3:ListBucket"], resources=[bucket.bucket_arn]))
        deploy_role.add_to_policy(
            iam.PolicyStatement(actions=["s3:PutObject", "s3:DeleteObject"], resources=[bucket.arn_for_objects("*")])
        )
        deploy_role.add_to_policy(
            iam.PolicyStatement(actions=["cloudfront:CreateInvalidation"], resources=[distribution.distribution_arn])
        )

        if budget_email:
            budgets.CfnBudget(
                self,
                "ZeroSpendBudget",
                budget=budgets.CfnBudget.BudgetDataProperty(
                    budget_name="adirgelkop-zero-spend",
                    budget_type="COST",
                    time_unit="MONTHLY",
                    budget_limit=budgets.CfnBudget.SpendProperty(amount=1, unit="USD"),
                ),
                notifications_with_subscribers=[
                    budgets.CfnBudget.NotificationWithSubscribersProperty(
                        # 1% of $1 = alert on the first cent of actual spend.
                        notification=budgets.CfnBudget.NotificationProperty(
                            notification_type="ACTUAL",
                            comparison_operator="GREATER_THAN",
                            threshold=1,
                            threshold_type="PERCENTAGE",
                        ),
                        subscribers=[budgets.CfnBudget.SubscriberProperty(subscription_type="EMAIL", address=budget_email)],
                    )
                ],
            )

        CfnOutput(self, "SiteUrl", value=f"https://{domain_name}")
        CfnOutput(self, "BucketName", value=bucket.bucket_name)
        CfnOutput(self, "DistributionId", value=distribution.distribution_id)
        CfnOutput(self, "DistributionDomain", value=distribution.distribution_domain_name)
        CfnOutput(self, "DeployRoleArn", value=deploy_role.role_arn)
