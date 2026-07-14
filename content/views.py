from pathlib import Path
from urllib.parse import urlsplit

from django.conf import settings
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import permission_required
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.validators import URLValidator
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.crypto import salted_hmac
from django.views.decorators.http import require_GET, require_http_methods

from .forms import JobApplicationForm
from .models import (
    AffiliateClick,
    BlogPost,
    Category,
    JobApplication,
    JobPosting,
    Product,
    PublishStatus,
    Review,
    is_safe_http_url,
)


http_url_validator = URLValidator(schemes=["http", "https"])


def _rate_limit_key(request, scope):
    client_address = request.META.get("REMOTE_ADDR", "")
    fingerprint = salted_hmac("content.rate-limit", f"{scope}:{client_address}").hexdigest()
    return f"content-rate-limit:{scope}:{fingerprint}"


def _is_within_rate_limit(request, scope, timeout):
    return cache.add(_rate_limit_key(request, scope), True, timeout=timeout)


def _referrer_origin(raw_referrer):
    """Keep only the source origin, never query strings or fragments."""
    if not raw_referrer:
        return ""
    try:
        parts = urlsplit(raw_referrer)
    except ValueError:
        return ""
    if parts.scheme not in {"http", "https"} or not parts.netloc:
        return ""

    origin = f"{parts.scheme}://{parts.netloc}"
    try:
        http_url_validator(origin)
    except ValidationError:
        return ""
    return origin[:200]


def _safe_user_agent(raw_user_agent):
    return "".join(character for character in raw_user_agent if character.isprintable())[:512]


def home(request):
    categories = Category.objects.filter(products__review__status=PublishStatus.PUBLISHED,
                                        products__is_published=True).distinct()
    reviews = Review.objects.filter(status=PublishStatus.PUBLISHED,
                                   product__is_published=True).select_related("product", "product__category")[:6]
    featured_posts = BlogPost.objects.filter(status=PublishStatus.PUBLISHED).order_by("-published_at")[:3]
    return render(request, "content/home.html", {"categories": categories, "reviews": reviews, "featured_posts": featured_posts})


@require_GET
def affiliate_redirect(request, product_slug):
    product = get_object_or_404(Product, slug=product_slug, is_published=True)
    program = product.affiliate_programs.filter(is_active=True).exclude(affiliate_link="").order_by("pk").first()
    if not program or not is_safe_http_url(program.affiliate_link):
        raise Http404("No active affiliate offer is available.")

    if _is_within_rate_limit(
        request,
        f"affiliate-click:{product.pk}",
        settings.AFFILIATE_CLICK_RATE_LIMIT_SECONDS,
    ):
        AffiliateClick.objects.create(
            product=product,
            referrer=_referrer_origin(request.META.get("HTTP_REFERER", "")),
            user_agent=_safe_user_agent(request.META.get("HTTP_USER_AGENT", "")),
        )
    return redirect(program.affiliate_link)


def blog_list(request):
    posts = BlogPost.objects.filter(status=PublishStatus.PUBLISHED)
    return render(request, "content/blog_list.html", {"posts": posts})


def blog_detail(request, slug):
    post = get_object_or_404(BlogPost, slug=slug, status=PublishStatus.PUBLISHED)
    return render(request, "content/blog_detail.html", {"post": post})


def category_detail(request, slug):
    category = get_object_or_404(Category, slug=slug)
    reviews = Review.objects.filter(
        status=PublishStatus.PUBLISHED,
        product__is_published=True,
        product__category=category,
    ).select_related("product")
    return render(request, "content/category_detail.html", {"category": category, "reviews": reviews})


def review_detail(request, category_slug, slug):
    review = get_object_or_404(
        Review.objects.select_related("product", "product__category"),
        slug=slug,
        status=PublishStatus.PUBLISHED,
        product__is_published=True,
        product__category__slug=category_slug,
    )
    return render(request, "content/review_detail.html", {"review": review})


def job_list(request):
    jobs = JobPosting.objects.filter(is_published=True)
    return render(request, "content/job_list.html", {"jobs": jobs})


def job_detail(request, slug):
    job = get_object_or_404(JobPosting, slug=slug, is_published=True)
    return render(request, "content/job_detail.html", {"job": job})


@require_http_methods(["GET", "POST"])
def job_apply(request, slug):
    job = get_object_or_404(JobPosting, slug=slug, is_published=True)
    form = JobApplicationForm(request.POST or None, request.FILES or None)

    if request.method == "POST":
        if form.is_valid():
            if _is_within_rate_limit(
                request,
                f"job-application:{job.pk}",
                settings.JOB_APPLICATION_RATE_LIMIT_SECONDS,
            ):
                application = form.save(commit=False)
                application.job = job
                application.save()
                return redirect("job_detail", slug=job.slug)
            form.add_error(None, "An application was already submitted from this network recently.")

    return render(request, "content/job_apply.html", {"job": job, "form": form})


@staff_member_required
@permission_required("content.view_jobapplication", raise_exception=True)
@require_GET
def job_application_resume(request, pk):
    application = get_object_or_404(JobApplication.objects.only("resume"), pk=pk)
    if not application.resume:
        raise Http404("No resume was uploaded.")

    extension = Path(application.resume.name).suffix.lower()
    response = FileResponse(
        application.resume.open("rb"),
        as_attachment=True,
        filename=f"resume-{application.pk}{extension}",
    )
    response["X-Content-Type-Options"] = "nosniff"
    return response


def static_page(request, slug):
    pages = {
        "about": {
            "title": "About",
            "intro": "Tool Compass helps readers compare SaaS tools and hosting providers with practical, transparent guidance.",
            "body": "We publish reviews and buying guides based on real-world testing, clear disclosures, and a focus on helping people make informed decisions.",
        },
        "how-we-test": {
            "title": "How We Test",
            "intro": "We evaluate products using a repeatable process that focuses on real use cases, value, and clarity.",
            "body": "Each review looks at setup effort, core features, pricing, support, and overall fit for the intended user before we recommend anything.",
        },
        "affiliate-disclosure": {
            "title": "Affiliate Disclosure",
            "intro": "Some links on this site may be affiliate links, which means we may earn a commission if you purchase through them.",
            "body": "This does not affect the price you pay, and we only recommend products we believe are genuinely useful to our readers.",
        },
        "privacy-policy": {
            "title": "Privacy Policy",
            "intro": "We collect limited information to run the site, understand traffic, and improve the experience.",
            "body": "We do not sell personal data, and any analytics or tracking is used only to understand site performance and affiliate link activity.",
        },
        "cookie-policy": {
            "title": "Cookie Policy",
            "intro": "This site uses cookies to remember preferences and understand basic traffic patterns.",
            "body": "You can disable cookies in your browser settings, though some site features may be affected.",
        },
        "contact": {
            "title": "Contact",
            "intro": "Questions, feedback, or partnership ideas are welcome.",
            "body": "Use the contact form or reach out through the site owner channels once those are published.",
        },
    }
    if slug not in pages:
        raise Http404

    page = pages[slug]
    return render(request, "content/static_page.html", {"page": page["title"], "intro": page["intro"], "body": page["body"]})
