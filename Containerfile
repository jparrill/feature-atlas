# Feature Atlas
# Uses a locally available Python image; builds fully offline (no downloads).
# Persistent storage lives outside the image: mount a volume at /var/lib/feature-atlas.
FROM docker.io/library/python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=8080

WORKDIR /srv/app
COPY app/ /srv/app/app/
COPY Containerfile /srv/app/

# Persistent data directory — mount a volume here to keep data across deploys.
# e.g. docker run -v /host/data:/var/lib/feature-atlas ...
ENV FA_DATA_DIR=/var/lib/feature-atlas
RUN mkdir -p /var/lib/feature-atlas
VOLUME ["/var/lib/feature-atlas"]

EXPOSE 8080

# Listen on all interfaces so it works behind proxies and in containers.
CMD ["python3", "-m", "app.server"]
