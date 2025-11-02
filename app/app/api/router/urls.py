from django.urls import path
from app.api.viewsets.user import CreateUser
from app.api.router.user import urlpatterns as userAPI
from app.api.router.spam import urlpatterns as spamAPI
from app.api.router.search import urlpatterns as searchAPI
from app.api.router.contact import urlpatterns as contactAPI
from app.api.router.interaction import urlpatterns as interactionAPI
from app.api.router.auth import urlpatterns as authAPI

api_urls = [
    *userAPI,
    *spamAPI,
    *searchAPI,
    *contactAPI,
    *interactionAPI,
    *authAPI,
]