"""
URL configuration for drowning_sake project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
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
from django.contrib import admin
from django.shortcuts import redirect
from django.urls import path
from django.urls.conf import include
from django.conf.urls.static import static
from django.conf import settings
from auth_system.two_factor_backends.factory import get_two_factor_backend


def auth_login_redirect(request):
    backend = get_two_factor_backend()
    target_name = backend.get_login_url_name()
    response = redirect(target_name)
    if request.META.get("QUERY_STRING"):
        response["Location"] = f"{response['Location']}?{request.META['QUERY_STRING']}"
    return response


def index_redirect(request):
    if request.user.is_authenticated:
        return redirect('profile:view')
    return redirect('auth_login')

urlpatterns = [
    path('', index_redirect, name='index'),
    path('auth/login/', auth_login_redirect, name='auth_login'),
    path('admin/', admin.site.urls),
    path('accounts/', include('django.contrib.auth.urls')),
    path('profile/', include('auth_system.urls')),
    path('assessments/', include('assessments.urls')),
]

if settings.TWO_FA_PLUGIN == 'two_factor_auth':
    from two_factor.urls import urlpatterns as two_factor_urlpatterns

    urlpatterns += [path('two-factor/', include(two_factor_urlpatterns))]
elif settings.TWO_FA_PLUGIN == 'mfa2':
    urlpatterns += [path('mfa/', include(('mfa.urls', 'mfa'), namespace='mfa'))]

urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
