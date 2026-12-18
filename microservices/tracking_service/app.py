import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from service_factory import create_crud_app


app = create_crud_app(
    name="Tracking Service",
    port=5007,
    database_name="tracking_updates.db",
    fields={"order_id": "INTEGER", "status": "TEXT"},
    required_fields=["order_id", "status"],
)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5007)
