# REST contract

Local base http://127.0.0.1:8080. In AWS use the Endpoint output and SigV4 service execute-api. Use application/json.

POST /orders accepts exactly these fields, up to 4096 UTF-8 bytes. Duplicate JSON keys, extra fields and encoded bodies are rejected. IDs require 1–64 ASCII letters, digits, underscore or hyphen. Quantity is an integer from 1 through 10000. Price is a positive decimal string with up to nine whole digits and zero to two fractional digits. Use INR, EUR or USD.

```json
{"order_id":"order-12345","customer_id":"customer-001","product_id":"product-101","quantity":2,"unit_price":"499.00","currency":"INR"}
```

An illustrative 202 response follows.
```json
{"order_id":"order-12345","status":"ACCEPTED","message":"Order accepted for asynchronous processing","correlation_id":"67d7342a-0886-4aba-85aa-7947e79a2e14"}
```
400 means invalid order. 503 means queue confirmation failed. Identical and conflicting submissions can both return 202. Only the original successful write is visible.

GET /orders/order-12345 returns 200 after persistence. Example
```json
{"order_id":"order-12345","customer_id":"customer-001","product_id":"product-101","quantity":2,"unit_price":"499.00","currency":"INR","total_amount":"998.00","status":"PROCESSED","schema_version":1,"submitted_at":"2026-01-01T00:00:00+00:00","processed_at":"2026-01-01T00:00:01+00:00","correlation_id":"67d7342a-0886-4aba-85aa-7947e79a2e14"}
```
400 means invalid ID. 404 means no row yet. Poll with bounded backoff. 503 means storage unavailable. Application errors have an error string, for example `{"error":"Order not found"}`. Gateway can also reject access (403), throttle (429) or fail integration (5xx). Local GET /health returns 200 and `{"api":"up"}` for the HTTP process alone.
