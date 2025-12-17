# core/middleware.py
class SecureCSRFExemptForAPI:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Only exempt specific API routes, not everything
        api_paths = [
            "/imtihon/crud/api/",
            "/api/auth/",
            "/api/",
        ]

        # Check if this is an API request that should be exempt from CSRF
        if any(request.path.startswith(path) for path in api_paths):
            setattr(request, "_dont_enforce_csrf_checks", True)
        return self.get_response(request)
