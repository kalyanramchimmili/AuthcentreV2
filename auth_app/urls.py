from django.urls import path
from django.views.decorators.csrf import csrf_exempt
from .views import SIGNUP, LOGIN, LOGOUT, REFRESH,  CHANGEPASSWORD
from .oauth import GOOGLE_LOGIN, GOOGLE_CALLBACK, GITHUB_LOGIN, GITHUB_CALLBACK

urlpatterns = [
    path('login/', csrf_exempt(LOGIN.as_view()), name='login'),
    path('logout/', csrf_exempt(LOGOUT.as_view()), name='logout'),
    path('refresh/', csrf_exempt(REFRESH.as_view()), name='refresh'),
    path('signup/', csrf_exempt(SIGNUP.as_view()), name='signup'),
    path('google/', GOOGLE_LOGIN.as_view(), name='google signin'),
    path('google/callback/', GOOGLE_CALLBACK.as_view(), name='google_callback'),
    path('github/', GITHUB_LOGIN.as_view(), name='github signin'),
    path('github/callback/', GITHUB_CALLBACK.as_view(), name='github_callback'),
    path('set-password/', csrf_exempt(CHANGEPASSWORD.as_view()), name='set password'),
]
