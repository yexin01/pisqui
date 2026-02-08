# PISQUI Frontend Dockerfile
# Multi-stage build for production deployment
FROM node:20-alpine AS build

WORKDIR /app

# Install dependencies (cached layer)
COPY package*.json ./
RUN npm ci --ignore-scripts

# Copy source and build
COPY . .
RUN npm run build

# ---- production stage ----
FROM nginx:alpine

# Copy built SPA assets
COPY --from=build /app/dist /usr/share/nginx/html

# Copy nginx template (uses $BACKEND_URL substitution at runtime)
COPY nginx.conf /etc/nginx/templates/default.conf.template

# PORT env variable; default to 3000 locally
ENV PORT=3000
ENV BACKEND_URL=http://localhost:8000

EXPOSE ${PORT}

# nginx:alpine image supports /etc/nginx/templates/*.template
# envsubst runs automatically, but we override to also inject PORT into listen
CMD ["/bin/sh", "-c", "envsubst '${PORT} ${BACKEND_URL}' < /etc/nginx/templates/default.conf.template > /etc/nginx/conf.d/default.conf && nginx -g 'daemon off;'"]
