from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.models import Group
from django.db import transaction
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render

from apps.accounts.models import AccountAuditEvent
from .forms import EmployeeCreateForm, EmployeeUpdateForm, ROLE_NAMES
from .models import Employee


def audit_employee(request, event_type, actor, target_user, metadata=None):
    from apps.accounts.views import record_audit

    record_audit(
        request,
        event_type,
        actor=actor,
        target_user=target_user,
        metadata=metadata or {},
    )


@login_required
@permission_required("employees.view_employee", raise_exception=True)
def employee_list(request):
    employees = Employee.objects.select_related("user").all()
    return render(request, "employees/list.html", {"employees": employees})


@login_required
@permission_required("employees.add_employee", raise_exception=True)
def employee_create(request):
    form = EmployeeCreateForm(request.POST or None, request_user=request.user)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            User = get_user_model()
            user = User.objects.create_user(
                username=form.cleaned_data["username"],
                password=form.cleaned_data["password"],
                email=form.cleaned_data["email"],
                is_active=form.cleaned_data["is_active"],
            )
            employee = Employee.objects.create(
                user=user,
                full_name=form.cleaned_data["full_name"],
                phone=form.cleaned_data["phone"],
                created_by=request.user,
                modified_by=request.user,
            )
            role = Group.objects.get(name=form.cleaned_data["role"])
            user.groups.set([role])
            audit_employee(
                request,
                AccountAuditEvent.EVENT_ACCOUNT_CREATED,
                request.user,
                user,
                {"role": role.name},
            )
            if not user.is_active:
                audit_employee(
                    request,
                    AccountAuditEvent.EVENT_ACCOUNT_DEACTIVATED,
                    request.user,
                    user,
                )
        return redirect("employees:list")
    return render(request, "employees/form.html", {"form": form, "title": "Create employee"})


@login_required
@permission_required("employees.change_employee", raise_exception=True)
def employee_update(request, pk):
    employee = get_object_or_404(Employee.objects.select_related("user"), pk=pk)
    if (
        not request.user.has_perm("employees.manage_employee_permissions")
        and employee.user.groups.filter(name__in=("Owner", "Manager")).exists()
    ):
        return HttpResponseForbidden()
    old_values = {
        "full_name": employee.full_name,
        "phone": employee.phone,
        "username": employee.user.username,
        "email": employee.user.email,
        "is_active": employee.user.is_active,
    }
    form = EmployeeUpdateForm(
        request.POST or None,
        instance=employee,
        request_user=request.user,
    )
    if request.method == "POST" and form.is_valid():
        new_values = {
            "full_name": form.cleaned_data["full_name"],
            "phone": form.cleaned_data["phone"],
            "username": form.cleaned_data["username"],
            "email": form.cleaned_data["email"],
            "is_active": form.cleaned_data["is_active"],
        }
        changes = {
            field: {"old": old_value, "new": new_values[field]}
            for field, old_value in old_values.items()
            if old_value != new_values[field]
        }
        old_active = employee.user.is_active
        old_role = employee.user.groups.filter(name__in=ROLE_NAMES).values_list(
            "name", flat=True
        ).first()
        with transaction.atomic():
            employee.full_name = form.cleaned_data["full_name"]
            employee.phone = form.cleaned_data["phone"]
            employee.modified_by = request.user
            employee.save(update_fields=["full_name", "phone", "modified_by", "updated_at"])

            employee.user.username = form.cleaned_data["username"]
            employee.user.email = form.cleaned_data["email"]
            employee.user.is_active = form.cleaned_data["is_active"]
            employee.user.save(update_fields=["username", "email", "is_active"])

            role = Group.objects.get(name=form.cleaned_data["role"])
            employee.user.groups.set([role])

            audit_employee(
                request,
                AccountAuditEvent.EVENT_ACCOUNT_MODIFIED,
                request.user,
                employee.user,
                {"changes": changes},
            )
            if old_active != employee.user.is_active:
                audit_employee(
                    request,
                    AccountAuditEvent.EVENT_ACCOUNT_ACTIVATED
                    if employee.user.is_active
                    else AccountAuditEvent.EVENT_ACCOUNT_DEACTIVATED,
                    request.user,
                    employee.user,
                )
            if old_role != role.name:
                audit_employee(
                    request,
                    AccountAuditEvent.EVENT_PERMISSION_CHANGED,
                    request.user,
                    employee.user,
                    {"old_role": old_role, "new_role": role.name},
                )
        return redirect("employees:list")
    return render(
        request,
        "employees/form.html",
        {"form": form, "title": "Modify employee", "employee": employee},
    )
