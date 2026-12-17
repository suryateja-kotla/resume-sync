# ── Build stage ────────────────────────────────────────────────────────────
FROM node:20-slim AS build

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY . .

# Baked in at build time (Vite inlines VITE_* vars into the static bundle).
# Same-origin path: nginx below proxies it to the backend.
ARG VITE_API_URL=/api
ENV VITE_API_URL=${VITE_API_URL}

RUN npm run build

# ── Serve stage ────────────────────────────────────────────────────────────
FROM nginx:1.27-alpine

COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/templates/default.conf.template

# Where nginx proxies /api to: origin only, no trailing slash or path.
ARG BACKEND_URL
RUN test -n "$BACKEND_URL" || (echo "BACKEND_URL build arg is required" && exit 1)
ENV BACKEND_URL=${BACKEND_URL} NGINX_ENVSUBST_FILTER=^BACKEND_URL$

EXPOSE 8080
