from django.shortcuts import redirect
from django.utils.deprecation import MiddlewareMixin


class RequirePasswordChangeMiddleware(MiddlewareMixin):
    exempt_view_names = {
        "accounts:logout",
        "accounts:password-change",
    }

    def process_view(self, request, view_func, view_args, view_kwargs):
        if (
            request.user.is_authenticated
            and request.user.must_change_password
            and request.resolver_match.view_name not in self.exempt_view_names
        ):
            return redirect("accounts:password-change")
        return None
