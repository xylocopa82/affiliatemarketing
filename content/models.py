from pathlib import Path
from uuid import uuid4

from django.core.exceptions import ValidationError
from django.core.validators import URLValidator
from django.db import models
from django.utils import timezone

from .storage import PrivateResumeStorage


http_url_validator = URLValidator(schemes=["http", "https"])


def validate_http_url(value):
    http_url_validator(value)


def is_safe_http_url(value):
    if not value:
        return False
    try:
        validate_http_url(value)
    except ValidationError:
        return False
    return True


def private_resume_upload_to(instance, filename):
    """Avoid exposing applicant-provided file names or creating collisions."""
    return f"job_resumes/{uuid4().hex}{Path(filename).suffix.lower()}"


class PublishStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    PUBLISHED = "published", "Published"
    ARCHIVED = "archived", "Archived"


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)

    def __str__(self): return self.name


class Tag(models.Model):
    name = models.CharField(max_length=50, unique=True)
    slug = models.SlugField(unique=True)
    def __str__(self): return self.name


class Author(models.Model):
    name = models.CharField(max_length=120)
    bio = models.TextField(blank=True)
    def __str__(self): return self.name


class Company(models.Model):
    name = models.CharField(max_length=150, unique=True)
    website = models.URLField(blank=True, validators=[validate_http_url])
    def __str__(self): return self.name


class Product(models.Model):
    name = models.CharField(max_length=150)
    slug = models.SlugField(unique=True)
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="products")
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="products")
    description = models.TextField(blank=True)
    is_published = models.BooleanField(default=False)

    def clean(self):
        has_valid_program = self.pk and self.affiliate_programs.filter(
            is_active=True,
            affiliate_link__isnull=False,
        ).exclude(affiliate_link="").exists()
        if self.is_published and not has_valid_program:
            raise ValidationError(
                "A published product must have an active affiliate program with a valid affiliate link."
            )

    def __str__(self): return self.name


class AffiliateProgram(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="affiliate_programs")
    network = models.CharField(max_length=100, blank=True)
    affiliate_link = models.URLField(validators=[validate_http_url])
    is_active = models.BooleanField(default=True)

    def __str__(self): return f"{self.product} affiliate program"


class Deal(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="deals")
    title = models.CharField(max_length=160)
    details = models.TextField(blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)


class ContentBase(models.Model):
    title = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    author = models.ForeignKey(Author, null=True, blank=True, on_delete=models.SET_NULL)
    tags = models.ManyToManyField(Tag, blank=True)
    body = models.TextField()
    status = models.CharField(max_length=12, choices=PublishStatus.choices, default=PublishStatus.DRAFT)
    published_at = models.DateTimeField(null=True, blank=True)
    meta_title = models.CharField(max_length=60, blank=True)
    meta_description = models.CharField(max_length=160, blank=True)
    canonical_url = models.URLField(blank=True, validators=[validate_http_url])
    cta_blocks = models.ManyToManyField("CTABlock", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
        ordering = ["-published_at", "-created_at"]

    def save(self, *args, **kwargs):
        if self.status == PublishStatus.PUBLISHED and not self.published_at:
            self.published_at = timezone.now()
        super().save(*args, **kwargs)


class Review(ContentBase):
    product = models.OneToOneField(Product, on_delete=models.CASCADE, related_name="review")
    verdict = models.TextField(blank=True)
    features = models.TextField(blank=True)
    benefits = models.TextField(blank=True)
    pros = models.TextField(blank=True)
    cons = models.TextField(blank=True)
    pricing_summary = models.TextField(blank=True)
    alternatives = models.TextField(blank=True)
    faq = models.TextField(blank=True)


class Comparison(ContentBase):
    quick_decision = models.TextField(blank=True)
    faq = models.TextField(blank=True)


class ComparisonEntry(models.Model):
    comparison = models.ForeignKey(Comparison, on_delete=models.CASCADE, related_name="entries")
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    pros = models.TextField(blank=True)
    cons = models.TextField(blank=True)
    use_case = models.TextField(blank=True)
    rank = models.PositiveIntegerField(default=0)


class BuyingGuide(ContentBase):
    quick_picks = models.TextField(blank=True)
    buying_advice = models.TextField(blank=True)
    faq = models.TextField(blank=True)


class GuideEntry(models.Model):
    guide = models.ForeignKey(BuyingGuide, on_delete=models.CASCADE, related_name="entries")
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    rank = models.PositiveIntegerField()
    summary = models.TextField(blank=True)


class BlogPost(ContentBase):
    excerpt = models.CharField(max_length=300)
    cover_image = models.ImageField(upload_to="blog_images/", blank=True, null=True)
    category = models.ForeignKey(Category, null=True, blank=True, on_delete=models.SET_NULL, related_name="blog_posts")
    related_products = models.ManyToManyField(Product, blank=True)
    related_reviews = models.ManyToManyField(Review, blank=True)
    related_comparisons = models.ManyToManyField(Comparison, blank=True)
    related_guides = models.ManyToManyField(BuyingGuide, blank=True)


class CTABlock(models.Model):
    title = models.CharField(max_length=160)
    description = models.TextField(blank=True)
    button_text = models.CharField(max_length=60)
    button_link = models.URLField(
        blank=True,
        validators=[validate_http_url],
        help_text="Use an internal page or non-affiliate destination.",
    )
    product = models.ForeignKey(Product, null=True, blank=True, on_delete=models.SET_NULL, help_text="Affiliate CTAs resolve through the tracked /go/ URL.")
    variant = models.CharField(max_length=30, default="primary")

    def __str__(self): return self.title

    def clean(self):
        if not self.product and not self.button_link:
            raise ValidationError("Provide either a destination URL or a product for a tracked affiliate CTA.")


class AffiliateClick(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="clicks")
    clicked_at = models.DateTimeField(auto_now_add=True)
    referrer = models.URLField(blank=True)
    user_agent = models.CharField(max_length=512, blank=True)


class JobPosting(models.Model):
    title = models.CharField(max_length=160)
    slug = models.SlugField(unique=True)
    company_name = models.CharField(max_length=160)
    location = models.CharField(max_length=120, blank=True)
    description = models.TextField()
    application_url = models.URLField(blank=True, validators=[validate_http_url])
    is_published = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title

    @property
    def safe_application_url(self):
        return self.application_url if is_safe_http_url(self.application_url) else ""


class JobApplication(models.Model):
    job = models.ForeignKey(JobPosting, on_delete=models.CASCADE, related_name="applications")
    applicant_name = models.CharField(max_length=160)
    applicant_email = models.EmailField()
    phone = models.CharField(max_length=40, blank=True)
    cover_letter = models.TextField(blank=True, max_length=10_000)
    resume = models.FileField(
        upload_to=private_resume_upload_to,
        storage=PrivateResumeStorage(),
        blank=True,
        null=True,
    )
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-submitted_at"]

    def __str__(self):
        return f"{self.applicant_name} -> {self.job.title}"
