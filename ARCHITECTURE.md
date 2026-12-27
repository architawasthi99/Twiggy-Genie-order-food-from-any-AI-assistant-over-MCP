# Twiggy Genie — System Architecture

## 1. Overview

Twiggy Genie is an AI-powered food discovery and ordering application built with a React frontend, FastAPI backend, SQLAlchemy ORM, and Model Context Protocol (MCP) integration.

The platform enables users to discover restaurants, explore menus, manage carts, interact with an AI food assistant, and place orders through an explicit confirmation workflow.

It supports both conventional REST API clients and compatible AI clients through MCP.

## 2. Architecture Diagram

```mermaid
flowchart TB
    U[User] --> FE[React 19 + Vite Frontend]
    FE -->|REST API / JWT| API[FastAPI Backend]

    API --> AUTH[Authentication Services]
    API --> REST[Restaurant, Menu, Cart and Order APIs]
    API --> AI[AI Assistant Service]

    AUTH --> GOOGLE[Google ID Token Verification]
    AUTH --> FIREBASE[Firebase Authentication]
    AUTH --> JWT[JWT Token Service]

    REST --> ORM[SQLAlchemy ORM]
    AI --> GEMINI[Gemini API]
    AI --> MCPCLIENT[MCP Client]

    ORM --> DB[(Neon PostgreSQL Production / SQLite Local)]

    CLIENT[External AI / MCP Client] -->|Streamable HTTP| MCP[FastMCP Server]
    MCP --> VERIFY[MCP Token Verification]
    VERIFY --> TOOLS[Authenticated MCP Tools]
    TOOLS --> ORM
```

## 3. Technology Stack

| Layer | Technology | Responsibility |
|---|---|---|
| Frontend | React 19, Vite | User interface and interactions |
| Backend | FastAPI | REST APIs and application logic |
| Validation | Pydantic | Request and response validation |
| ORM | SQLAlchemy | Database access and relationships |
| Database | Neon PostgreSQL in production; SQLite locally | Persistent application data |
| Authentication | JWT | Authenticated API access |
| Google Login | Google Auth | Server-side ID-token verification |
| Phone Authentication | Firebase | Phone authentication integration |
| AI | Gemini | Conversational food assistance |
| MCP | FastMCP | AI-client tool integration |
| Testing | Pytest | Backend automated tests |

## 4. Backend Structure

```text
app/
├── api/
│   ├── ai.py
│   ├── auth.py
│   ├── cart.py
│   ├── eval.py
│   ├── menus.py
│   ├── orders.py
│   └── restaurants.py
├── models/
│   ├── cart.py
│   ├── catalog.py
│   ├── order.py
│   ├── order_confirmation.py
│   └── user.py
├── schemas/
├── services/
│   ├── ai_service.py
│   ├── firebase_auth.py
│   ├── google_auth.py
│   ├── mcp_client.py
│   ├── security.py
│   └── tokens.py
├── config.py
├── database.py
├── main.py
├── mcp_auth.py
└── mcp_server.py
```

Responsibilities:

- `api/`: REST endpoint implementations.
- `models/`: SQLAlchemy database models.
- `schemas/`: Pydantic request and response schemas.
- `services/`: Authentication, AI, and shared business services.
- `main.py`: Initializes FastAPI and mounts MCP.
- `mcp_server.py`: Defines MCP tools and server configuration.
- `mcp_auth.py`: Handles MCP token verification.
- `config.py`: Loads environment-based application settings.
- `database.py`: Configures SQLAlchemy database connectivity and sessions.

## 5. Data Model

The primary database entities and their relationships are:

| Entity | Important Fields | Relationship |
|---|---|---|
| User | id, email, phone_number, firebase_uid, google_uid, diet, allergens, city, address, default_budget | Owns carts and orders |
| Restaurant | id, source_id, name, city, cuisine, rating, is_open | Has multiple dishes |
| Dish | id, restaurant_id, name, price, availability, dietary attributes, allergens | Belongs to a restaurant |
| Cart | id, user_id, restaurant_id | Belongs to a user and restaurant |
| CartItem | id, cart_id, dish_id, quantity | Connects a cart to dishes |
| Order | id, user_id, restaurant_id, status, total_amount, delivery_address | Belongs to a user |
| OrderItem | id, order_id, dish_id, dish_name, price, quantity | Belongs to an order |
| OrderConfirmation | confirmation_id, user_id, cart_id, cart_snapshot, total_amount, expires_at, used_at | Stores temporary order confirmation |

### Entity Relationships

```mermaid
erDiagram
    USER ||--o{ CART : owns
    USER ||--o{ ORDER : places
    RESTAURANT ||--o{ DISH : offers
    RESTAURANT ||--o{ CART : receives
    RESTAURANT ||--o{ ORDER : receives
    CART ||--o{ CART_ITEM : contains
    DISH ||--o{ CART_ITEM : selected
    ORDER ||--o{ ORDER_ITEM : contains
    DISH ||--o{ ORDER_ITEM : references
    USER ||--o{ ORDER_CONFIRMATION : requests
    CART ||--o{ ORDER_CONFIRMATION : snapshots
```

Order items retain dish names and prices at purchase time. Order confirmations retain a cart snapshot so that the application can validate the contents before creating an order.

## 6. Request Flows

### 6.1 Authentication Flow

1. The frontend submits registration or login details.
2. FastAPI validates the request.
3. Google ID tokens are verified server-side for Google login.
4. Firebase authentication is used for phone authentication.
5. Email/password authentication uses the application's password verification process.
6. The backend issues application JWT tokens for authenticated API access.
7. Protected endpoints validate the supplied token and identify the authenticated user.

### 6.2 Restaurant Discovery Flow

1. The frontend requests restaurants using search and filter parameters.
2. FastAPI validates the request.
3. SQLAlchemy queries the restaurant data.
4. The backend returns matching restaurants.
5. Menu endpoints provide dish details and filtering options.

### 6.3 Cart Flow

1. An authenticated user selects dishes.
2. The frontend sends cart operations to the backend.
3. The backend validates the user's cart ownership and dish information.
4. Cart items are stored and retrieved through SQLAlchemy.
5. Cart validation checks quantities and relevant dish availability.

### 6.4 Order Preview and Confirmation Flow

1. The user requests an order preview.
2. The backend validates the cart and calculates the subtotal, delivery fee, and total.
3. An order confirmation record is created with a unique confirmation ID and expiration time.
4. The user reviews the order details.
5. The user explicitly confirms the order.
6. The backend validates ownership, expiry, cart contents, prices, and dish availability again.
7. The backend prevents reuse of the same confirmation.
8. The order and order items are persisted, and the cart is cleared.

### 6.5 MCP Integration Flow

1. An MCP-compatible client connects to the `/mcp` endpoint.
2. The MCP server verifies the supplied authentication token.
3. The client discovers the available tools.
4. The client invokes a tool with the required parameters.
5. The tool performs the corresponding operation using authenticated user context.
6. Results are returned to the MCP client.

Order placement follows the preview and explicit confirmation workflow.

## 7. MCP Tool Interface

The MCP server exposes these twelve tool names:

1. `search_restaurants`
2. `get_menu`
3. `search_dishes`
4. `add_to_cart`
5. `view_cart`
6. `update_cart_item`
7. `remove_from_cart`
8. `preview_order`
9. `place_order`
10. `track_order`
11. `get_order_history`
12. `cancel_order`

These tool names are part of the integration interface. Keep them consistent across the server implementation, documentation, and compatible MCP clients.

Order placement follows the preview and explicit confirmation workflow.

## 8. Security Considerations

- Passwords are stored as hashes rather than plaintext.
- Google ID tokens are verified by the backend.
- JWT authentication protects application endpoints.
- Firebase phone authentication is retained as an authentication option.
- MCP tools use authenticated user context.
- Cart and order operations validate ownership.
- Order confirmations expire after 10 minutes.
- Confirmation records cannot be reused.
- Prices and availability are revalidated before order creation.
- Orders above ₹2,000 require additional consent.
- API keys and private credentials are loaded through environment variables.
- Production deployments should use HTTPS and appropriately restricted authentication-provider settings.
- Environment files, database files, private keys, and service-account credentials must not be committed to Git.

## 9. Design Trade-offs

### 9.1 PostgreSQL in Production and SQLite Locally

Neon PostgreSQL provides the hosted production database. SQLite remains available as a lightweight local development default. SQLAlchemy provides a common ORM layer across both database engines.

### 9.2 REST and MCP

REST supports the web application's conventional request-response workflow. MCP exposes application capabilities as tools for compatible AI clients without requiring a separate implementation of the underlying business logic.

### 9.3 Multiple Authentication Methods

Email/password, Google sign-in, and Firebase phone authentication support different user preferences. Provider-specific configuration is kept separate from application token-based authorization.

### 9.4 Order Preview and Confirmation

Separating preview from confirmation prevents an AI assistant or client from silently placing an order. Expiration, cart snapshots, ownership checks, and revalidation reduce stale or unintended transactions.

### 9.5 External AI Service

Gemini provides conversational AI capabilities without requiring the application to host its own language model. AI functionality depends on valid external API configuration.

### 9.6 Hosted Database

Neon PostgreSQL is used for production persistence, while SQLite supports local development. Hosted database operation still requires secure credentials, backups, and operational monitoring.

### 9.7 Environment-Based Configuration

Separating configuration from source code makes it easier to use different credentials and settings for development, testing, and production.

## 10. Configuration and Deployment

Backend configuration is provided through the root `.env` file. Frontend configuration is provided through `frontend/.env.local`.

Use the committed `.env.example` files as templates. Never commit actual credentials.

### Local Development Services

| Service | Local URL |
|---|---|
| Frontend | http://localhost:5173 |
| Backend | http://127.0.0.1:8000 |
| Swagger API documentation | http://127.0.0.1:8000/docs |
| Health check | http://127.0.0.1:8000/health |
| MCP endpoint | http://127.0.0.1:8000/mcp |

### Production Considerations

- Configure production environment variables securely.
- Use HTTPS for frontend and backend communication.
- Configure Google OAuth authorized origins.
- Configure Firebase authentication for the production domain.
- Use Neon PostgreSQL for production persistence; SQLite is the local development default.
- Set a strong JWT secret.
- Keep private credentials outside the repository.
- Verify the deployed frontend, backend, REST APIs, and MCP endpoint independently.

### Deployed Services

| Service | Production URL |
|---|---|
| Frontend | https://twiggy-genie-order-food-from-any-ai-nu.vercel.app/ |
| Backend | https://twiggy-genie-api-f9zp.onrender.com |
| Health check | https://twiggy-genie-api-f9zp.onrender.com/health |
| API documentation | https://twiggy-genie-api-f9zp.onrender.com/docs |
| Database | Neon PostgreSQL |

The backend health endpoint was verified after deployment. Production authentication and provider settings must remain configured in their respective hosting dashboards.