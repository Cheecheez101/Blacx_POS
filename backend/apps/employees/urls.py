from django.urls import path

from .views import employee_create, employee_list, employee_update


app_name = "employees"

urlpatterns = [
    path("", employee_list, name="list"),
    path("employees/create/", employee_create, name="create"),
    path("employees/<int:pk>/edit/", employee_update, name="update"),
]
