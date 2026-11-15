# adirgelkop.com

Personal site of Adir Gelkop. Static HTML + CSS, with no build step.

- `site/`: everything that gets deployed
- `SPEC.md`: decisions and content spec

## Local preview

```bash
python3 -m http.server 4321 --directory site
```

Then open http://localhost:4321

## Deployment

Planned: AWS S3 (private) + CloudFront (flat-rate Free plan) + Route 53. Not set up yet.
