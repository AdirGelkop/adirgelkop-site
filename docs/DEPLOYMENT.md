# Deployment: adirgelkop.com on AWS

Deployed manually through the AWS Console on 2026-11-15 (hands-on, to learn AWS).
Target: **$0/month, fixed and predictable.**

## Architecture

```
Visitor ──DNS──▶ Route 53 (adirgelkop.com zone)
   │                 A/AAAA ALIAS ──▶ CloudFront
   └──HTTPS────────▶ CloudFront distribution (Free plan, ACM cert, WAF/DDoS)
                         │  OAC (signed requests only)
                         ▼
                     S3 bucket (private, Block Public Access ON)
```

## Resources

| Service | Resource | Region | Notes |
|---|---|---|---|
| S3 | bucket `adirgelkop-site` | us-east-1 | Private. Block all public access ON, ACLs disabled, SSE-S3, versioning off. Only CloudFront can read it (OAC bucket policy). |
| CloudFront | distribution `adirgelkop-site` (ID `E3NHPGEB3D5FQ`) | global | Flat-rate **Free plan**. Default domain `d3ejk5p4tu7flq.cloudfront.net`. Alternate domains: `adirgelkop.com`, `www.adirgelkop.com`. Default root object `index.html`. HTTP → HTTPS redirect. |
| ACM | public certificate for `adirgelkop.com` + `www.adirgelkop.com` | us-east-1 | DNS-validated through Route 53. Auto-renews (first expiry 2027-06-01). |
| Route 53 | public hosted zone `adirgelkop.com` | global | **Attached to the CloudFront plan** (Manage plan → Route 53 DNS). Records: NS, SOA, ACM validation CNAME, A + AAAA ALIAS for apex and `www`. |
| Budgets | `My Zero-Spend Budget` | n/a | Emails when actual cost > $0.01. |
| GoDaddy | domain registration | n/a | ₪80/year, renews 2028-08-07. Nameservers point to Route 53 (below). DNSSEC is off. |

Route 53 nameservers set at GoDaddy:

```
ns-2029.awsdns-61.co.uk
ns-1124.awsdns-12.org
ns-839.awsdns-40.net
ns-111.awsdns-13.com
```

## Cost: why it's $0

From the CloudFront flat-rate plan docs, the Free plan covers:
- the CloudFront distribution (1M requests and 100 GB per month, **no overage charges**)
- WAF and DDoS protection
- the TLS certificate
- the Route 53 hosted zone, its records and DNS queries, **only while the zone is attached to the plan**. ALIAS queries to CloudFront are unlimited, and other queries get 1M per month. The zone is capped at 50 records.
- 5 GB of S3 Standard storage credits per month (the site is under 1 MB)

Rules to stay at $0:
1. Keep the hosted zone **attached** to the plan. Never click "Detach".
2. Point records at CloudFront with **ALIAS** (A/AAAA), never CNAME, because CNAME queries count against the allowance.
3. Keep the zone under 50 records.
4. Don't click "Change plan" or "Cancel plan" in Manage plan.
5. Keep the zero-spend budget alert on.

## Updating the site

1. Edit the files in `site/` and preview them locally.
2. Commit and push to GitHub.
3. S3 console → bucket `adirgelkop-site` → **Upload** the changed files to the same paths (index.html at the bucket root).
4. CloudFront console → distribution → **Invalidations** → **Create invalidation** with path `/*`. Without this, visitors may see the cached old version for up to 24h.

## Gotchas learned

- After a DNS change, browsers or resolvers that cached the old GoDaddy A record (TTL 1h) can still show the old "Launching Soon" page for up to an hour, even though Route 53 and CloudFront are already correct. Test with `curl -I https://adirgelkop.com` or a private window.
- Route 53 shows names with a trailing dot (`adirgelkop.com.`). That's the fully-qualified form, and it's normal.
