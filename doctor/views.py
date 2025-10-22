# doctor/views.py
from datetime import date

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Max, Q
from django.http import JsonResponse, HttpResponseBadRequest, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST

from accounts.models import User
from patient.models import GlucoseLog, ChatMessage
from .models import DoctorAlert  # <- חשוב


# ---------- helpers ----------
def _calc_age(dob):
    if not dob:
        return None
    today = date.today()
    return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))


def _theme_class_for_fund(code: str) -> str:
    code = (code or "").lower()
    if code in ("clalit", "כללית"):
        return "theme-clalit"
    if code in ("maccabi", "מכבי"):
        return "theme-maccabi"
    if code in ("meuhedet", "מאוחדת"):
        return "theme-meuhedet"
    if code in ("leumit", "לאומית"):
        return "theme-leumit"
    return "theme-generic"


# ---------- doctor home ----------
@login_required
def doctor_home(request):
    if getattr(request.user, "role", "") != "DOCTOR":
        return redirect("home")

    fund_code = getattr(request.user, "health_fund", None)
    theme_class = _theme_class_for_fund(fund_code)

    # Filters (name/username + age range) - נשמר בדיוק כפי שסיכמנו
    q = (request.GET.get("q") or "").strip()
    age_min = request.GET.get("age_min") or ""
    age_max = request.GET.get("age_max") or ""

    base_patients = User.objects.filter(role="PATIENT", treating_doctor=request.user).only(
        "id", "first_name", "last_name", "username", "date_of_birth"
    )

    if q:
        base_patients = base_patients.filter(
            Q(first_name__icontains=q) | Q(last_name__icontains=q) | Q(username__icontains=q)
        )

    def _ok_age(u):
        age = _calc_age(getattr(u, "date_of_birth", None))
        if age is None:
            return False if (age_min or age_max) else True
        if age_min and age < int(age_min):
            return False
        if age_max and age > int(age_max):
            return False
        return True

    patients_qs = [u for u in base_patients if _ok_age(u)]

    last_logs = (
        GlucoseLog.objects.filter(user__in=patients_qs)
        .values("user_id")
        .annotate(last_dt=Max("measured_at"))
    )
    last_dt_map = {row["user_id"]: row["last_dt"] for row in last_logs}
    last_value_map = {}
    if last_dt_map:
        latest_pairs = GlucoseLog.objects.filter(
            user_id__in=last_dt_map.keys(), measured_at__in=last_dt_map.values()
        )
        for r in latest_pairs:
            last_value_map[r.user_id] = r.value_mgdl

    patients = []
    for p in patients_qs:
        patients.append(
            {
                "id": p.id,
                "name": (p.first_name or p.username) + (f" {p.last_name}" if p.last_name else ""),
                "age": _calc_age(getattr(p, "date_of_birth", None)),
                "last_dt": last_dt_map.get(p.id),
                "last_value": last_value_map.get(p.id),
            }
        )

    guidance = {
        "pediatrics": [
            "Empower family routines; monitor growth & psychosocial aspects.",
            "Avoid sugary beverages; teach label reading.",
            "Discuss sick-day rules and hypoglycemia safety.",
        ],
        "adults": [
            "Reinforce lifestyle anchors (sleep, movement, nutrition).",
            "Address cardiometabolic risk factors and meds adherence.",
            "Agree on realistic SMBG/CGM targets and logging.",
        ],
        "seniors": [
            "Individualize glycemic targets to comorbidities/fall risk.",
            "Simplify regimens; check cognition and vision barriers.",
            "Prioritize avoidance of hypoglycemia.",
        ],
        "general": [
            "Shared decision-making and motivational interviewing.",
            "Screen depression, nutrition risk, and complications.",
            "Document plan; schedule follow-up with clear goals.",
        ],
    }

    quick_refs = [
        {
            "title": "Hypoglycemia (suspected)",
            "points": [
                "15–20 g fast-acting carbs → recheck in 15 min.",
                "If <70 mg/dL persists → repeat; counsel prevention.",
                "Review meds, meal timing, and activity.",
            ],
        },
        {
            "title": "Sick-day basics",
            "points": [
                "Hydration; more frequent glucose/ketone checks.",
                "Hold/adjust meds per protocol; red flags for ER.",
                "Written instructions for home.",
            ],
        },
        {
            "title": "Lifestyle anchors",
            "points": [
                "Plate method; fiber & protein at each meal.",
                "150+ min/week movement if safe; resistance 2–3×/wk.",
                "Consistent sleep/wake & stress tools.",
            ],
        },
    ]

    ctx = {
        "fund_code": fund_code or "generic",
        "theme_class": theme_class,
        "guidance": guidance,
        "quick_refs": quick_refs,
        "patients": patients,
        "q": q,
        "age_min": age_min,
        "age_max": age_max,
    }
    return render(request, "doctor/home.html", ctx)


# ---------- doctor: patient detail + chat ----------
@login_required
def doctor_patient_detail(request, user_id: int):
    if getattr(request.user, "role", "") != "DOCTOR":
        return redirect("home")

    patient = get_object_or_404(User, id=user_id, role="PATIENT")

    # ensure the patient belongs to this doctor
    if getattr(patient, "treating_doctor_id", None) != request.user.id:
        messages.error(request, "You are not assigned to this patient.")
        return redirect("doctor_home")

    # post new chat message from doctor
    if request.method == "POST":
        body = (request.POST.get("body") or "").strip()
        if body:
            ChatMessage.objects.create(
                doctor=request.user, patient=patient, sender=request.user, body=body
            )
        return redirect("doctor_patient_detail", user_id=patient.id)

    logs = (
        GlucoseLog.objects.filter(user=patient)
        .order_by("-measured_at")
        .values("measured_at", "value_mgdl", "note")
    )
    msgs = ChatMessage.objects.filter(doctor=request.user, patient=patient).select_related("sender")

    ctx = {
        "patient": patient,
        "age": _calc_age(getattr(patient, "date_of_birth", None)),
        "logs": logs,
        "messages": msgs,
    }
    return render(request, "doctor/patient_detail.html", ctx)


# -------- chat feed/post (doctor side) --------
@require_GET
@login_required
def doctor_chat_feed(request, user_id: int):
    if getattr(request.user, "role", "") != "DOCTOR":
        return HttpResponseForbidden()
    patient = get_object_or_404(User, id=user_id, role="PATIENT")
    if getattr(patient, "treating_doctor_id", None) != request.user.id:
        return HttpResponseForbidden()
    qs = ChatMessage.objects.filter(doctor=request.user, patient=patient).select_related("sender")
    data = [
        {
            "id": m.id,
            "at": m.created_at.isoformat(),
            "sender": ("Doctor" if m.sender_id == request.user.id else patient.username),
            "body": m.body,
        }
        for m in qs
    ]
    return JsonResponse({"messages": data})


@require_POST
@login_required
def doctor_chat_post(request, user_id: int):
    if getattr(request.user, "role", "") != "DOCTOR":
        return HttpResponseForbidden()
    patient = get_object_or_404(User, id=user_id, role="PATIENT")
    if getattr(patient, "treating_doctor_id", None) != request.user.id:
        return HttpResponseForbidden()
    body = (request.POST.get("body") or "").strip()
    if not body:
        return HttpResponseBadRequest("Empty")
    ChatMessage.objects.create(
        doctor=request.user, patient=patient, sender=request.user, body=body
    )
    return JsonResponse({"ok": True})


# -------- alerts (feed + mark-read) --------
@require_GET
@login_required
def doctor_alerts_feed(request):
    """Return unread alerts for the logged-in doctor as JSON."""
    if getattr(request.user, "role", "") != "DOCTOR":
        return HttpResponseForbidden()

    alerts = (
        DoctorAlert.objects.filter(doctor=request.user, is_read=False)
        .select_related("patient")
        .order_by("-created_at")[:50]
    )

    def _format_message(a: DoctorAlert) -> str:
        # לא משתמשים בשדה severity שאינו קיים אצלך
        val = getattr(a, "value_mgdl", None)
        at = getattr(a, "measured_at", None)
        parts = []
        if val is not None:
            parts.append(f"{val} mg/dL")
        if at:
            parts.append(at.strftime("at %Y-%m-%d %H:%M"))
        msg = "Abnormal glucose"
        if parts:
            msg += " " + " ".join(parts)
        return msg

    data = [
        {
            "id": a.id,
            "patient": (a.patient.first_name or a.patient.username),
            "created_at": a.created_at.isoformat(),
            "message": _format_message(a),
            "is_read": a.is_read,
        }
        for a in alerts
    ]
    return JsonResponse({"alerts": data})


@require_POST
@login_required
def doctor_alerts_mark_read(request, alert_id: int):
    if getattr(request.user, "role", "") != "DOCTOR":
        return HttpResponseForbidden()
    alert = get_object_or_404(DoctorAlert, id=alert_id, doctor=request.user)
    alert.is_read = True
    alert.save(update_fields=["is_read"])
    return JsonResponse({"ok": True})