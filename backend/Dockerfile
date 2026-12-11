FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --system --uid 10001 app
COPY app.py db.py models.py security.py bootstrap.py recovery.py institution.py teachers.py convocations.py exams.py student.py expiry.py correction.py rubrics.py bank.py stimuli.py media.py campaigns.py listening.py alembic.ini ./
COPY migrations ./migrations
USER app
CMD ["uvicorn","app:app","--host","0.0.0.0","--port","8000"]
