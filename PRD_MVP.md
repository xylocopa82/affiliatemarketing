# Product Requirements Document (PRD)
## Affiliate Marketing Website — SaaS/Small Business Tools & Web Hosting (US/UK)

**Version:** 1.0 (MVP)
**Owner:** Abdulla
**Build tool:** Antigravity / VS Code (Codex)
**Backend recommendation:** Django (matches your existing skillset and the database schema already designed)

---

## 1. Product Overview

**What it is:** A content-driven affiliate website that helps freelancers, small business owners, marketers, and aspiring developers choose the right SaaS tools and web hosting providers through hands-on reviews, comparisons, buying guides, and tutorials.

**Positioning:** The site built by someone who actually deploys and uses these tools — not someone who read a spec sheet.

**Core promise:** Real builds. Real comparisons. No guesswork.

**Main goal:** Help users choose the right product/service through helpful reviews, comparisons, buying guides, blog articles, and tutorials — and convert that trust into affiliate clicks.

---

## 2. Success Metrics (MVP stage)

Since this is pre-launch, MVP success is about **shipping a functioning, publishable site**, not traffic yet. Track these once live:

| Metric | MVP Target |
|---|---|
| Site fully deployed and publicly accessible | Yes/No |
| Number of published reviews at launch | 8–10 (Hosting hub) |
| Number of published comparisons at launch | 3–5 |
| Number of published buying guides at launch | 1–2 |
| Affiliate click tracking functional | Yes/No |
| All trust/compliance pages live | Yes/No (required before any affiliate link goes live) |
| Core Web Vitals / mobile usability | Passing |

Post-launch (not MVP, but worth knowing what you're building toward): organic traffic, affiliate click-through rate, conversion rate per product, revenue per article.

---

## 3. Target Users

| Persona | Need | Content that serves them |
|---|---|---|
| New freelancer | "What do I actually need to get started?" | Starter guides, best-of lists, beginner tutorials |
| Small business owner | "Which tool fits my budget and use case?" | Comparisons, buying guides, pricing breakdowns |
| Marketer | "Is this SEO/marketing tool worth it?" | Individual reviews, X vs Y comparisons |
| Aspiring developer | "How do I actually deploy/host this?" | Tutorials, case studies (drawing on your own project work) |

---

## 4. MVP Scope

### 4.1 In Scope (build this first)

**Public pages**
1. Homepage
2. Category (hub) pages
3. Product review pages
4. Product comparison pages
5. Best products (buying guide) pages
6. Blog listing page
7. Blog detail pages
8. About page
9. Affiliate disclosure page
10. Review methodology page ("How We Test")
11. Privacy policy page
12. Cookie policy page
13. Contact page
14. Internal redirect route: `/go/:productSlug` (click tracking before external redirect)

**Admin dashboard**
1. Product/offer management
2. Category management
3. Review management
4. Comparison management
5. Best-products (buying guide) management
6. Blog post management
7. Blog category management
8. CTA management
9. Affiliate click tracking reports
10. Site settings

**Database:** Use the schema already designed (`Category`, `Tag`, `Author`, `Company`, `Product`, `AffiliateProgram`, `Deal`, `Review`, `Comparison`/`ComparisonEntry`, `BuyingGuide`/`GuideEntry`, `Tutorial`, `CaseStudy`, `AffiliateClick`). Blog posts map to the `Tutorial`/`CaseStudy`/general-article pattern — see Section 6 below for how blog fits into the existing models.

### 4.2 Explicitly Out of Scope for MVP

Per your own constraint — do not build these yet:
- Public user accounts / login
- Comments
- Payments
- Newsletter automation
- Complex third-party integrations beyond affiliate networks

These can be layered on in v2 once the content engine and affiliate tracking are proven.

---

## 5. Functional Requirements

### 5.1 Blog / Content Management
- Admin can create, edit, preview, publish, unpublish, and delete blog posts.
- Blog post statuses: **Draft, Published, Archived.**
- Draft posts are never publicly visible.
- `/blog` shows only Published posts.
- `/blog/:slug` shows only Published posts (Draft/Archived return 404 to public users).
- Blog post fields: title, slug, excerpt, featured image, content body, blog category, SEO fields (meta title/description), related products, related reviews, related comparisons, related best-product pages, CTA sections.

### 5.2 Affiliate Link Handling
- All outbound affiliate links route through `/go/:productSlug`.
- Each click is logged (via `AffiliateClick`) **before** the redirect fires.
- A product **cannot be published** without a valid affiliate URL attached (`AffiliateProgram.affiliate_link` required, enforced at publish time, not just at the DB level).
- Outbound links use `rel="sponsored"` where applicable.

### 5.3 Page-Level Content Structure

**Review pages must include:**
Quick verdict → Features → Benefits → Pros/Cons → Pricing summary → Alternatives → Final verdict → FAQ

**Comparison pages must include:**
Quick decision box → Comparison table → Pros/Cons (per product) → Use-case recommendations → CTA buttons

**Best-products (buying guide) pages must include:**
Quick picks → Comparison table → Ranked products → Buying guide narrative → FAQ

**Blog posts should support:**
Internal links, optional affiliate CTA blocks, related content sections.

### 5.4 Compliance & Trust
- Affiliate disclosure displayed near every major CTA section (not just buried in a footer link).
- Dedicated Affiliate Disclosure page (required — US FTC + UK ASA/CAP).
- Privacy Policy and Cookie Policy pages required before launch.
- No exaggerated claims, guaranteed results, misleading pricing, or unsupported statements — this applies to all review/comparison copy, enforced editorially, not just as a legal footnote.
- Every public page has editable SEO fields (meta title, meta description, canonical handling).

### 5.5 SEO Requirements
- Every content model (Review, Comparison, BuyingGuide, Tutorial, CaseStudy, Blog post) has meta title + meta description fields (already in `ContentBase`).
- Clean slug-based URLs matching the sitemap structure already defined (e.g. `/hosting/bluehost-review/`).
- Category/hub pages act as internal-linking pillars.

---

## 6. Reconciling Blog with the Existing Database Schema

The plan.txt requests a "Blog" content type with categories, statuses, and CTA sections. Rather than creating a redundant model, extend what's already designed:

- Add a **`BlogPost`** model using the same abstract `ContentBase` (so it gets slug, SEO fields, author, tags, status automatically) — with:
  - `excerpt` (CharField)
  - `blog_category` (can reuse the existing `Category` model, or add a lightweight `BlogCategory` if you want blog taxonomy kept separate from product-hub taxonomy — **recommendation: reuse `Category`** to avoid duplicate taxonomy and keep internal linking simple)
  - `related_products` (M2M to `Product`)
  - `related_reviews` (M2M to `Review`)
  - `related_comparisons` (M2M to `Comparison`)
  - `related_guides` (M2M to `BuyingGuide`)
  - `status` already exists on `ContentBase` — extend choices to include `"archived"` alongside `draft`/`published`
- Add a **`CTABlock`** model (title, description, button_text, button_link, style/variant) that can be attached via FK or M2M to BlogPost, Review, Comparison, and BuyingGuide — this covers "CTA management" in the admin requirements without hardcoding CTAs into templates.

This keeps one consistent content architecture instead of a parallel blog system.

---

## 7. Non-Functional Requirements

- **Design:** Modern, clean, trustworthy, mobile-responsive, English UI/content, clear CTA buttons, conversion-focused but not aggressive (avoid dark patterns — matches your transparency-first positioning).
- **Performance:** Pages should be fast and pass Core Web Vitals — important both for SEO and for affiliate network approval (some networks review site quality).
- **Tech stack suggestion** (given your background):
  - Backend: Django + PostgreSQL (matches your existing DB schema and your recent Django/PostgreSQL migration experience)
  - Frontend: Django templates + Tailwind CSS (fastest path to "modern, clean" design without adding a separate frontend framework for MVP), or a lightweight React front-end later if you want a fully decoupled setup
  - Hosting: Render (you already have working deployment experience here) or Cloudways if you want managed WordPress-adjacent simplicity — but since this is a custom Django app, Render/DigitalOcean is the better fit
  - Media: Cloudinary (you've already solved this integration on ElectroStore)

---

## 8. Build Phases (MVP delivery order)

**Phase 1 — Foundation**
- Django project setup, database models (already designed), admin panel configuration
- Deploy skeleton to Render (empty but live)

**Phase 2 — Trust & Compliance pages (required before any affiliate link goes live)**
- About, How We Test, Affiliate Disclosure, Privacy Policy, Cookie Policy, Contact

**Phase 3 — Core content engine**
- Homepage, Category/hub pages, Review page template, `/go/:productSlug` redirect + click tracking

**Phase 4 — Comparison & Buying Guide templates**
- Comparison page template, Best Products page template

**Phase 5 — Blog**
- BlogPost model, blog listing, blog detail, draft/published/archived logic

**Phase 6 — Admin dashboard polish**
- CTA management, affiliate click reports, site settings

**Phase 7 — Content population**
- 8–10 hosting reviews (your strongest authority area) → 3–5 comparisons → 1–2 buying guides → first blog posts/tutorials from your own project work

**Phase 8 — QA & launch**
- Mobile responsiveness check, broken-link check, affiliate link verification (every published product must have a valid link), SEO field audit

---

## 9. Open Decisions Before Build Starts

A few things worth deciding now so Codex/Antigravity doesn't have to guess:

1. **Frontend approach:** Django templates + Tailwind (faster MVP) vs. decoupled React frontend (more flexible later, more setup now)?
2. **Blog taxonomy:** Reuse `Category` for blog posts, or keep a separate `BlogCategory`?
3. **CTA blocks:** Reusable `CTABlock` model (recommended) vs. hardcoded per-template CTAs for MVP speed?
4. **Site name/domain:** Still open — worth locking before generating meta titles, logos, and email setup.

---

## 10. What I'd Suggest Next

Given your preference for step-by-step, confirmable progress, I'd break the actual build into small guided steps rather than dumping the whole thing at once. Suggested next deliverable:

**Step-by-step Phase 1 build guide** — Django project init, app structure, settings for PostgreSQL/Cloudinary, and wiring up the models.py you already have — with a pause after each step for you to confirm before moving on.
