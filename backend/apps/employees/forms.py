from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password

from .models import Employee


ROLE_NAMES = ("Owner", "Manager", "Bartender", "Waiter")
NON_ADMIN_ROLE_NAMES = ("Bartender", "Waiter")


class EmployeeCreateForm(forms.ModelForm):
    username = forms.CharField(max_length=150)
    password = forms.CharField(widget=forms.PasswordInput)
    confirm_password = forms.CharField(widget=forms.PasswordInput)
    email = forms.EmailField(required=False)
    role = forms.ChoiceField(
        label="System access role",
        help_text="Operational duties are assigned separately by shift.",
    )
    is_active = forms.BooleanField(required=False, initial=True)

    class Meta:
        model = Employee
        fields = ["full_name", "phone"]

    def __init__(self, *args, request_user, **kwargs):
        super().__init__(*args, **kwargs)
        role_names = (
            ROLE_NAMES
            if request_user.has_perm("employees.manage_employee_permissions")
            else NON_ADMIN_ROLE_NAMES
        )
        self.fields["role"].choices = [(name, name) for name in role_names]

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if get_user_model().objects.filter(username=username).exists():
            raise forms.ValidationError("An account with this username already exists.")
        return username

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        confirm_password = cleaned_data.get("confirm_password")
        if password and confirm_password and password != confirm_password:
            self.add_error("confirm_password", "The passwords do not match.")
        if password:
            User = get_user_model()
            candidate = User(
                username=cleaned_data.get("username", ""),
                email=cleaned_data.get("email", ""),
            )
            validate_password(password, user=candidate)
        return cleaned_data


class EmployeeUpdateForm(forms.ModelForm):
    username = forms.CharField(max_length=150)
    email = forms.EmailField(required=False)
    role = forms.ChoiceField(
        label="System access role",
        help_text="Operational duties are assigned separately by shift.",
    )
    is_active = forms.BooleanField(required=False)

    class Meta:
        model = Employee
        fields = ["full_name", "phone"]

    def __init__(self, *args, request_user, **kwargs):
        super().__init__(*args, **kwargs)
        role_names = (
            ROLE_NAMES
            if request_user.has_perm("employees.manage_employee_permissions")
            else NON_ADMIN_ROLE_NAMES
        )
        self.fields["role"].choices = [(name, name) for name in role_names]
        if self.instance and self.instance.pk:
            self.fields["username"].initial = self.instance.user.username
            self.fields["email"].initial = self.instance.user.email
            self.fields["is_active"].initial = self.instance.user.is_active
            role_names = self.instance.user.groups.filter(name__in=ROLE_NAMES).values_list(
                "name", flat=True
            )
            if role_names:
                self.fields["role"].initial = role_names[0]

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if (
            get_user_model().objects.filter(username=username)
            .exclude(pk=self.instance.user_id)
            .exists()
        ):
            raise forms.ValidationError("An account with this username already exists.")
        return username
