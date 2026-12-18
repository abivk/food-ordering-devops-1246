# Online Food Ordering Microservices

This Flask microservices implementation provides eight independently running APIs behind one API Gateway. Each service owns one SQLite database.

## Services

| Service | Gateway route | Local port | Database |
| --- | --- | --- | --- |
| User | `/api/users` | 5001 | `users.db` |
| Restaurant | `/api/restaurants` | 5002 | `restaurants.db` |
| Menu | `/api/menu` | 5003 | `menu_items.db` |
| Cart | `/api/cart` | 5004 | `cart_items.db` |
| Order | `/api/orders` | 5005 | `orders.db` |
| Payment | `/api/payments` | 5006 | `payments.db` |
| Tracking | `/api/tracking` | 5007 | `tracking_updates.db` |
| Delivery | `/api/deliveries` | 5008 | `deliveries.db` |
| API Gateway | `/` | 5000 | None |

## Local setup

Run these commands from this `microservices` directory:

```powershell
py -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Open nine terminal tabs, activate the virtual environment in each, and run:

```powershell
python user_service/app.py
python restaurant_service/app.py
python menu_service/app.py
python cart_service/app.py
python order_service/app.py
python payment_service/app.py
python tracking_service/app.py
python delivery_service/app.py
python api_gateway/app.py
```

Start the backend services before the gateway. Test:

- `http://127.0.0.1:5000/`
- `http://127.0.0.1:5000/health`
- `http://127.0.0.1:5000/api/users`
- `http://127.0.0.1:5000/api/restaurants`

Create a user:

```powershell
curl.exe -X POST http://127.0.0.1:5000/api/users `
  -H "Content-Type: application/json" `
  -d "{\"name\":\"Asha\",\"email\":\"asha@example.com\"}"
```

## API operations

Collection routes support `GET` and `POST`. Record routes support `GET`, `PUT`, `PATCH`, and `DELETE`, for example `/api/users/1`.

Required POST fields:

- `/api/users`: `name`, `email`
- `/api/restaurants`: `name`
- `/api/menu`: `restaurant_id`, `name`, `price`
- `/api/cart`: `user_id`, `menu_item_id`, `quantity`
- `/api/orders`: `user_id`, `items`, `total`
- `/api/payments`: `order_id`, `amount`, `method`
- `/api/tracking`: `order_id`, `status`
- `/api/deliveries`: `order_id`, `partner_name`

## Render deployment

Create nine Render Web Services from this repository and set the root directory to `microservices`.

| Render service | Start command |
| --- | --- |
| user-service | `gunicorn user_service.app:app` |
| restaurant-service | `gunicorn restaurant_service.app:app` |
| menu-service | `gunicorn menu_service.app:app` |
| cart-service | `gunicorn cart_service.app:app` |
| order-service | `gunicorn order_service.app:app` |
| payment-service | `gunicorn payment_service.app:app` |
| tracking-service | `gunicorn tracking_service.app:app` |
| delivery-service | `gunicorn delivery_service.app:app` |
| food-ordering-gateway | `gunicorn api_gateway.app:app` |

For each service, use build command `pip install -r requirements.txt`. After the eight backend services are live, set these gateway environment variables to their public HTTPS URLs without trailing slashes:

- `USER_SERVICE_URL`
- `RESTAURANT_SERVICE_URL`
- `MENU_SERVICE_URL`
- `CART_SERVICE_URL`
- `ORDER_SERVICE_URL`
- `PAYMENT_SERVICE_URL`
- `TRACKING_SERVICE_URL`
- `DELIVERY_SERVICE_URL`

SQLite files are local prototype data and are not uploaded to GitHub. Production deployments should use persistent managed databases.
