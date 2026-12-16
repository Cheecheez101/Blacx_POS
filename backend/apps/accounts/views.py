from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import PasswordChangeView
from django.db import transaction
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import LoginForm
from .models import AccountAuditEvent, User
MAX_FAILED_LOGINS = 5
LOCKOUT_DURATION = timezone.timedelta(minutes=15)


def client_ip(request):
    return request.META.get("REMOTE_ADDR")


def record_audit(request, event_type, actor=None, target_user=None, metadata=None):
    AccountAuditEvent.objects.create(
        event_type=event_type,
        actor=actor,
        target_user=target_user,
        ip_address=client_ip(request),
        metadata=metadata or {},
    )


def login_view(request):
    if request.user.is_authenticated:
        return redirect("accounts:home")

    form = LoginForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        authenticated_user = form.get_user()
        with transaction.atomic():
            user = User.objects.select_for_update().get(pk=authenticated_user.pk)
            if user.is_login_locked():
                form.add_error(None, "Invalid username or password.")
                record_audit(
                    request,
                    AccountAuditEvent.EVENT_LOGIN_FAILED,
                    target_user=user,
                    metadata={"reason": "locked_account"},
                )
                return render(request, "accounts/login.html", {"form": form})

            user.failed_login_attempts = 0
            user.locked_until = None
            user.save(update_fields=["failed_login_attempts", "locked_until"])
            record_audit(
                request,
                AccountAuditEvent.EVENT_LOGIN_SUCCESS,
                actor=user,
                target_user=user,
            )
        login(request, user)
        next_url = request.POST.get("next") or request.GET.get("next", "")
        if next_url and url_has_allowed_host_and_scheme(
            next_url,
            allowed_hosts={request.get_host()},
            require_https=request.is_secure(),
        ):
            return redirect(next_url)
        return redirect("accounts:home")

    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        with transaction.atomic():
            try:
                user = User.objects.select_for_update().get(username=username)
            except User.DoesNotExist:
                user = None
            if user:
                if not user.is_active:
                    reason = "inactive_account"
                elif user.is_login_locked():
                    reason = "locked_account"
                else:
                    user.failed_login_attempts += 1
                    if user.failed_login_attempts >= MAX_FAILED_LOGINS:
                        user.locked_until = timezone.now() + LOCKOUT_DURATION
                    user.save(update_fields=["failed_login_attempts", "locked_until"])
                    reason = "invalid_credentials"
                record_audit(
                    request,
                    AccountAuditEvent.EVENT_LOGIN_FAILED,
                    target_user=user,
                    metadata={"reason": reason},
                )
            else:
                record_audit(
                    request,
                    AccountAuditEvent.EVENT_LOGIN_FAILED,
                    metadata={"reason": "unknown_username"},
                )

    return render(request, "accounts/login.html", {"form": form})


@login_required
def account_home(request):
    return render(request, "accounts/home.html")


@login_required
@require_POST
def logout_view(request):
    record_audit(
        request,
        AccountAuditEvent.EVENT_LOGOUT,
        actor=request.user,
        target_user=request.user,
    )
    logout(request)
    return redirect("accounts:login")


class PasswordChangeViewForUser(PasswordChangeView):
    template_name = "accounts/password_change.html"
    success_url = reverse_lazy("accounts:password-change-done")

    def form_valid(self, form):
        with transaction.atomic():
            response = super().form_valid(form)
            form.user.must_change_password = False
            form.user.save(update_fields=["must_change_password"])
            record_audit(
                self.request,
                AccountAuditEvent.EVENT_PASSWORD_CHANGED,
                actor=self.request.user,
                target_user=self.request.user,
            )
            return response


@login_required
def password_change_done(request):
    return render(request, "accounts/password_change_done.html")
