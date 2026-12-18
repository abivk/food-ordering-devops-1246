import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from service_factory import create_crud_app


app = create_crud_app(
    name="Payment Service",
    port=5006,
    database_name="payments.db",
    fields={"order_id": "INTEGER", "amount": "REAL", "method": "TEXT"},
    required_fields=["order_id", "amount", "method"],
)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5006)
