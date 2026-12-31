FROM node:24-slim AS frontend
WORKDIR /build/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.11-slim
WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
COPY --from=frontend /build/src/notcensorship/static ./src/notcensorship/static
RUN pip install --no-cache-dir .
RUN useradd --create-home app
USER app
ENV NOTCENSORSHIP_CONTAINER=1
EXPOSE 8765
# Binds all interfaces inside the container only; Compose publishes on the host's loopback.
CMD ["notcensorship", "--host", "0.0.0.0"]
