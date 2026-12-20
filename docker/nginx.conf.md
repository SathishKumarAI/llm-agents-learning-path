# `docker/nginx.conf`

## What this file does
It tells nginx in the page image what to do with each path. `/api/...` goes to the API container.
Each other path gets a file of the built page, or `index.html`.

## Why it exists
In dev, Vite sends `/api` to the API and cuts the prefix (`apps/web/ui/vite.config.ts`). The built
page has no Vite. This file does the same job, so the page code does not change between dev and
containers.

## How to think about it
One origin for the page and the API means no CORS. The browser sees only
`http://127.0.0.1:8638`. nginx is the only door, and the API has no port of its own.

## Block by block

### Block 1: the API proxy

```nginx
    location /api/ {
        proxy_pass http://api:8000/;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        # Server-sent events: send each event at once, and keep a long turn open.
        proxy_buffering off;
        proxy_read_timeout 600s;
    }
```

- **What:** `/api/threads` becomes `http://api:8000/threads`. `api` is the service name in
  `compose.yaml`.
- **Why the `/` after `8000`:** with it, nginx puts the rest of the path after `/`, so `/api/` is
  cut. Without it, the API gets `/api/threads` and answers 404.
- **Why `proxy_buffering off`:** nginx keeps a response in a buffer by default. Then the tokens of
  a turn arrive in large blocks, not one by one.
- **Why `600s`:** the default is 60 s. A slow local model can be quiet for longer than that, and
  nginx would close the stream.

### Block 1b: no metrics for the browser (lesson 39)

```nginx
    location = /api/metrics {
        return 404;
    }
```

- **What:** `GET /api/metrics` from the page's port is a 404, before the API sees it.
- **Why:** metrics are for a scraper inside the compose network (`http://api:8000/metrics`). The
  API also asks for `METRICS_TOKEN`; this rule is a second wall.
- **Why `location =`:** an exact match wins over the `/api/` prefix rule.

### Block 2: the page

```nginx
    location / {
        try_files $uri /index.html;
    }
```

- **What:** send the file if it exists. If not, send `index.html`.
- **Why:** a reload on a path of the page must not give a 404. React shows the page for it.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| Each `/api` request gives 404 | No `/` at the end of `proxy_pass` | Keep `http://api:8000/` |
| The answer shows all at once, at the end | Buffering is on | Keep `proxy_buffering off` |

## Try it

1. With the stack up, run `curl http://127.0.0.1:8638/api/healthz`. Check: it prints
   `{"status":"ok","history":"postgres"}`.
2. Run `curl -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8638/some/page`. Check: `200`.
