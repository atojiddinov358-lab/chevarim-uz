import uuid

BIR_YIL = 60 * 60 * 24 * 365


class CookieMiddleware:
    """Mehmonni eslab qoladi va cookie roziligiga qarab login muddatini belgilaydi."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        faqat_zarur = request.COOKIES.get("cookie_rozilik") == "zarur"
        # like'lar login/logout paytida yo'qolmasligi uchun alohida ID
        request.mehmon = (
            request.COOKIES.get("mehmon") or request.session.session_key or uuid.uuid4().hex
        )[:40]
        response = self.get_response(request)

        if request.user.is_authenticated:
            if faqat_zarur and request.session.get("_session_expiry") != 0:
                request.session.set_expiry(0)  # brauzer yopilsa chiqadi
            elif not faqat_zarur and "_session_expiry" in request.session:
                request.session.set_expiry(None)  # 1 yil

        response.set_cookie(
            "mehmon", request.mehmon, max_age=None if faqat_zarur else BIR_YIL,
            httponly=True, samesite="Lax", secure=request.is_secure(),
        )
        return response
