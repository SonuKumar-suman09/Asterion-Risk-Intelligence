FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir -r /app/backend/requirements.txt

COPY backend /app/backend
COPY ml /app/ml

RUN PYTHONPATH=/app python -c "from pathlib import Path; from ml.training.train_models import run_training_pipeline; run_training_pipeline(dataset_path=Path('/app/ml/data/credit_risk_dataset.csv'), artifacts_dir=Path('/app/ml/artifacts'), version='v1.0.0', cv_splits=3)"

WORKDIR /app/backend

EXPOSE 8000

CMD ["sh", "-c", "alembic upgrade head && python -m app.core.bootstrap && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
