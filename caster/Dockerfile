FROM python:3.12-slim
RUN pip install --no-cache-dir pychromecast==14.1.1
COPY caster/caster.py /caster.py
VOLUME /data
CMD ["python", "-u", "/caster.py"]
