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
RUN pip install --no-cache-dir -r requirements.txt gunicorn

# Application code
COPY DataBase/ /app/DataBase/

# Frontend build output
COPY --from=frontend-build /app/frontend/dist /app/static

EXPOSE 5000

# --chdir ensures working directory is DataBase/api/ so relative imports work
# Shell form enables ${PORT} variable expansion (Railway injects PORT)
CMD gunicorn --config /app/DataBase/api/gunicorn.conf.py --chdir /app/DataBase/api app:app
