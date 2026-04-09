# ============================================
# Stage 1: Build frontend (React + Vite)
# ============================================
FROM node:20-alpine AS frontend-build

WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# ============================================
# Stage 2: Python runtime
# ============================================
FROM python:3.12-slim

WORKDIR /app

COPY DataBase/api/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt gunicorn requests

# Application code
COPY DataBase/ /app/DataBase/

# Frontend build output
COPY --from=frontend-build /app/frontend/dist /app/static

# Entrypoint: descarga datos si el Volume esta vacio, luego arranca gunicorn
COPY entrypoint.sh /app/entrypoint.sh
RUN chmod +x /app/entrypoint.sh

EXPOSE 5000

CMD ["/app/entrypoint.sh"]
