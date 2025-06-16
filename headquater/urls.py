from django.urls import path
from .views import HQDashboardView, HQHomeView, HQLogin, ProfileView

app_name = 'hq'

urlpatterns = [
    path('dashboard/', HQDashboardView.as_view(), name='dashboard'),
    path('', HQLogin.as_view(), name='login'),
    path('login/', HQLogin.as_view(), name='login'),
    path('profile/', ProfileView.as_view(), name='profile'),
]