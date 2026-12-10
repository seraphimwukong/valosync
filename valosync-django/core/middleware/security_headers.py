"""安全响应头。

- 所有响应：X-Content-Type-Options / Referrer-Policy / Permissions-Policy / Cross-Origin-Opener-Policy / X-Frame-Options。
- API（JSON）：严格 CSP `default-src 'none'; frame-ancestors 'none'`，并禁止缓存带令牌的响应。
- Swagger / Redoc / Django Admin：放宽 CSP（需要加载自身静态资源与 jsdelivr CDN）。
- HSTS 由 Django SecurityMiddleware 按 SECURE_HSTS_SECONDS 下发（仅 prod/stag 开启）。
"""

from django.conf import settings

API_CSP = "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
DOCS_CSP = (
    "default-src 'self'; script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
    "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://fonts.googleapis.com; "
    "img-src 'self' data: https://cdn.jsdelivr.net; font-src 'self' https://fonts.gstatic.com; "
    "connect-src 'self'; frame-ancestors 'none'; base-uri 'self'"
)
DOCS_PREFIXES = ("/api/docs", "/admin", "/static")


class SecurityHeadersMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        path = request.path or ""
        response.setdefault("X-Content-Type-Options", "nosniff")
        response.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.setdefault(
            "Permissions-Policy", "camera=(), microphone=(), geolocation=(), payment=()"
        )
        response.setdefault("Cross-Origin-Opener-Policy", "same-origin")
        response.setdefault("X-Frame-Options", "DENY")
        if path.startswith(DOCS_PREFIXES):
            response.setdefault("Content-Security-Policy", getattr(settings, "DOCS_CSP", DOCS_CSP))
        else:
            response.setdefault("Content-Security-Policy", API_CSP)
            if request.META.get("HTTP_AUTHORIZATION"):
                response.setdefault("Cache-Control", "no-store")
        for header in ("Server", "X-Powered-By"):
            if header in response:
                del response[header]
        return response
