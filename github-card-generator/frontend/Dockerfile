FROM nginx:alpine

# The index.html with placeholders
COPY index.html /usr/share/nginx/html/index.html.template

# Default backend URL (can be overridden via ENV)
ENV BACKEND_URL=http://localhost:8080

# Use a custom entrypoint to replace the backend URL at runtime
# Nginx docker image supports shell scripts in /docker-entrypoint.d/
RUN echo '#!/bin/sh' > /docker-entrypoint.d/40-replace-backend-url.sh && \
    echo 'envsubst "\$BACKEND_URL" < /usr/share/nginx/html/index.html.template > /usr/share/nginx/html/index.html' >> /docker-entrypoint.d/40-replace-backend-url.sh && \
    chmod +x /docker-entrypoint.d/40-replace-backend-url.sh

EXPOSE 80

# Nginx starts automatically via the base image's entrypoint
