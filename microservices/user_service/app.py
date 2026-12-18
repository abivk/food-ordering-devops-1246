import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from service_factory import create_crud_app


app = create_crud_app(
    name="User Service",
    port=5001,
    database_name="users.db",
    fields={"name": "TEXT", "email": "TEXT"},
    required_fields=["name", "email"],
)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001)
