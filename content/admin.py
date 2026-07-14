from django import forms
from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html

from .models import (
    AffiliateClick,
    AffiliateProgram,
    Author,
    BlogPost,
    BuyingGuide,
    Category,
    Company,
    Comparison,
    ComparisonEntry,
    CTABlock,
    Deal,
    GuideEntry,
    JobApplication,
    JobPosting,
    Product,
    Review,
    Tag,
)


class JobPostingAdminForm(forms.ModelForm):
    description = forms.CharField(
        widget=forms.Textarea(
            attrs={
                "rows": 14,
                "class": "vLargeTextField",
                "data-toolbar": "job-description",
            }
        )
    )

    class Meta:
        model = JobPosting
        fields = "__all__"


@admin.register(JobPosting)
class JobPostingAdmin(admin.ModelAdmin):
    form = JobPostingAdminForm
    list_display = ("title", "company_name", "location", "is_published")
    list_filter = ("is_published", "location")
    search_fields = ("title", "company_name")
    prepopulated_fields = {"slug": ("title",)}

    class Media:
        css = {"all": ("/static/admin/css/forms.css",)}
        js = ("content/admin/job_description_toolbar.js",)

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        form.base_fields["description"].help_text = (
            "Use the formatting toolbar to style the job description."
        )
        return form


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "company", "category", "is_published")
    list_filter = ("is_published", "category")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(BlogPost, Review, Comparison, BuyingGuide)
class ContentAdmin(admin.ModelAdmin):
    list_display = ("title", "status", "published_at", "cover_image")
    list_filter = ("status",)
    search_fields = ("title",)
    prepopulated_fields = {"slug": ("title",)}

    def cover_image(self, obj):
        if getattr(obj, "cover_image", None):
            return "Yes"
        return "No"

    cover_image.short_description = "Cover image"


@admin.register(JobApplication)
class JobApplicationAdmin(admin.ModelAdmin):
    list_display = ("applicant_name", "applicant_email", "job", "submitted_at")
    list_filter = ("job", "submitted_at")
    search_fields = ("applicant_name", "applicant_email", "job__title")
    readonly_fields = ("submitted_at", "resume_download")
    exclude = ("resume",)
    fields = ("job", "applicant_name", "applicant_email", "phone", "cover_letter", "resume_download", "submitted_at")

    @admin.display(description="Resume")
    def resume_download(self, obj):
        if not obj or not obj.resume:
            return "No resume uploaded"
        url = reverse("job_application_resume", args=[obj.pk])
        return format_html('<a href="{}">Download resume</a>', url)


for model in [Category, Tag, Author, Company, AffiliateProgram, Deal, ComparisonEntry, GuideEntry, CTABlock, AffiliateClick]:
    admin.site.register(model)
