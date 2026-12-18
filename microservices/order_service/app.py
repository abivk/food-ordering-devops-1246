import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from service_factory import create_crud_app


app = create_crud_app(
    name="Order Service",
    port=5005,
    database_name="orders.db",
    fields={"user_id": "INTEGER", "items": "TEXT", "total": "REAL"},
    required_fields=["user_id", "items", "total"],
)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5005)
