FROM python:3.12-alpine@sha256:bc21b0346f531d55bcf3759f1f03df668fa0f0ba6bb1f5fa50f395f9dd680ea7 AS build
WORKDIR /app
COPY requirements.txt requirements.lock ./
RUN apk upgrade --no-cache && apk add --no-cache ffmpeg poppler-utils tzdata
RUN python -m pip install --no-cache-dir --upgrade pip==26.2.0 && python -m pip --version && python -m pip install --no-cache-dir --upgrade setuptools==84.1.0 && python -m pip install --no-cache-dir -r requirements.txt -c requirements.lock && pip check && adduser -S -D -u 10001 app
COPY app.py db.py models.py security.py auth_limits.py bootstrap.py recovery.py institution.py teachers.py convocations.py exams.py student.py expiry.py correction.py rubrics.py bank.py stimuli.py media.py campaigns.py listening.py audio_codec.py numeric_answers.py ai_provider.py timing.py released.py evaluation_profiles.py profile_management.py alembic.ini ./
COPY starter_*.json ./
COPY migrations ./migrations
RUN python -m pip uninstall -y setuptools pip && rm -rf /usr/local/lib/python3.12/ensurepip && test ! -e /usr/local/bin/pip && test ! -e /usr/local/bin/pip3
FROM scratch
COPY --from=build / /
ENV PATH=/usr/local/bin:/usr/local/sbin:/usr/sbin:/usr/bin:/sbin:/bin PYTHONUNBUFFERED=1 LANG=C.UTF-8
WORKDIR /app
USER app
CMD ["uvicorn","app:app","--host","0.0.0.0","--port","8000"]
