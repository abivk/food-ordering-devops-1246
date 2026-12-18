# food-ordering-devops-1246

Abishek V 
URK24CS1246


## Microservices

The independent Flask microservices implementation is under [microservices](microservices/). It includes the API gateway, eight CRUD services, local setup instructions, and Render deployment configuration.

### Render Blueprint

The repository's top-level [render.yaml](render.yaml) creates the microservices independently from the monolith. In the Render Dashboard:

1. Select **New +** → **Blueprint**.
2. Connect this repository and select the `main` branch.
3. Apply the Blueprint to create all eight backend services and the API gateway.
4. Use the gateway public URL for `/health` and `/api/...` requests.



