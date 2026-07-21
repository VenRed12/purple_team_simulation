FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Runs the trigger API so the backend can kick off campaign runs via HTTP.
# To run a campaign manually: docker compose exec attack-engine python main.py
CMD ["uvicorn", "api:app", "--host", "0.0.0.0", "--port", "8001"]
