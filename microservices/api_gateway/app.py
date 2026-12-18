import os
from urllib.parse import urljoin

import requests
from flask import Flask, jsonify, request


app = Flask(__name__)

SERVICE_MAP = {
    "users": ("USER_SERVICE_URL", "http://127.0.0.1:5001"),
    "restaurants": ("RESTAURANT_SERVICE_URL", "http://127.0.0.1:5002"),
    "menu": ("MENU_SERVICE_URL", "http://127.0.0.1:5003"),
    "cart": ("CART_SERVICE_URL", "http://127.0.0.1:5004"),
    "orders": ("ORDER_SERVICE_URL", "http://127.0.0.1:5005"),
    "payments": ("PAYMENT_SERVICE_URL", "http://127.0.0.1:5006"),
    "tracking": ("TRACKING_SERVICE_URL", "http://127.0.0.1:5007"),
    "deliveries": ("DELIVERY_SERVICE_URL", "http://127.0.0.1:5008"),
}


def service_url(resource):
    environment_key, local_url = SERVICE_MAP[resource]
    configured_url = os.environ.get(environment_key, local_url).strip()
    if configured_url and not configured_url.startswith(("http://", "https://")):
        configured_url = f"https://{configured_url}"
    return configured_url.rstrip("/")


@app.get("/")
def gateway_root():
    return {
        "gateway": "Food Ordering API Gateway",
        "routes": [f"/api/{resource}" for resource in SERVICE_MAP],
    }


@app.get("/health")
def gateway_health():
    return {"status": "ok", "gateway": "Food Ordering API Gateway"}


@app.route("/api/<resource>", defaults={"subpath": ""}, methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
@app.route("/api/<resource>/<path:subpath>", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
def forward(resource, subpath):
    if resource not in SERVICE_MAP:
        return jsonify({"error": "Unknown service"}), 404

    target = service_url(resource)
    upstream_path = f"/{subpath}" if subpath else "/"
    target_url = urljoin(f"{target}/", upstream_path.lstrip("/"))

    try:
        response = requests.request(
            method=request.method,
            url=target_url,
            json=request.get_json(silent=True),
            headers={"Accept": "application/json"},
            params=request.args,
            timeout=10,
        )
    except requests.RequestException as exc:
        return jsonify({"error": "Backend service unavailable", "detail": str(exc)}), 502

    try:
        body = response.json()
    except ValueError:
        body = response.text
    return jsonify(body) if isinstance(body, (dict, list)) else (body, response.status_code)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
