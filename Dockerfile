FROM python:3.12-slim-bookworm
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 HF_HOME=/models HOME=/tmp
WORKDIR /service
RUN apt-get update \
 && apt-get install -y --no-install-recommends espeak-ng \
 && rm -rf /var/lib/apt/lists/* \
 && groupadd --gid 10001 voiceqa \
 && useradd --no-create-home --uid 10001 --gid 10001 voiceqa
COPY pyproject.toml README.md LICENSE ./
COPY voiceqa ./voiceqa
RUN python -m pip install --disable-pip-version-check --no-cache-dir '.[api]'
COPY examples/dispute.json ./examples/dispute.json
USER 10001:10001
EXPOSE 8000
CMD ["python","-m","uvicorn","voiceqa.api:create_app","--factory","--host","0.0.0.0","--port","8000","--workers","1","--no-access-log","--no-proxy-headers","--limit-concurrency","12"]
