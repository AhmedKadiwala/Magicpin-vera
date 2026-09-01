FROM python:3.12-slim

WORKDIR /app

RUN pip install --no-cache-dir pydantic requests "psycopg[binary]>=3.2"

COPY backend/ /app/backend/

EXPOSE 8080

CMD ["python", "-m", "backend.app.main"]
