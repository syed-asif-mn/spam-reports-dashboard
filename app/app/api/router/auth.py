from django.urls import path
from app.api.viewsets.auth import LogoutView

urlpatterns = [
    path('logout/', LogoutView.as_view(), name='logout'),
]