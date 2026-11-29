# adirgelkop.com

Personal site of Adir Gelkop. Static HTML + CSS, with no build step.

- `site/`: everything that gets deployed
- `SPEC.md`: content and design decisions
- `infra/`: AWS CDK app (Python) for the whole AWS setup
- `.github/workflows/`: site deploy (OIDC) and infra check
- `docs/DEPLOYMENT.md`: what is deployed on AWS, what it costs, and how to update the site

Live: https://adirgelkop.com

## Local preview

```bash
python3 -m http.server 4321 --directory site
```

Then open http://localhost:4321

## Hosting at a glance

S3 (private) → CloudFront (flat-rate **Free** plan, $0/month) → Route 53 DNS (attached to the plan) → adirgelkop.com.
All of it is defined in AWS CDK (Python) under `infra/`, and every push to `main` that changes `site/` deploys through GitHub Actions with OIDC, with no stored AWS keys.
Domain registration stays at GoDaddy. Full details are in [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).
