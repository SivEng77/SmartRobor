# syntax=docker/dockerfile:1
# Pin exact Node 26.13.0 LTS across all team machines to match web_app/.nvmrc and Vite 8.4 requirements.
FROM node:26.13.0-slim AS dev
WORKDIR /app

# Install exact lockfile dependencies first so Docker caches node_modules across source edits.
COPY package.json package-lock.json ./
RUN --mount=type=cache,target=/root/.npm npm ci

COPY . .
# Give non-root 'node' user ownership so Vite can write cache inside /app/node_modules/.vite.
RUN chown -R node:node /app
USER node

EXPOSE 5173

HEALTHCHECK --interval=15s --timeout=5s --start-period=20s --retries=5 \
    CMD ["node", "-e", "fetch('http://127.0.0.1:5173/').then((r) => process.exit(r.ok ? 0 : 1)).catch(() => process.exit(1))"]

# Bind 0.0.0.0 so host browsers can reach Vite through Docker port forwarding.
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0", "--port", "5173"]

FROM dev AS build
RUN npm run build

FROM nginx:1.27-alpine AS runtime
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=5 \
    CMD ["sh", "-c", "wget -qO- http://127.0.0.1:80/ >/dev/null || exit 1"]
