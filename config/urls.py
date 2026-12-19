from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.utils.translation import gettext_lazy as _
from django.views.i18n import JSONCatalog

admin.site.site_header = _("LinguaChat әкімшілік панелі")
admin.site.site_title = "LinguaChat admin"
admin.site.index_title = _("Жүйені басқару")

urlpatterns = [
    path("admin/", admin.site.urls),
    # Тілді ауыстыру (set_language) және браузердегі Python кодына арналған аудармалар каталогы
    path("i18n/", include("django.conf.urls.i18n")),
    path("i18n/catalog.json", JSONCatalog.as_view(), name="json-catalog"),
    path("", include("core.urls")),
    path("", include("accounts.urls")),
    path("chat/", include("chat.urls")),
    path("learning/", include("learning.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
