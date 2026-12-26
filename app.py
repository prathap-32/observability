from flask import Flask,jsonify, request
from prometheus_client import Counter, Gauge, Histogram, Summary, generate_latest
from prometheus_client import CONTENT_TYPE_LATEST

import time
import random


app = Flask(__name__)

# Counter Method for Prometheus

product_requests = Counter(
    "product_requests_total",
    "Total number of product requests"
)

http_requests = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"]
)

# Gauge Metrics variables
active_orders = Gauge(
    "active_orders",
    "Number of orders currently being processed"
)

#Histogram Metrics
request_duration = Histogram(
    "http_request_duration_seconds",
    "HTTP request processing duration",
    buckets=[0.1, 0.25, 0.5, 1.0, 2.0, 5.0]
)

#Summary metrics
order_processing_duration = Summary(
    "order_processing_duration_seconds",
    "Time spent processing orders"
)

@app.route("/")
def home():
    return "Welcome to Order Service"

#Demo Product data

products = [
    {"id": 1, "name": "Laptop", "price": 50000},
    {"id": 2, "name": "Mouse", "price": 500},
    {"id": 3, "name": "Keyboard", "price": 1500}
]


@app.route("/products", methods=["GET"])
def get_products():
    product_requests.inc()
    return jsonify(products)

orders = []
@app.route("/orders", methods=["POST"])
def create_order():

    start_time = time.perf_counter()
    active_orders.inc()

    try:
        data = request.get_json()

        with order_processing_duration.time():
            time.sleep(random.uniform(0.1, 2.0))

        if random.random() < 0.2:
            http_requests.labels(
                method="POST",
                endpoint="/orders",
                status="500"
            ).inc()

            return jsonify({
                "error": "Order processing failed"
            }), 500

        order = {
            "id": len(orders) + 1,
            "product_id": data["product_id"],
            "quantity": data["quantity"]
        }

        orders.append(order)

        http_requests.labels(
            method="POST",
            endpoint="/orders",
            status="201"
        ).inc()

        return jsonify(order), 201

    finally:
        duration = time.perf_counter() - start_time
        request_duration.observe(duration)
        active_orders.dec()


@app.route("/orders", methods=["GET"])
def get_orders():
    return jsonify(orders)

#health api for checking app returns 200/
@app.route("/health")
def health():
    return jsonify({"status": "healthy"}), 200

#API for metrics to return the data
@app.route("/metrics")
def metrics():
    return generate_latest(), 200, {
        "Content-Type": CONTENT_TYPE_LATEST
    }

if __name__ == "__main__":
    app.run(port=5000)

    