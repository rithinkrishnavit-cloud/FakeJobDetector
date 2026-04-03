# This is the main URL controller in this project

from django.contrib import admin
from django.urls import path, include # path = create url routes, include = connect another apps urls
from django.conf import settings
from django.conf.urls.static import static

# this list is contain all url patterns
urlpatterns = [

    # open admin panel
    path('admin/', admin.site.urls),
    # everything else = detector app urls like: /home, /login, /result
    path("", include("detector.urls")),
]

urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
