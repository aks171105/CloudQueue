FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt moto[server]==5.1.15
COPY src/ /app/
COPY local.py .
USER 10001
CMD ["python","local.py"]
