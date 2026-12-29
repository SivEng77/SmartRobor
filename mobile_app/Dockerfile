# syntax=docker/dockerfile:1
# Pin exact Flutter 3.47.1 (bundled Dart 3.13.1, matching pubspec.yaml sdk: ^3.12.2 and .fvmrc).
FROM debian:bookworm-slim AS dev

ARG FLUTTER_VERSION=3.47.1
ENV FLUTTER_HOME=/opt/flutter
ENV PUB_CACHE=/home/flutter/.pub-cache
ENV PATH="${FLUTTER_HOME}/bin:${FLUTTER_HOME}/bin/cache/dart-sdk/bin:${PATH}"

RUN apt-get update && apt-get install -y --no-install-recommends \
        ca-certificates \
        curl \
        git \
        libglu1-mesa \
        unzip \
        xz-utils \
        zip \
    && rm -rf /var/lib/apt/lists/* \
    # Run Flutter as non-root UID 10001 with a writable home directory for pub-cache and config.
    && useradd --create-home --uid 10001 --shell /bin/bash flutter \
    && mkdir -p "${FLUTTER_HOME}" /app \
    && chown -R 10001:10001 "${FLUTTER_HOME}" /app

USER flutter

# Shallow-clone the exact official Flutter tag (multi-arch: works on Windows x64 and Apple Silicon)
# and precache only Dart SDK + Web artifacts to keep image size ~5x smaller than the full archive.
RUN git clone --depth 1 --branch "${FLUTTER_VERSION}" https://github.com/flutter/flutter.git "${FLUTTER_HOME}" \
    && flutter config --no-analytics --enable-web \
    && flutter --version \
    && flutter precache --web

WORKDIR /app

# Enforce pubspec.lock so every teammate builds with identical Dart/Flutter package versions.
COPY --chown=10001:10001 pubspec.yaml pubspec.lock ./
RUN flutter pub get --enforce-lockfile

COPY --chown=10001:10001 . .
# Refresh Linux-native .dart_tool/package_config.json offline after copying project files.
RUN flutter pub get --offline

EXPOSE 3000

HEALTHCHECK --interval=15s --timeout=5s --start-period=60s --retries=8 \
    CMD ["curl", "-fsS", "http://127.0.0.1:3000/", "-o", "/dev/null"]

# Serve Flutter Web on 0.0.0.0:3000 (allowed by backend CORS_ALLOWED_ORIGINS for localhost and 127.0.0.1).
CMD ["flutter", "run", "-d", "web-server", "--web-hostname", "0.0.0.0", "--web-port", "3000"]

FROM dev AS build
RUN flutter build web --release

FROM nginx:1.27-alpine AS runtime
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/build/web /usr/share/nginx/html
EXPOSE 80
HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=5 \
    CMD ["sh", "-c", "wget -qO- http://127.0.0.1:80/ >/dev/null || exit 1"]
