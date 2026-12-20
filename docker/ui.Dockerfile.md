# `docker/ui.Dockerfile`

## What this file does
It builds the image of the chat page. Node builds `dist/`, and nginx sends those files and proxies
`/api` to the API. It does not hold the proxy rules (`docker/nginx.conf`) or the page code
(`apps/web/ui`).

## Why it exists
`npm run dev` is a dev server: it rebuilds on each change and is not made for real use. A built
page is static files. A small web server sends them fast, with no Node in the image.

## How to think about it
The page needs Node only to build. So the file has two stages:

1. **`build`:** `node:24.24.0-alpine` runs `npm ci` and `npm run build`. The result is `dist/`.
2. **The image that runs:** `nginx:1.30.9-alpine` gets `dist/` and one config file.

Measured on 2026-12-19: the image is 114 MB on disk (30.5 MB compressed). The first build took
26 s. `node_modules` is not in it.

## Block by block

### Block 1: the build stage

```dockerfile
FROM node:24.24.0-alpine AS build
WORKDIR /ui
# The lock file first: a code change does not download the packages again.
COPY apps/web/ui/package.json apps/web/ui/package-lock.json ./
RUN npm ci
COPY apps/web/ui ./
RUN npm run build
```

- **What:** install the exact packages of `package-lock.json`, then build.
- **Why `npm ci` and not `npm install`:** `npm ci` uses the lock file as it is, and fails if it
  does not match `package.json`. CI uses the same command.
- **Why Node 24:** `docs/STACK.md` and CI use Node 24. `24.24.0` is the exact release.
- **Why `.dockerignore` matters here:** `COPY apps/web/ui ./` would copy your local
  `node_modules` over the one from `npm ci`. `**/node_modules` stops that.

### Block 2: the image that runs

```dockerfile
FROM nginx:1.30.9-alpine
COPY docker/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /ui/dist /usr/share/nginx/html
EXPOSE 80
```

- **What:** nginx with our config in place of its default site, and the built page.
- **Why nginx and not Caddy:** nginx's alpine image is small, and its proxy has the two settings
  that server-sent events need. Caddy is also a good choice.
- **Why `1.30.9`:** the stable line of nginx. The odd minor numbers (1.31) are the mainline.
- **How to think:** the health check is in `compose.yaml`. It asks `http://127.0.0.1/`.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| `npm ci` stops in the build | `package.json` changed, `package-lock.json` did not | Run `npm install` in `apps/web/ui`, commit both |
| The page loads, each request to `/api` fails | The `api` service is not healthy | `docker compose ps`, then `docker compose logs api` |

## Try it

1. Run `docker run --rm --entrypoint ls agent-web-ui:0.1.0 /usr/share/nginx/html`. Check: you see
   `index.html` and `assets`.
