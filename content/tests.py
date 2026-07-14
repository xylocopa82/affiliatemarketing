from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from .models import AffiliateProgram, Category, Company, JobApplication, JobPosting, Product, PublishStatus, Review


class ProductPublicationValidationTests(TestCase):
    def setUp(self):
        self.product = Product.objects.create(
            name="Example Tool",
            slug="example-tool",
            company=Company.objects.create(name="Example Company"),
            category=Category.objects.create(name="Example Category", slug="example-category"),
        )

    def test_published_product_requires_an_active_affiliate_program(self):
        AffiliateProgram.objects.create(
            product=self.product,
            affiliate_link="https://example.com/affiliate",
            is_active=False,
        )
        self.product.is_published = True

        with self.assertRaises(ValidationError):
            self.product.full_clean()

        self.product.affiliate_programs.update(is_active=True)
        self.product.full_clean()


class PublicReviewTests(TestCase):
    def setUp(self):
        category = Category.objects.create(name="Hosting", slug="hosting")
        product = Product.objects.create(
            name="Example Host", slug="example-host", is_published=True,
            company=Company.objects.create(name="Hosting Company"), category=category,
        )
        self.review = Review.objects.create(
            title="Example Host Review", slug="example-host-review", body="Review body",
            product=product, status=PublishStatus.PUBLISHED,
        )

    def test_published_review_is_available_in_its_category(self):
        response = self.client.get(reverse("review_detail", args=["hosting", self.review.slug]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.review.title)

    def test_draft_review_returns_not_found(self):
        self.review.status = PublishStatus.DRAFT
        self.review.save()

        response = self.client.get(reverse("review_detail", args=["hosting", self.review.slug]))

        self.assertEqual(response.status_code, 404)


class StaticPageTests(TestCase):
    def test_trust_and_compliance_pages_are_available(self):
        for slug in ["about", "how-we-test", "affiliate-disclosure", "privacy-policy", "cookie-policy", "contact"]:
            with self.subTest(slug=slug):
                response = self.client.get(reverse("static_page", args=[slug]))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, slug.replace("-", " ").title())

    def test_unknown_static_page_returns_not_found(self):
        response = self.client.get(reverse("static_page", args=["missing-page"]))
        self.assertEqual(response.status_code, 404)


class JobPostingTests(TestCase):
    def setUp(self):
        cache.clear()
        self.job = JobPosting.objects.create(
            title="Senior Django Developer",
            slug="senior-django-developer",
            company_name="Tool Compass",
            location="Remote",
            description="Build modern Django products.",
            application_url="https://example.com/apply",
            is_published=True,
        )

    def tearDown(self):
        for application in JobApplication.objects.exclude(resume="").exclude(resume__isnull=True):
            application.resume.delete(save=False)
        cache.clear()

    def test_job_list_shows_published_jobs(self):
        response = self.client.get(reverse("job_list"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.job.title)

    def test_unpublished_job_is_hidden_from_public_list(self):
        self.job.is_published = False
        self.job.save()

        response = self.client.get(reverse("job_list"))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, self.job.title)

    def test_job_detail_page_is_available_for_published_job(self):
        response = self.client.get(reverse("job_detail", args=[self.job.slug]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.job.title)

    def test_job_application_form_submits_successfully(self):
        response = self.client.post(
            reverse("job_apply", args=[self.job.slug]),
            {
                "applicant_name": "Ada Lovelace",
                "applicant_email": "ada@example.com",
                "phone": "+44 20 0000 0000",
                "cover_letter": "I am excited to help build this product.",
            },
        )

        self.assertEqual(response.status_code, 302)
        self.assertTrue(JobApplication.objects.filter(job=self.job, applicant_email="ada@example.com").exists())

    def test_invalid_application_is_not_saved(self):
        response = self.client.post(
            reverse("job_apply", args=[self.job.slug]),
            {"applicant_name": "", "applicant_email": "not-an-email"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Enter a valid email address.")
        self.assertEqual(JobApplication.objects.count(), 0)

    def test_invalid_resume_is_rejected_server_side(self):
        response = self.client.post(
            reverse("job_apply", args=[self.job.slug]),
            {
                "applicant_name": "Ada Lovelace",
                "applicant_email": "ada@example.com",
                "resume": SimpleUploadedFile("resume.exe", b"MZ"),
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Upload a PDF, DOC, or DOCX resume.")
        self.assertEqual(JobApplication.objects.count(), 0)

    def test_valid_resume_uses_private_randomized_storage(self):
        response = self.client.post(
            reverse("job_apply", args=[self.job.slug]),
            {
                "applicant_name": "Ada Lovelace",
                "applicant_email": "ada@example.com",
                "resume": SimpleUploadedFile("ada-resume.pdf", b"%PDF-1.7\nresume", content_type="application/pdf"),
            },
        )

        self.assertEqual(response.status_code, 302)
        application = JobApplication.objects.get()
        self.assertTrue(application.resume.name.startswith("job_resumes/"))
        self.assertNotIn("ada-resume", application.resume.name)
        with self.assertRaises(ValueError):
            application.resume.url
        self.assertEqual(self.client.get(f"/media/{application.resume.name}").status_code, 404)

    def test_staff_user_can_download_private_resume_as_an_attachment(self):
        application = JobApplication.objects.create(
            job=self.job,
            applicant_name="Ada Lovelace",
            applicant_email="ada@example.com",
            resume=SimpleUploadedFile("ada.pdf", b"%PDF-1.7\nresume", content_type="application/pdf"),
        )
        user = get_user_model().objects.create_superuser("admin", "admin@example.com", "not-a-real-password")
        self.client.force_login(user)

        response = self.client.get(reverse("job_application_resume", args=[application.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertIn("attachment", response["Content-Disposition"])
        response.close()

    def test_invalid_external_application_url_is_not_rendered(self):
        self.job.application_url = "javascript:alert(1)"
        self.job.save()

        response = self.client.get(reverse("job_detail", args=[self.job.slug]))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "javascript:alert(1)")


class AffiliateRedirectSecurityTests(TestCase):
    def setUp(self):
        cache.clear()
        category = Category.objects.create(name="Hosting", slug="hosting")
        self.product = Product.objects.create(
            name="Example Host",
            slug="example-host",
            is_published=True,
            company=Company.objects.create(name="Hosting Company"),
            category=category,
        )
        self.program = AffiliateProgram.objects.create(
            product=self.product,
            affiliate_link="https://affiliate.example/offer",
        )

    def tearDown(self):
        cache.clear()

    def test_click_headers_are_minimized_and_clicks_are_rate_limited(self):
        url = reverse("affiliate_redirect", args=[self.product.slug])
        response = self.client.get(
            url,
            HTTP_REFERER="https://source.example/article?token=secret",
            HTTP_USER_AGENT=("browser\n" + "x" * 600),
        )

        self.assertRedirects(response, self.program.affiliate_link, fetch_redirect_response=False)
        click = self.product.clicks.get()
        self.assertEqual(click.referrer, "https://source.example")
        self.assertNotIn("token", click.referrer)
        self.assertLessEqual(len(click.user_agent), 512)
        self.assertNotIn("\n", click.user_agent)

        self.client.get(url)
        self.assertEqual(self.product.clicks.count(), 1)

    def test_affiliate_redirect_only_accepts_get(self):
        response = self.client.post(reverse("affiliate_redirect", args=[self.product.slug]))

        self.assertEqual(response.status_code, 405)

    def test_invalid_affiliate_url_is_not_redirected(self):
        self.program.affiliate_link = "javascript:alert(1)"
        self.program.save()

        response = self.client.get(reverse("affiliate_redirect", args=[self.product.slug]))

        self.assertEqual(response.status_code, 404)


class SecurityHeadersTests(TestCase):
    def test_public_pages_send_security_headers(self):
        response = self.client.get(reverse("home"))

        self.assertEqual(response.status_code, 200)
        self.assertIn("script-src 'self'", response["Content-Security-Policy"])
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")
        self.assertEqual(response["X-Frame-Options"], "DENY")


class AdminLoginRateLimitTests(TestCase):
    def setUp(self):
        cache.clear()

    def tearDown(self):
        cache.clear()

    @override_settings(ADMIN_LOGIN_RATE_LIMIT_ATTEMPTS=1)
    def test_repeated_admin_login_attempts_are_throttled(self):
        login_url = reverse("admin:login")
        self.client.post(login_url, {"username": "invalid", "password": "invalid"})

        response = self.client.post(login_url, {"username": "invalid", "password": "invalid"})

        self.assertEqual(response.status_code, 429)
