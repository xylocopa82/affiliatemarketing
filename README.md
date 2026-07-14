# Tool Compass

Content-driven affiliate site for SaaS tools and web-hosting recommendations.

## Current status

Phase 1 foundation is scaffolded: Django settings, core content models, Django admin, publishing states, and tracked affiliate redirects.

## Local setup

1. Install Python 3.12 or later.
2. Create and activate a virtual environment.
3. Run `pip install -r requirements.txt`.
4. Set `DEBUG=True` in your shell for local development. For PowerShell: `$env:DEBUG = "True"`.
5. Run `python manage.py migrate`.
6. Create an admin user with `python manage.py createsuperuser`.
7. Start the site with `python manage.py runserver`.

SQLite is the local default. Set `DATABASE_URL` to a PostgreSQL URL for Render or production.

## Production security configuration

The project reads environment variables directly; `.env.example` is a reference file, not an automatically loaded configuration file. Before a production deploy, set all of the following in the host's environment configuration:

- `SECRET_KEY` — a unique random value of at least 50 characters.
- `DEBUG=False`
- `ALLOWED_HOSTS=example.com,www.example.com`
- `DATABASE_URL` — a PostgreSQL connection URL. SSL is required automatically in production.
- `CSRF_TRUSTED_ORIGINS=https://example.com,https://www.example.com`
- `USE_X_FORWARDED_PROTO=True` only if a trusted TLS-terminating proxy overwrites that header.

Run `python manage.py check --deploy` with those values before launch. Production startup fails closed when required settings are missing. Resumes are stored outside public media and can only be downloaded by staff with the Job Application view permission.
Because production sends an HSTS preload header for the primary domain and its subdomains, ensure every present and future subdomain is HTTPS-only before deploying.

## Implemented safeguards

- Public blog endpoints serve published posts only.
- `/go/<product-slug>/` records an `AffiliateClick` before redirecting.
- Product publication requires an existing affiliate program with a link.
- Content models include SEO metadata, status, tags, author, and reusable CTA blocks.
- Production enables HTTPS redirects, HSTS, secure cookies, security headers, Django password validation, and admin-login throttling.
- Applications use server-side validation, file-signature checks, private randomized storage, a honeypot, and per-network submission throttling.
