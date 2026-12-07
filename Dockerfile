FROM nginx:1.27-alpine
COPY default.conf.template /etc/nginx/templates/default.conf.template
COPY index.html logo.pn[g] /usr/share/nginx/html/
EXPOSE 4245
