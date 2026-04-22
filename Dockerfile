# syntax=docker/dockerfile:1

FROM python:3.12-slim AS deps
WORKDIR /app
COPY requirements.txt .
RUN pip install --user --no-cache-dir -r requirements.txt

FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1
ENV PATH=/root/.local/bin:$PATH

COPY --from=deps /root/.local /root/.local
COPY holiday_ai ./holiday_ai

ENTRYPOINT ["python", "-m", "holiday_ai.main"]
