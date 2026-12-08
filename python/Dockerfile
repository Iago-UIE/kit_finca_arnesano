# Servicio del gemelo digital. El código se monta desde ./python (docker-compose), así que
# después de reentrenar basta con «docker compose restart gemelo».
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements-servicio.txt /tmp/
RUN pip install --no-cache-dir -r /tmp/requirements-servicio.txt
WORKDIR /app
CMD ["python", "gemelo_servicio.py", "--broker", "mosquitto"]
