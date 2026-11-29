# adirgelkop.com — Site spec

## Decisions
- Domain: adirgelkop.com. No brand name anywhere; the site is under Adir Gelkop.
- Language: English only.
- Look: dark, high-contrast, minimal. Accent color: electric blue #3B82F6. Faint blueprint grid lines in the background.
- Structure: a single page. No per-project links.
- Stack: plain static HTML + CSS in `site/`, with no build step or framework. For a single page this is the simplest option to host and maintain, and the files upload straight to S3.
- Not included: "Now" line, email.
- Deployment: live at https://adirgelkop.com on AWS (S3 + CloudFront Free plan + Route 53), defined in CDK (`infra/`) and deployed by GitHub Actions. See docs/DEPLOYMENT.md.

## Page (site/index.html)
1. **Hero:** eyebrow "Solutions Architect & Pre-Sales Engineer" → name → accent rule → **Build. Lead. Scale.** → subline → profile links.
2. **About:** Solutions Architect & Pre-Sales Engineer, M.Sc. Candidate (Reichman); Founder & Lead, AWS Student Builder Group at Reichman.
   Subline: "Computer scientist, entrepreneur and community leader. Turning deep tech into clear direction."
   Logos in Education/Certifications are cropped from the user's slide (`site/assets/logos/`), on matching navy tiles (#1c2630).
3. **Education:** M.Sc. CS (Reichman University), B.Sc. CS (HIT).
4. **Certifications & Courses:** AWS SAA (in progress, highlighted), AWS Academy Cloud Foundations, Azure Fundamentals, CCNA, JNCIA-Junos, NVIDIA RAG Agents, Gilat SE-IIc X-Hub Advanced, Ribbon Packet course.
5. **Footer.**

## Links
| Link | URL | Status |
|---|---|---|
| LinkedIn | https://www.linkedin.com/in/adir-gelkop/ | ✅ |
| GitHub | https://github.com/AdirGelkop | ✅ |
| YouTube | https://www.youtube.com/channel/UCyL5uJ_pkUB6QnZqiKNdhFw | ✅ |
| Medium | https://medium.com/@adirgelkop | ✅ |
| AWS Builder Center | https://builder.aws.com/community/@adirgelkop | ✅ |

## SEO / sharing (done)
- Title, meta description, canonical URL, schema.org Person data.
- Open Graph image `site/assets/og.png` (1200×630): the preview shown when the link is shared.
- Favicon `site/favicon.svg` (AG) + `assets/apple-touch-icon.png`.

## Local preview
```bash
python3 -m http.server 4321 --directory site
```
