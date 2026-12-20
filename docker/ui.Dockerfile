# The chat page image (lesson 38). Build from the repo root: see compose.yaml.
# Owns: the Vite build and the nginx server that sends the page and proxies /api.
# Does not own: the proxy rules (docker/nginx.conf) or the page code (apps/web/ui).

# Stage 1: Node builds dist/. Node and node_modules stay in this stage.
FROM node:24.24.0-alpine AS build
WORKDIR /ui
# The lock file first: a code change does not download the packages again.
COPY apps/web/ui/package.json apps/web/ui/package-lock.json ./
RUN npm ci
COPY apps/web/ui ./
RUN npm run build

# Stage 2: nginx sends the static files. No Node in the image that runs.
FROM nginx:1.30.9-alpine
COPY docker/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /ui/dist /usr/share/nginx/html
EXPOSE 80
