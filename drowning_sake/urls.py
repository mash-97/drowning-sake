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
from auth_system.views import custom_login_view

def index_redirect(request):
    if request.user.is_authenticated:
        return redirect('profile:view')
    return redirect('login')

urlpatterns = [
    path('', index_redirect, name='index'),
    path('admin/', admin.site.urls),
    path('accounts/login/', custom_login_view, name='login'),
    path('mfa/', include('mfa.urls')),
    path('accounts/', include('django.contrib.auth.urls')),
    path('profile/', include('auth_system.urls')),
]

urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
