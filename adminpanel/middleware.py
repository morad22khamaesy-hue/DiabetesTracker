import json
import time
from django.utils.deprecation import MiddlewareMixin
from .models import AuditLog

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
MAX_BODY_TO_LOG = 4096  # כדי לא לנפח DB

class AuditLogMiddleware(MiddlewareMixin):
    def process_request(self, request):
        request._audit_start = time.time()
        return None

    def process_response(self, request, response):
        try:
            start = getattr(request, "_audit_start", time.time())
            duration_ms = int((time.time() - start) * 1000)

            user = getattr(request, "user", None)
            user_id = user.id if (user and user.is_authenticated) else None
            username = user.username if (user and user.is_authenticated) else None
            user_role = getattr(user, "role", None) if (user and user.is_authenticated) else None

            # נזהר מהצגת גוף הבקשה – נרשום קצת JSON אם יש ומתאים
            body_json = ""
            if request.method not in SAFE_METHODS:
                try:
                    body = request.body
                    if body:
                        if len(body) > MAX_BODY_TO_LOG:
                            body = body[:MAX_BODY_TO_LOG]
                        body_json = body.decode("utf-8", errors="ignore")
                except Exception:
                    body_json = ""

            ip = request.META.get("HTTP_X_FORWARDED_FOR") or request.META.get("REMOTE_ADDR") or ""
            ua = request.META.get("HTTP_USER_AGENT", "")

            # קביעת action בסיסית
            method = request.method.upper()
            if method == "GET":
                action = "READ"
            elif method == "POST":
                action = "CREATE"
            elif method == "PUT":
                action = "UPDATE"
            elif method == "PATCH":
                action = "UPDATE"
            elif method == "DELETE":
                action = "DELETE"
            else:
                action = ""

            AuditLog.objects.create(
                user_id=user_id,
                username=username,
                user_role=user_role,
                method=method,
                path=request.path,
                query_string=request.META.get("QUERY_STRING", ""),
                body_json=body_json,
                ip=ip,
                user_agent=ua,
                status_code=getattr(response, "status_code", 0),
                duration_ms=duration_ms,
                action=action,
                object_type="",
                object_id="",
            )
        except Exception:
            # לא מפילים את הבקשה בגלל לוג
            pass
        return response
