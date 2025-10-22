from django.shortcuts import render, redirect
from django.http import HttpResponse, JsonResponse
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods

from .forms import RegisterForm, LoginForm, ProfileForm
from .models import User


# ===== Home =====
def home_view(request):
    return render(request, 'accounts/home.html')


# ===== Favicon (dev only) =====
def favicon_view(request):
    return HttpResponse(b'', content_type='image/x-icon')


# ===== Register =====
@require_http_methods(["GET", "POST"])
def register_view(request):
    form = RegisterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        messages.success(request, 'Account created. Please log in.')
        return redirect('login')
    return render(request, 'accounts/register.html', {'form': form})


# ===== Login =====
@require_http_methods(["GET", "POST"])
def login_view(request):
    """
    Login view — מפנה את המשתמש לעמוד הבית לפי התפקיד (role).
    PATIENT -> patient_home
    DOCTOR  -> doctor_home
    ADMIN   -> adminpanel_home
    אחרת    -> home
    """
    form = LoginForm(request.POST or None)

    if request.method == "POST":
        if form.is_valid():
            username = form.cleaned_data.get("username")
            password = form.cleaned_data.get("password")

            user = authenticate(request, username=username, password=password)
            if user is not None:
                login(request, user)

                # ✅ הפניה אוטומטית לפי תפקיד
                if hasattr(user, "role"):
                    role = user.role.upper()
                    if role == "PATIENT":
                        return redirect("patient_home")
                    elif role == "DOCTOR":
                        return redirect("doctor_home")
                    elif role == "ADMIN":
                        return redirect("adminpanel_home")

                # ברירת מחדל אם אין role
                return redirect("home")
            else:
                messages.error(request, "שם משתמש או סיסמה שגויים.")

    return render(request, "accounts/login.html", {"form": form})

# ===== Logout (POST only) =====
@require_http_methods(["POST"])
def logout_view(request):
    logout(request)
    messages.info(request, 'Logged out.')
    return redirect('home')


# ===== Profile =====
@login_required
@require_http_methods(["GET", "POST"])
def profile_view(request):
    if request.method == 'POST':
        form = ProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated.')
            return redirect('profile')
    else:
        form = ProfileForm(instance=request.user)
    return render(request, 'accounts/profile.html', {'form': form})


# ===== AJAX: Doctors by Health Fund (PUBLIC GET for register page) =====
@require_http_methods(["GET"])
def ajax_doctors_by_fund(request):
    """
    Returns doctors that belong to the given health fund.
    Your model uses role as string ('DOCTOR' / 'PATIENT') and health_fund as text.
    """
    fund = (request.GET.get('fund') or '').strip()
    doctors = []
    if fund:
        qs = User.objects.filter(role='DOCTOR', health_fund=fund).order_by('first_name', 'last_name', 'username')
        for u in qs:
            name = (f"{u.first_name} {u.last_name}").strip() or u.username
            doctors.append({'id': u.id, 'name': name})
    return JsonResponse({'doctors': doctors})
