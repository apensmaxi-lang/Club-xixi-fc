from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

urlpatterns = [
    path("api/", include("jugadoresapp.api_urls")),
    path("admin/", admin.site.urls),
    path("", include("jugadoresapp.urls")),
    path("**", RedirectView.as_view(url="/login/"), name="wildcard-preview-redirect"),
]
