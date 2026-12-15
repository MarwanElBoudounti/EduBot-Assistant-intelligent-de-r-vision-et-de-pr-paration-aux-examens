from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model, login, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import translation
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_http_methods, require_POST

from accounts.forms import (
    ProfileForm,
    RegisterForm,
    RoleForm,
    StyledAuthenticationForm,
    StyledPasswordChangeForm,
)
from accounts.models import UserProfile
from core.access import ADMIN, is_admin

User = get_user_model()


@require_http_methods(["GET", "POST"])
def login_view(request):
    if request.user.is_authenticated:
        return redirect("core:dashboard")
    form = StyledAuthenticationForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.get_user()
        login(request, user)
        next_url = request.POST.get("next") or request.GET.get("next")
        if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
            response = redirect(next_url)
        else:
            response = redirect("core:dashboard")
        return _remember_language(response, user)
    return render(request, "accounts/login.html", {"form": form})


@require_http_methods(["GET", "POST"])
def register_view(request):
    if request.user.is_authenticated:
        return redirect("core:dashboard")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        return _remember_language(redirect("core:dashboard"), user)
    return render(request, "accounts/register.html", {"form": form})


@login_required
@require_http_methods(["GET", "POST"])
def profile_view(request):
    profile = request.user.profile
    form = ProfileForm(instance=profile)
    password_form = StyledPasswordChangeForm(request.user)
    if request.method == "POST" and request.POST.get("action") == "password":
        password_form = StyledPasswordChangeForm(request.user, request.POST)
        if password_form.is_valid():
            user = password_form.save()
            update_session_auth_hash(request, user)
            messages.success(request, "Mot de passe mis à jour.")
            return redirect("accounts:profile")
    elif request.method == "POST":
        form = ProfileForm(request.POST, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, "Profil mis à jour.")
            return _remember_language(redirect("accounts:profile"), request.user)
    return render(
        request,
        "accounts/profile.html",
        {"form": form, "password_form": password_form},
    )


@login_required
def user_list(request):
    if not is_admin(request.user):
        raise PermissionDenied
    users = User.objects.select_related("profile").order_by("username")
    return render(request, "accounts/users.html", {"users": users})


@login_required
@require_POST
def user_role(request, user_id):
    if not is_admin(request.user):
        raise PermissionDenied
    target = get_object_or_404(User.objects.select_related("profile"), pk=user_id)
    form = RoleForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Rôle invalide.")
        return redirect("accounts:users")
    new_role = form.cleaned_data["role"]
    if target.is_superuser and new_role != ADMIN:
        messages.error(request, "Le superutilisateur reste administrateur.")
        return redirect("accounts:users")
    if target.pk == request.user.pk and new_role != ADMIN:
        messages.error(request, "Vous ne pouvez pas retirer votre propre rôle d'administrateur.")
        return redirect("accounts:users")
    remaining_admins = UserProfile.objects.filter(role=ADMIN).exclude(user=target).count()
    if target.profile.role == ADMIN and new_role != ADMIN and remaining_admins == 0:
        messages.error(request, "Le dernier administrateur ne peut pas être rétrogradé.")
        return redirect("accounts:users")
    target.profile.role = new_role
    target.profile.save()
    active = form.cleaned_data["is_active"]
    if target.pk == request.user.pk and not active:
        messages.error(request, "Vous ne pouvez pas désactiver votre propre compte.")
        return redirect("accounts:users")
    if target.is_active != active:
        target.is_active = active
        target.save(update_fields=["is_active"])
    messages.success(request, "Utilisateur mis à jour.")
    return redirect("accounts:users")


def _remember_language(response, user):
    language = getattr(getattr(user, "profile", None), "preferred_language", "fr")
    translation.activate(language)
    response.set_cookie(
        settings.LANGUAGE_COOKIE_NAME,
        language,
        max_age=settings.LANGUAGE_COOKIE_AGE,
        path=settings.LANGUAGE_COOKIE_PATH,
        samesite=settings.LANGUAGE_COOKIE_SAMESITE,
    )
    return response
