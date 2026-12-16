from django.urls import path

from . import views

app_name = "estimates"

urlpatterns = [
    path("", views.estimate_list, name="list"),
    path("estimates/new/", views.estimate_create, name="create"),
    path("estimates/<int:pk>/", views.estimate_detail, name="detail"),
    path("estimates/<int:pk>/pdf/", views.estimate_pdf, name="pdf"),
    path("estimates/<int:pk>/delete/", views.estimate_delete, name="delete"),
]
