# Product Website & Landing Page Builder

Milestone 12 creates self-contained static product websites locally.

## Generated files
- index.html with responsive layout, product description, feature list and call-to-action.
- assets/style.css with inline local styling and no external font or JavaScript dependency.
- SEO title, meta description, Open Graph metadata, optional canonical URL and keywords manifest.
- sitemap.xml and robots.txt.
- privacy.html and terms.html starter placeholders, plus 404.html.
- site.json and README.md.
- ZIP export in releases/.

## Use
Create a website from the dashboard or POST JSON to /api/websites. Preview it at /websites/{slug}/ and export with /api/websites/package.

## Important
Everything is generated as a draft. Privacy and terms pages are placeholders, not legal advice. Review all copy, claims, contact details, URLs and SEO metadata. The local server is bound to 127.0.0.1; generated websites are not automatically uploaded, indexed, hosted or published. A canonical URL should only be entered when you control that URL. The CTA destination must use HTTPS. No analytics trackers, cookies, external scripts, payment collection or contact form backend are installed.
