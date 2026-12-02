FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016

RUN apt-get update \
 && apt-get install -y --no-install-recommends git less \
 && rm -rf /var/lib/apt/lists/*

# Repository at the recorded base commit (see task.toml: base_commit).
RUN git clone --quiet https://github.com/pallets/click.git /app \
 && git -C /app checkout --quiet cf19179e8e2fd54c601378cec9e0d21bb12b6fb1

WORKDIR /app
RUN pip install --no-cache-dir -e . pytest==9.0.2
