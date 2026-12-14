FROM python:3.12-alpine
WORKDIR /app
COPY server.py index.html admin.html logo.png ./
VOLUME /data
EXPOSE 4245
CMD ["python", "-u", "server.py"]
