web: cd ModuLab && python manage.py migrate && python manage.py collectstatic --noinput && python init_render.py && gunicorn ModuLab.wsgi:application --bind 0.0.0.0:$PORT
worker: cd ModuLab && celery -A ModuLab worker -l info
