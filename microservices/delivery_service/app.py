import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from service_factory import create_crud_app


app = create_crud_app(
    name="Delivery Service",
    port=5008,
    database_name="deliveries.db",
    fields={"order_id": "INTEGER", "partner_name": "TEXT"},
    required_fields=["order_id", "partner_name"],
)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5008)
