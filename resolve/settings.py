from pathlib import Path
import os
from django.core.management.utils import get_random_secret_key

BASE_DIR = Path(__file__).resolve().parent.parent
# A persistent local key keeps sessions valid across development server restarts.
key_file = BASE_DIR / ".local-secret"
if not os.getenv("DJANGO_SECRET_KEY") and not key_file.exists():
    key_file.write_text(get_random_secret_key(), encoding="utf8")
SECRET_KEY = os.getenv("DJANGO_SECRET_KEY") or key_file.read_text(encoding="utf8")
DEBUG = os.getenv("DJANGO_DEBUG", "1") == "1"
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]"]
ROOT_URLCONF = "resolve.urls"
INSTALLED_APPS = ["django.contrib.auth","django.contrib.contenttypes","django.contrib.sessions","django.contrib.messages","django.contrib.staticfiles","desk"]
MIDDLEWARE = ["django.middleware.security.SecurityMiddleware","django.contrib.sessions.middleware.SessionMiddleware","django.middleware.common.CommonMiddleware","django.middleware.csrf.CsrfViewMiddleware","django.contrib.auth.middleware.AuthenticationMiddleware","django.contrib.messages.middleware.MessageMiddleware","django.middleware.clickjacking.XFrameOptionsMiddleware"]
TEMPLATES = [{"BACKEND":"django.template.backends.django.DjangoTemplates","APP_DIRS":True,"OPTIONS":{"context_processors":["django.template.context_processors.request","django.contrib.auth.context_processors.auth","django.contrib.messages.context_processors.messages"]}}]
DATABASES = {"default":{"ENGINE":"django.db.backends.sqlite3","NAME":BASE_DIR/"db.sqlite3"}}
AUTH_PASSWORD_VALIDATORS = [{"NAME":"django.contrib.auth.password_validation."+name} for name in ["UserAttributeSimilarityValidator","MinimumLengthValidator","CommonPasswordValidator","NumericPasswordValidator"]]
STATIC_URL = "static/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "dashboard"
LOGOUT_REDIRECT_URL = "login"
USE_TZ = True
TIME_ZONE = "Asia/Kolkata"

X_FRAME_OPTIONS = "SAMEORIGIN"
if os.getenv("VERCEL"):
    DEBUG = False
    ALLOWED_HOSTS = [".vercel.app"]
    STATIC_URL = "/static/"
    STATIC_ROOT = BASE_DIR / "staticfiles"
    MIDDLEWARE.insert(1,"whitenoise.middleware.WhiteNoiseMiddleware")
    MIDDLEWARE.insert(2,"resolve.persistence.Snapshot")
    DATABASES["default"]["NAME"] = "/tmp/resolve.sqlite3"
    SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = True
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO","https")
WSGI_APPLICATION = "resolve.wsgi.application"
