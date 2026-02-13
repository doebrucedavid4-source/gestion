from django.urls import path

from . import views

app_name = "catalog"

urlpatterns = [
    path("", views.livre_list, name="livre_list"),
    path("livres/<int:pk>/", views.livre_detail, name="livre_detail"),
    path("livres/<int:pk>/reserver/", views.livre_reserver, name="livre_reserver"),
]
