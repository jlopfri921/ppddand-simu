FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt requirements.lock ./
RUN apt-get update && apt-get upgrade -y && apt-get install -y --no-install-recommends ffmpeg poppler-utils && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir -r requirements.txt -c requirements.lock && pip check && useradd --system --uid 10001 app
COPY app.py db.py models.py security.py bootstrap.py recovery.py institution.py teachers.py convocations.py exams.py student.py expiry.py correction.py rubrics.py bank.py stimuli.py media.py campaigns.py listening.py audio_codec.py numeric_answers.py ai_provider.py timing.py released.py evaluation_profiles.py profile_management.py alembic.ini ./
COPY migrations ./migrations
USER app
CMD ["uvicorn","app:app","--host","0.0.0.0","--port","8000"]
