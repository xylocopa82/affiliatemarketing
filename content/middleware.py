from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse
from django.utils.crypto import salted_hmac


class AdminLoginRateLimitMiddleware:
    """Throttle repeated admin-login attempts without retaining client IPs."""

    login_path = "/admin/login/"

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        cache_key = None
        if request.method == "POST" and request.path == self.login_path:
            client_address = request.META.get("REMOTE_ADDR", "")
            fingerprint = salted_hmac("content.admin-login-rate-limit", client_address).hexdigest()
            cache_key = f"content-admin-login:{fingerprint}"
            attempts = cache.get(cache_key, 0)
            if attempts >= settings.ADMIN_LOGIN_RATE_LIMIT_ATTEMPTS:
                return HttpResponse("Too many login attempts. Try again later.", status=429)
            cache.set(cache_key, attempts + 1, timeout=settings.ADMIN_LOGIN_RATE_LIMIT_SECONDS)

        response = self.get_response(request)
        if cache_key and response.status_code in {302, 303}:
            cache.delete(cache_key)
        return response


class PublicSecurityHeadersMiddleware:
    """Adds a restrictive CSP to public pages without breaking Django admin."""

    content_security_policy = (
        "default-src 'self'; "
        "base-uri 'self'; "
        "form-action 'self'; "
        "frame-ancestors 'none'; "
        "object-src 'none'; "
        "script-src 'self'; "
        "style-src 'self'; "
        "img-src 'self' data:; "
        "font-src 'self'; "
        "connect-src 'self'; "
        "media-src 'none'"
    )
    permissions_policy = "camera=(), geolocation=(), microphone=(), payment=(), usb=()"

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if not request.path.startswith("/admin/"):
            response.headers.setdefault("Content-Security-Policy", self.content_security_policy)
            response.headers.setdefault("Permissions-Policy", self.permissions_policy)
            response.headers.setdefault("Cross-Origin-Resource-Policy", "same-origin")
        return response
