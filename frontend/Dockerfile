# syntax=docker/dockerfile:1

FROM node:20-alpine AS base
WORKDIR /app

# --- Dependencies ---
FROM base AS dependencies
COPY package.json package-lock.json* ./
RUN npm install

# --- Development ---
FROM dependencies AS development
COPY . .
EXPOSE 5173
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]

# --- Build ---
FROM dependencies AS build
COPY . .
RUN npm run build

# --- Production ---
FROM nginx:alpine AS production
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
