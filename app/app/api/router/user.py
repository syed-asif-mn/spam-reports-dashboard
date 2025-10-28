from django.urls import path
from app.api.viewsets.user import CreateUser, LoginUser, LogoutUser

urlpatterns = [
    path('user/signup/', CreateUser.as_view(), name='user-create'),
    path('user/login/', LoginUser.as_view(), name='user-login'),
    path('user/logout/', LogoutUser.as_view(), name='user-logout'),
]
