from django.urls import path

from .views import ContactView, HomeView, health_check

urlpatterns = [
    path("portfolio/", HomeView.as_view(), name="home"),
    path("contact/", ContactView.as_view(), name="contact"),
    path("health/", health_check, name="health"),
]
