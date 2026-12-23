#!/bin/sh
set -e

echo ">>> Миграциялар дайындалуда..."
python manage.py makemigrations accounts chat learning --noinput
python manage.py migrate --noinput

echo ">>> Тілдер тізімі жүктелуде..."
python manage.py seed_languages

if [ "${DEMO_DATA:-0}" = "1" ]; then
  echo ">>> Демо деректер жүктелуде..."
  python manage.py seed_demo
fi

if [ -n "$DJANGO_SUPERUSER_USERNAME" ]; then
  python manage.py createsuperuser --noinput >/dev/null 2>&1 && echo ">>> Әкімші жасалды: $DJANGO_SUPERUSER_USERNAME" || echo ">>> Әкімші бұрыннан бар"
fi

python manage.py collectstatic --noinput >/dev/null

echo ">>> LinguaChat іске қосылды: http://localhost:8000"
exec python manage.py runserver 0.0.0.0:8000
