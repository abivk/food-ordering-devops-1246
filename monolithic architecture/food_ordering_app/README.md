# Goodfood monolithic app

This Flask application demonstrates the eight food delivery features:

1. **User accounts:** register, sign in/out, and edit your profile.
2. **Restaurant listing:** browse and search seeded restaurants by name or cuisine.
3. **Food menu:** view restaurant menus and item descriptions/prices.
4. **Shopping cart:** add items, change quantities, and remove items by setting quantity to zero. A cart holds items from one restaurant at a time.
5. **Order placement:** provide a delivery address and place an order with an order ID.
6. **Online payment:** choose cash on delivery or a simulated demo card payment. No real card data is collected and no charge is made.
7. **Order tracking:** customers can see order status and payment status in their order history.
8. **Delivery management:** delivery partners can claim available orders and update delivery stages.

## Run locally

From this directory:

```powershell
python -m pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000. The SQLite database is created and seeded automatically. Set `FLASK_SECRET_KEY` to a unique secret before exposing the app beyond local development.

## Deploy to Render

The repository includes a Render Blueprint in `render.yaml`. In Render, choose **New > Blueprint**, select this repository and its `main` branch, then apply the Blueprint to create the Python web service.

The Blueprint uses Render's free instance plan and generates `FLASK_SECRET_KEY`. SQLite is stored in the service's ephemeral filesystem, so database contents can be lost when the service restarts or redeploys. Persistent disks require a paid Render plan.
