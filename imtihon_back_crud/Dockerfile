FROM python:3.12-slim


WORKDIR /app

COPY ./requirements.txt ./

RUN pip install --no-cache-dir -r requirements.txt

COPY . .


# RUN python manage.py migrate --noinput

RUN python manage.py collectstatic --noinput

EXPOSE 8000

# CMD ["gunicorn", "core.wsgi:application", "--workers", "4", "--bind", "0.0.0.0:8000"]
# python manage.py migrate --noinput &&
  #             gunicorn core.wsgi:application --workers 4 --bind 0.0.0.0:8000
CMD ["sh", "-c", "python manage.py migrate --noinput && gunicorn core.wsgi:application --workers 4 --bind 0.0.0.0:8000"]