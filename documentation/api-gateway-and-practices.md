# API Gateway and Microservices Best Practices

## What is an API Gateway?

An API Gateway acts as a single entry point between client applications and multiple microservices. Instead of the client communicating directly with every service, requests are sent to the API Gateway. The gateway forwards each request to the appropriate microservice.

## Responsibilities of an API Gateway

1. **Centralized Entry Point** – Provides one common access point for client applications.
2. **Request Routing** – Directs incoming requests to the appropriate microservice.
3. **Authentication** – Helps verify the identity of users before allowing access.
4. **Rate Limiting** – Controls the number of requests received within a period.
5. **Request Management** – Can validate requests and combine responses from services.

## Example Request Flow

When a customer uses the food ordering application:

- Login request → User Service
- Restaurant search → Restaurant Service
- Food selection → Menu Service
- Order placement → Order Service
- Payment request → Payment Service

The API Gateway receives each request and routes it to the appropriate service.

## Five Microservices Best Practices

1. **Single Responsibility** – Each microservice should handle one specific business responsibility.
2. **Loose Coupling** – Services should communicate through defined APIs and should not depend too heavily on the internal working of other services.
3. **Independent Deployment** – A service should be deployable without requiring the entire application to be redeployed.
4. **Fault Isolation** – A failure in one service should be prevented from affecting the other services wherever possible.
5. **Independent Scaling** – Services should be scaled separately based on their workload.

## Application to the Food Ordering System

The application can use separate services for users, restaurants, menus, carts, orders, payments, delivery, and notifications. The API Gateway provides a common entry point and routes client requests to these services.
