import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from service_factory import create_crud_app


app = create_crud_app(
    name="Menu Service",
    port=5003,
    database_name="menu_items.db",
    fields={"restaurant_id": "INTEGER", "name": "TEXT", "price": "REAL"},
    required_fields=["restaurant_id", "name", "price"],
)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5003)
