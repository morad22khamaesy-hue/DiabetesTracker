from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.views.decorators.http import require_http_methods
from django.db.models import Q, Count
from django.core.paginator import Paginator
from django.apps import apps
from datetime import datetime

from accounts.models import User

ADMIN_PASSWORD = "morad123456"
SESSION_KEY = "adminpanel_ok"


# --- gate ---
@require_http_methods(["GET", "POST"])
def adminpanel_gate(request):
    if request.method == "POST":
        pw = (request.POST.get("password") or "").strip()
        if pw == ADMIN_PASSWORD:
            request.session[SESSION_KEY] = True
            messages.success(request, "Admin unlocked.")
            return redirect("adminpanel_hub")
        messages.error(request, "Wrong password.")
    return render(request, "adminpanel/gate.html")


def adminpanel_logout(request):
    request.session.pop(SESSION_KEY, None)
    messages.info(request, "Admin locked.")
    return redirect("home")


# --- guard ---
def _require_admin(request):
    if not request.session.get(SESSION_KEY):
        messages.error(request, "Admin area is locked.")
        return False
    return True


# --- hub ---
def adminpanel_hub(request):
    if not _require_admin(request):
        return redirect("adminpanel_gate")

    totals = {
        "users": User.objects.count(),
        "doctors": User.objects.filter(role="DOCTOR").count(),
        "patients": User.objects.filter(role="PATIENT").count(),
        "funds": (
            User.objects.exclude(health_fund__isnull=True)
            .exclude(health_fund="")
            .values("health_fund")
            .distinct()
            .count()
        ),
    }
    return render(request, "adminpanel/hub.html", {"totals": totals})


# --- users (with delete) ---
@require_http_methods(["GET"])
def manage_users(request):
    if not _require_admin(request):
        return redirect("adminpanel_gate")

    q = (request.GET.get("q") or "").strip()
    role = (request.GET.get("role") or "").strip()  # "", "DOCTOR", "PATIENT"
    fund = (request.GET.get("fund") or "").strip()

    users = User.objects.all()
    if q:
        users = users.filter(
            Q(username__icontains=q)
            | Q(first_name__icontains=q)
            | Q(last_name__icontains=q)
            | Q(email__icontains=q)
            | Q(national_id__icontains=q)
        )
    if role:
        users = users.filter(role=role)
    if fund:
        users = users.filter(health_fund=fund)

    users = users.order_by("role", "health_fund", "first_name", "last_name", "username")

    funds = (
        User.objects.exclude(health_fund__isnull=True)
        .exclude(health_fund="")
        .values_list("health_fund", flat=True)
        .distinct()
        .order_by("health_fund")
    )

    return render(
        request,
        "adminpanel/manage_users.html",
        {"users": users, "funds": funds, "q": q, "role": role, "fund": fund},
    )


@require_http_methods(["POST"])
def delete_user(request, pk: int):
    if not _require_admin(request):
        return redirect("adminpanel_gate")

    user = get_object_or_404(User, pk=pk)
    if request.user.is_authenticated and user.pk == request.user.pk:
        messages.error(request, "You cannot delete your own admin session user.")
        return redirect("adminpanel_manage_users")

    user.delete()
    messages.success(request, "User deleted.")
    return redirect("adminpanel_manage_users")


# --- doctors ---
@require_http_methods(["GET"])
def manage_doctors(request):
    if not _require_admin(request):
        return redirect("adminpanel_gate")

    fund = (request.GET.get("fund") or "").strip()

    doctors_qs = User.objects.filter(role="DOCTOR")
    if fund:
        doctors_qs = doctors_qs.filter(health_fund=fund)
    doctors_qs = doctors_qs.order_by("health_fund", "first_name", "last_name", "username")

    patient_counts = (
        User.objects.filter(role="PATIENT")
        .values("treating_doctor")
        .annotate(cnt=Count("id"))
    )
    count_map = {row["treating_doctor"]: row["cnt"] for row in patient_counts}

    doctors = []
    for d in doctors_qs:
        doctors.append(
            {
                "id": d.id,
                "username": d.username,
                "first_name": d.first_name,
                "last_name": d.last_name,
                "email": d.email,
                "health_fund": d.health_fund,
                "patients_assigned": count_map.get(d.id, 0),
            }
        )

    funds = (
        User.objects.filter(role="DOCTOR")
        .exclude(health_fund__isnull=True)
        .exclude(health_fund="")
        .values_list("health_fund", flat=True)
        .distinct()
        .order_by("health_fund")
    )

    return render(
        request,
        "adminpanel/manage_doctors.html",
        {"doctors": doctors, "funds": funds, "current_fund": fund},
    )


# --- funds overview ---
@require_http_methods(["GET"])
def manage_funds(request):
    if not _require_admin(request):
        return redirect("adminpanel_gate")

    stats = (
        User.objects.values("health_fund")
        .annotate(
            total=Count("id"),
            doctors=Count("id", filter=Q(role="DOCTOR")),
            patients=Count("id", filter=Q(role="PATIENT")),
        )
        .order_by("health_fund")
    )

    data = []
    for row in stats:
        hf = row["health_fund"] or "(Unspecified)"
        data.append(
            {
                "health_fund": hf,
                "total": row["total"],
                "doctors": row["doctors"],
                "patients": row["patients"],
            }
        )

    return render(request, "adminpanel/manage_funds.html", {"rows": data})


# --- Funds -> Doctors -> Patients nested cards ---
@require_http_methods(["GET"])
def funds_doctors_patients(request):
    if not _require_admin(request):
        return redirect("adminpanel_gate")

    funds = list(
        User.objects.exclude(health_fund__isnull=True)
        .exclude(health_fund="")
        .values_list("health_fund", flat=True)
        .distinct()
        .order_by("health_fund")
    )

    data = []
    for fund in funds:
        doctors = list(
            User.objects.filter(role="DOCTOR", health_fund=fund)
            .order_by("first_name", "last_name", "username")
        )
        doctor_cards = []
        for d in doctors:
            patients = list(
                User.objects.filter(role="PATIENT", treating_doctor=d)
                .order_by("first_name", "last_name", "username")
                .values(
                    "username",
                    "first_name",
                    "last_name",
                    "email",
                    "national_id",
                    "date_of_birth",
                    "health_fund",
                )
            )
            doctor_cards.append(
                {
                    "id": d.id,
                    "username": d.username,
                    "first_name": d.first_name,
                    "last_name": d.last_name,
                    "email": d.email,
                    "health_fund": d.health_fund,
                    "patients": patients,
                }
            )
        data.append({"health_fund": fund, "doctors": doctor_cards})

    return render(
        request,
        "adminpanel/funds_doctors_patients.html",
        {"funds_data": data},
    )


# --- HIPAA Audit (טבלה עם כל הפעולות) ---
@require_http_methods(["GET"])
def hipaa_audit(request):
    if not _require_admin(request):
        return redirect("adminpanel_gate")

    AuditLog = apps.get_model("adminpanel", "AuditLog")

    q = (request.GET.get("q") or "").strip()
    actor = (request.GET.get("actor") or "").strip()
    method = (request.GET.get("method") or "").strip()
    status_code = (request.GET.get("status_code") or "").strip()
    date_from = (request.GET.get("date_from") or "").strip()
    date_to = (request.GET.get("date_to") or "").strip()

    logs = AuditLog.objects.all()

    if q:
        logs = logs.filter(
            Q(path__icontains=q)
            | Q(action__icontains=q)
            | Q(body_json__icontains=q)
            | Q(query_string__icontains=q)
            | Q(ip__icontains=q)
            | Q(user_agent__icontains=q)
        )
    if actor:
        logs = logs.filter(Q(username__icontains=actor) | Q(user_id=actor))
    if method:
        logs = logs.filter(method=method)
    if status_code:
        try:
            sc_int = int(status_code)
            logs = logs.filter(status_code=sc_int)
        except ValueError:
            pass

    # תאריכים (YYYY-MM-DD) לפי השדה timestamp
    def parse_d(d):
        try:
            return datetime.strptime(d, "%Y-%m-%d")
        except Exception:
            return None

    df = parse_d(date_from)
    dt = parse_d(date_to)
    if df:
        logs = logs.filter(timestamp__date__gte=df.date())
    if dt:
        logs = logs.filter(timestamp__date__lte=dt.date())

    logs = logs.order_by("-timestamp")

    METHODS = ["GET", "POST", "PUT", "PATCH", "DELETE"]

    paginator = Paginator(logs, 25)
    page_obj = paginator.get_page(request.GET.get("page") or 1)

    return render(
        request,
        "adminpanel/hipaa.html",
        {
            "page_obj": page_obj,
            "q": q,
            "actor": actor,
            "current_method": method,
            "current_status_code": status_code,
            "date_from": date_from,
            "date_to": date_to,
            "METHODS": METHODS,
        },
    )
