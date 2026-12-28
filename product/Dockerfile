FROM python:3.11-slim
WORKDIR /app
COPY product/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY . /app
EXPOSE 8000
CMD ["uvicorn", "product.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
