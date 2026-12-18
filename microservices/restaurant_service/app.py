import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from service_factory import create_crud_app


app = create_crud_app(
    name="Restaurant Service",
    port=5002,
    database_name="restaurants.db",
    fields={"name": "TEXT", "location": "TEXT"},
    required_fields=["name"],
    seed_records=[
        {"name": "Karunya Food Court", "location": "Karunya Campus"},
        {"name": "Spice Junction", "location": "Karunya Campus"},
        {"name": "Green Bowl", "location": "Karunya Campus"},
    ],
)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5002)
