"""
URL configuration for growmatch project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve


def serve_media(request, path):
    return serve(request, path, document_root=settings.MEDIA_ROOT)


urlpatterns = [
    path('admin/', admin.site.urls),
    path('recommendation/', include("recommendation.urls")),
    path('', include("main.urls")),
    path('accounts/', include("accounts.urls")),
    path("plants/", include("plant_catalog.urls")),
    path('', include("reviews.urls")),
    path("my-garden/", include("my_garden.urls")),
    path("api/my-garden/", include("my_garden.api_urls")),
    path("care-log/", include("care_log.urls")),
    path("api/care-logs/", include("care_log.api_urls")),
    re_path(r"^media/(?P<path>.*)$", serve_media),
]
