FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY invoice_ai ./invoice_ai
COPY samples ./samples
RUN useradd --create-home app && mkdir /data && chown app /data
USER app
ENV DATABASE=/data/invoices.db PORT=8000
EXPOSE 8000
CMD ["sh", "-c", "uvicorn --factory invoice_ai.app:create_app --host 0.0.0.0 --port $PORT"]
