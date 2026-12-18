import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from service_factory import create_crud_app


app = create_crud_app(
    name="Cart Service",
    port=5004,
    database_name="cart_items.db",
    fields={"user_id": "INTEGER", "menu_item_id": "INTEGER", "quantity": "INTEGER"},
    required_fields=["user_id", "menu_item_id", "quantity"],
)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5004)
