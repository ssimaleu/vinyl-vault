# Vinyl Vault — frontend component
# Static HTML/CSS/JS served by nginx. nginx also acts as the reverse
# proxy for /api/*, forwarding those requests to the backend container.

FROM nginx:1.27-alpine

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY index.html style.css app.js /usr/share/nginx/html/

EXPOSE 80

HEALTHCHECK --interval=15s --timeout=3s --retries=3 \
  CMD wget -q -O /dev/null http://localhost/ || exit 1
