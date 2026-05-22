FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY ceo_agent.py .
ENV PYTHONUNBUFFERED=1
CMD ["uvicorn", "ceo_agent:app", "--host", "0.0.0.0", "--port", "8095"]
