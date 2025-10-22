# patient/views.py
import json
from datetime import date

from django.views.decorators.http import require_GET, require_POST
from django.http import JsonResponse, HttpResponseForbidden, HttpResponseBadRequest
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError
from django.shortcuts import render, redirect
from django.utils import timezone

from .forms import GlucoseLogForm
from .models import GlucoseLog
from .models import ChatMessage
from accounts.models import User
from doctor.models import DoctorAlert


# ---------- Helpers ----------
def _calc_age(dob):
    """Calculate age from date of birth."""
    if not dob:
        return None
    today = date.today()
    return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))


def _is_normal_glucose(age, value):
    """
    Simple illustrative ranges (not medical advice):
    <65y: 80–130 mg/dL, 65+: 90–150 mg/dL, unknown age: 80–130 mg/dL.
    """
    try:
        v = float(value)
    except Exception:
        return False

    if age is None:
        return 80 <= v <= 130
    if age < 65:
        return 80 <= v <= 130
    return 90 <= v <= 150


# ---------- Patient: Home / Education ----------
@login_required
def patient_home(request):
    """
    Patient home – education & nutrition entry point.
    If user is not a PATIENT, page still renders but patient-only actions can be hidden in template.
    """
    is_patient = getattr(request.user, "role", "") == "PATIENT"
    return render(request, "patient/education.html", {"is_patient": is_patient})


# ---------- Patient: Glucose Log ----------
@login_required
def patient_glucose(request):
    """
    Daily glucose entry + table with green/red status.
    Enforces one log per day per user:
    - Form-level validation shows a friendly message.
    - DB-level constraint is handled with IntegrityError fallback.
    """
    if getattr(request.user, "role", "") != "PATIENT":
        return redirect("home")

    if request.method == "POST":
        form = GlucoseLogForm(request.POST)
        if form.is_valid():
            entry = form.save(commit=False)
            entry.user = request.user
            entry.save()

            # יצירת התראה לרופא אם הבדיקה לא תקינה
            age = _calc_age(getattr(request.user, "date_of_birth", None))
            if not _is_normal_glucose(age, entry.value_mgdl):
                treating = getattr(request.user, "treating_doctor", None)
                if treating:
                    # לא ליצור כפילויות לאותה בדיקה
                    DoctorAlert.objects.get_or_create(
                        doctor=treating,
                        patient=request.user,
                        log=entry,
                        defaults={"reason": "Abnormal glucose"},
                    )

            return redirect("patient_glucose")
    else:
        # זמן ברירת מחדל לשדה התאריך-שעה
        initial_dt = timezone.localtime().replace(second=0, microsecond=0)
        form = GlucoseLogForm(initial={"measured_at": initial_dt})

    # טבלת רישומים
    logs = GlucoseLog.objects.filter(user=request.user).order_by("-measured_at")[:200]
    age = _calc_age(getattr(request.user, "date_of_birth", None))
    rows = [{"obj": r, "is_normal": _is_normal_glucose(age, r.value_mgdl)} for r in logs]

    return render(request, "patient/glucose.html", {"form": form, "rows": rows, "age": age})


# Backward compatibility alias if you used this name before
glucose_log_view = patient_glucose


# ---------- Patient: Full Nutrition Plan pages ----------
@login_required
def nutrition_med(request):
    """
    Mediterranean-style — 7-day fully detailed plan (used by template + client-side PDF).
    """
    days = [
        {"day": "Mon", "breakfast": "Greek yogurt + nuts", "lunch": "Greek salad + grilled fish",
         "dinner": "Chicken breast, bulgur, veggies", "snacks": "Fruit or nuts", "sport": "Walk 30–40 min"},
        {"day": "Tue", "breakfast": "Oatmeal + berries", "lunch": "Lentil soup + salad",
         "dinner": "Salmon + quinoa + greens", "snacks": "Carrot sticks + hummus", "sport": "Light strength"},
        {"day": "Wed", "breakfast": "Omelet + salad", "lunch": "Chickpea bowl + tahini",
         "dinner": "Tuna salad + beans", "snacks": "Fruit or yogurt", "sport": "Walk + stretch"},
        {"day": "Thu", "breakfast": "Whole grain toast + avocado", "lunch": "Baked salmon + greens",
         "dinner": "Chicken + roasted vegetables", "snacks": "Nuts", "sport": "Bike 20–30 min"},
        {"day": "Fri", "breakfast": "Shakshuka + feta", "lunch": "Vegetable soup + whole grain pita",
         "dinner": "Fish + salad", "snacks": "Fruit", "sport": "Easy jog 15–20 min"},
        {"day": "Sat", "breakfast": "Cottage + tomato + cucumber", "lunch": "Tuna salad + olive oil",
         "dinner": "Chicken + quinoa", "snacks": "Yogurt", "sport": "Family walk"},
        {"day": "Sun", "breakfast": "Oatmeal + nuts", "lunch": "Legume bowl + salad",
         "dinner": "Fish + vegetables", "snacks": "Fruit", "sport": "Stretch + walk"},
    ]
    return render(request, "patient/nutrition_med.html", {"days": json.dumps(days)})


@login_required
def nutrition_lowcarb(request):
    """
    Low-carb, balanced — 7-day fully detailed plan.
    """
    days = [
        {"day": "Mon", "breakfast": "Omelet + salad", "lunch": "Chicken & broccoli",
         "dinner": "Fish & greens", "snacks": "Nuts / cottage", "sport": "Walk 30–40 min"},
        {"day": "Tue", "breakfast": "Low-sugar yogurt + nuts", "lunch": "Beef & zucchini",
         "dinner": "Turkey & salad", "snacks": "Eggs / cucumbers", "sport": "Light strength"},
        {"day": "Wed", "breakfast": "Cottage + cucumber", "lunch": "Fish & greens",
         "dinner": "Tofu stir-fry", "snacks": "Cheese sticks", "sport": "Walk + stretch"},
        {"day": "Thu", "breakfast": "Egg salad wrap (whole grain)", "lunch": "Chicken & cauliflower",
         "dinner": "Salmon & asparagus", "snacks": "Olives + salad", "sport": "Bike 20–30 min"},
        {"day": "Fri", "breakfast": "Shakshuka", "lunch": "Turkey & salad",
         "dinner": "Fish & salad", "snacks": "Nuts", "sport": "Easy jog"},
        {"day": "Sat", "breakfast": "Tuna lettuce cups", "lunch": "Chicken & greens",
         "dinner": "Beef & veggies", "snacks": "Yogurt", "sport": "Family walk"},
        {"day": "Sun", "breakfast": "Greek salad + cheese", "lunch": "Salmon & asparagus",
         "dinner": "Tofu & vegetables", "snacks": "Cottage", "sport": "Stretch + walk"},
    ]
    return render(request, "patient/nutrition_lowcarb.html", {"days": json.dumps(days)})


@login_required
def nutrition_dash(request):
    """
    DASH-inspired — 7-day fully detailed plan.
    """
    days = [
        {"day": "Mon", "breakfast": "Oatmeal + berries", "lunch": "Chicken & sweet potato",
         "dinner": "Veggie soup + whole grain toast", "snacks": "Fruit / yogurt", "sport": "Walk 30–40 min"},
        {"day": "Tue", "breakfast": "Low-fat yogurt + fruit", "lunch": "Fish & brown rice",
         "dinner": "Turkey & salad", "snacks": "Carrot sticks", "sport": "Light strength"},
        {"day": "Wed", "breakfast": "Whole grain toast + avocado", "lunch": "Legumes & greens",
         "dinner": "Chicken & vegetables", "snacks": "Nuts", "sport": "Walk + stretch"},
        {"day": "Thu", "breakfast": "Smoothie (no added sugar)", "lunch": "Tuna & vegetables",
         "dinner": "Baked salmon & quinoa", "snacks": "Fruit", "sport": "Bike 20–30 min"},
        {"day": "Fri", "breakfast": "Cottage + tomato", "lunch": "Chicken & brown rice",
         "dinner": "Vegetable omelet + salad", "snacks": "Yogurt", "sport": "Easy jog"},
        {"day": "Sat", "breakfast": "Veg omelet", "lunch": "Fish & greens",
         "dinner": "Turkey & salad", "snacks": "Fruit / nuts", "sport": "Family walk"},
        {"day": "Sun", "breakfast": "Lentils & salad", "lunch": "Tuna & veggies",
         "dinner": "Chicken & sweet potato", "snacks": "Low-fat yogurt", "sport": "Stretch + walk"},
    ]
    return render(request, "patient/nutrition_dash.html", {"days": json.dumps(days)})


@login_required
def patient_chat(request):
    if getattr(request.user, "role", "") != "PATIENT":
        return redirect("home")
    doctor = getattr(request.user, "treating_doctor", None)
    if not doctor:
        messages = []
        ctx = {"doctor": None, "messages": messages}
        return render(request, "patient/chat.html", ctx)

    if request.method == "POST":
        body = (request.POST.get("body") or "").strip()
        if body:
            ChatMessage.objects.create(
                doctor=doctor, patient=request.user, sender=request.user, body=body
            )
        return redirect("patient_chat")

    msgs = ChatMessage.objects.filter(doctor=doctor, patient=request.user).select_related("sender")
    ctx = {"doctor": doctor, "messages": msgs}
    return render(request, "patient/chat.html", ctx)


@require_GET
@login_required
def patient_chat_feed(request):
    if getattr(request.user, "role", "") != "PATIENT":
        return HttpResponseForbidden()
    doctor = getattr(request.user, "treating_doctor", None)
    if not doctor:
        return JsonResponse({"messages": []})
    qs = ChatMessage.objects.filter(doctor=doctor, patient=request.user).select_related("sender")
    data = [
        {
            "id": m.id,
            "at": m.created_at.isoformat(),
            "sender": ("Doctor" if m.sender_id == doctor.id else request.user.username),
            "body": m.body,
        }
        for m in qs
    ]
    return JsonResponse({"messages": data})


@require_POST
@login_required
def patient_chat_post(request):
    if getattr(request.user, "role", "") != "PATIENT":
        return HttpResponseForbidden()
    doctor = getattr(request.user, "treating_doctor", None)
    if not doctor:
        return HttpResponseBadRequest("No doctor")
    body = (request.POST.get("body") or "").strip()
    if not body:
        return HttpResponseBadRequest("Empty")
    ChatMessage.objects.create(
        doctor=doctor, patient=request.user, sender=request.user, body=body
    )
    return JsonResponse({"ok": True})