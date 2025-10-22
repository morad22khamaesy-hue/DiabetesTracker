# assistant/views.py
from __future__ import annotations

from datetime import timedelta
from typing import List, Tuple

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponseBadRequest
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from .models import AssistantMessage

# If you track glucose logs in the patient app:
try:
    from patient.models import GlucoseLog
except Exception:
    GlucoseLog = None  # type: ignore


# -------------------------
# Small helpers (English)
# -------------------------
def _clean_question(q: str) -> str:
    return (q or "").strip()


def _recent_glucose_stats(user) -> dict:
    """
    Look at the last 14 days of glucose logs and compute basic stats
    to support 'justified' answers. If there are no logs, return empty.
    """
    if GlucoseLog is None:
        return {}

    now = timezone.now()
    since = now - timedelta(days=14)
    qs = (
        GlucoseLog.objects.filter(user=user, measured_at__gte=since)
        .order_by("-measured_at")
        .values("value_mgdl", "measured_at", "note")
    )

    values: List[float] = []
    latest_pair: Tuple[float, str] | None = None
    hi = None
    lo = None
    last_24: List[float] = []

    for idx, r in enumerate(qs):
        v = float(r["value_mgdl"])
        values.append(v)
        if idx == 0:
            latest_pair = (v, r["measured_at"].strftime("%Y-%m-%d %H:%M"))
        if hi is None or v > hi:
            hi = v
        if lo is None or v < lo:
            lo = v
        if r["measured_at"] >= now - timedelta(hours=24):
            last_24.append(v)

    if not values:
        return {}

    avg = sum(values) / len(values)
    trend = None
    if len(values) >= 4:
        # naive trend: compare median of recent quarter vs older quarter
        q_len = max(1, len(values) // 4)
        recent_chunk = values[:q_len]
        older_chunk = values[-q_len:]
        recent_avg = sum(recent_chunk) / len(recent_chunk)
        older_avg = sum(older_chunk) / len(older_chunk)
        if recent_avg - older_avg > 8:
            trend = "rising"
        elif older_avg - recent_avg > 8:
            trend = "falling"
        else:
            trend = "stable"

    return {
        "count": len(values),
        "avg": round(avg, 1),
        "min": round(lo or 0, 1),
        "max": round(hi or 0, 1),
        "latest": latest_pair,  # (value, when_str)
        "last24_count": len(last_24),
        "trend": trend,  # rising/falling/stable/None
    }


def _safe_target_range(user) -> Tuple[float, float]:
    """
    A generic fasting/pre-meal target range for educational purposes only.
    Adjust as you wish or load from user profile later.
    """
    return (80.0, 130.0)


def _justify_using_stats(stats: dict) -> str:
    lines: List[str] = []
    if not stats:
        return "No recent glucose data found for the last 14 days."

    if stats.get("latest"):
        v, when = stats["latest"]
        lines.append(f"Latest reading: {v} mg/dL at {when}.")

    lines.append(
        f"Last 14 days — average: {stats['avg']} mg/dL (min {stats['min']}, max {stats['max']}, n={stats['count']})."
    )
    if stats.get("trend"):
        lines.append(f"Trend over time looks {stats['trend']} (simple moving comparison).")
    if stats.get("last24_count", 0) > 0:
        lines.append(f"{stats['last24_count']} reading(s) within the last 24 hours.")
    return " ".join(lines)


def _answer_glucose_question(q: str, user) -> str:
    stats = _recent_glucose_stats(user)
    lo, hi = _safe_target_range(user)

    if not stats:
        body = (
            "Here’s how to think about glucose values: for many people with diabetes, "
            f"a common pre-meal target is roughly {int(lo)}–{int(hi)} mg/dL (educational only). "
            "I can’t see any recent readings for you yet. Try logging a few measurements, and I’ll analyze them."
        )
        why = _justify_using_stats(stats)
        return f"{body}\n\nWhy I’m saying this:\n• {why}\n• Generic educational target window used."

    latest = stats.get("latest")
    latest_str = ""
    if latest:
        latest_val = latest[0]
        if latest_val < lo:
            latest_str = (
                f"Your latest reading ({latest_val} mg/dL) is below a common pre-meal target "
                f"({int(lo)}–{int(hi)} mg/dL). Consider having fast-acting carbs if you feel symptoms of hypoglycemia. "
                "If low values repeat, discuss your regimen with your clinician."
            )
        elif latest_val > hi:
            latest_str = (
                f"Your latest reading ({latest_val} mg/dL) is above a common pre-meal target "
                f"({int(lo)}–{int(hi)} mg/dL). You might review recent meals, activity, illness, or missed meds. "
                "If highs persist, consult your clinician for adjustments."
            )
        else:
            latest_str = (
                f"Your latest reading ({latest_val} mg/dL) sits within a typical pre-meal target window. "
                "Keep logging so trends remain visible."
            )
    else:
        latest_str = "Keep logging readings so I can highlight specific outliers."

    advice = (
        "General pointers (educational only): focus on consistent meal timing, fiber + protein with carbs, "
        "and regular activity if approved. Track how meals affect your readings 1–2 hours after eating."
    )
    why = _justify_using_stats(stats)
    return f"{latest_str}\n\n{advice}\n\nWhy I’m saying this:\n• {why}\n• Compared against a generic educational target window."


def _answer_lifestyle(q: str, user) -> str:
    stats = _recent_glucose_stats(user)
    lo, hi = _safe_target_range(user)

    guidance = (
        "Balanced meals (plate method), prioritize fiber and lean protein, keep hydrated, "
        "sleep regularly, and add light-to-moderate activity if cleared by your clinician. "
        "Log pre-meal and ~2-hour post-meal readings to see how specific foods affect you."
    )
    why = _justify_using_stats(stats)
    extra = ""
    if stats and stats["avg"] > hi:
        extra = (
            "\n\nBased on your recent average being on the higher side, "
            "tightening carbohydrate portions and spreading carbs across meals may help. "
            "If persistently high, talk to your clinician."
        )
    elif stats and stats["avg"] < lo:
        extra = (
            "\n\nYour recent average looks low. Please watch for hypo symptoms and discuss medication timing/doses "
            "with your clinician if this keeps happening."
        )
    return f"{guidance}{extra}\n\nWhy I’m saying this:\n• {why or 'No recent personal data available.'}"


def _generic_answer(q: str, user) -> str:
    stats = _recent_glucose_stats(user)
    why = _justify_using_stats(stats)
    body = (
        "I’m an educational assistant focused on diabetes self-management basics. "
        "I can help you interpret patterns in your recent glucose logs, discuss meal timing & composition, "
        "and suggest discussion points for your next clinical visit. "
        "If this is urgent or you feel unwell, please contact your clinician or local emergency services."
    )
    return f"{body}\n\nWhy I’m saying this:\n• {why or 'No recent personal data available.'}"


def _route_and_answer(q: str, user) -> str:
    q_low = q.lower()

    if any(k in q_low for k in ["glucose", "sugar", "reading", "mg/dl", "mgdl", "value", "high", "low"]):
        return _answer_glucose_question(q, user)

    if any(k in q_low for k in ["diet", "food", "meal", "nutrition", "exercise", "activity", "lifestyle"]):
        return _answer_lifestyle(q, user)

    return _generic_answer(q, user)


# -------------------------
# Views
# -------------------------
@login_required
def home(request):
    """
    Renders the assistant page, and injects a back link per role.
    """
    role = getattr(request.user, "role", "")
    back_url = None
    if role == "PATIENT":
        back_url = "patient_home"
    elif role == "DOCTOR":
        back_url = "doctor_home"
    else:
        back_url = "home"

    return render(request, "assistant/home.html", {"back_url_name": back_url})


@require_GET
@login_required
def feed(request):
    """
    Returns the last 50 messages for the current user.
    """
    msgs = AssistantMessage.objects.filter(user=request.user).order_by("-created_at")[:50]
    data = [
        {
            "id": m.id,
            "role": m.role,
            "text": m.text,
            "at": m.created_at.isoformat(),
        }
        for m in reversed(list(msgs))
    ]
    return JsonResponse({"messages": data})


@require_POST
@login_required
def send(request):
    """
    Accepts 'q' (the user message), saves it, generates a reasoned assistant reply,
    saves the reply, and returns {'ok': True}.
    """
    q = _clean_question(request.POST.get("q", ""))
    if not q:
        return HttpResponseBadRequest("Missing 'q'")

    AssistantMessage.objects.create(user=request.user, role=AssistantMessage.ROLE_USER, text=q)
    reply = _route_and_answer(q, request.user)
    AssistantMessage.objects.create(
        user=request.user,
        role=AssistantMessage.ROLE_ASSISTANT,
        text=reply,
    )
    return JsonResponse({"ok": True})


@require_POST
@login_required
def clear(request):
    """
    Deletes all assistant messages for the current user.
    """
    AssistantMessage.objects.filter(user=request.user).delete()
    return JsonResponse({"ok": True})
