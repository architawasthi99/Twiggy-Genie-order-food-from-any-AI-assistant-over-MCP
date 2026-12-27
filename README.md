# Twiggy Genie — Order Food from Any AI Assistant over MCP

Twiggy Genie is an AI-powered food discovery and ordering platform that allows users to discover restaurants, explore menus, manage carts, and place food orders through natural-language conversations with an AI assistant. It also exposes food-ordering capabilities through the Model Context Protocol (MCP), allowing compatible AI assistants to interact with the platform.

## Features

- **Restaurant discovery:** Search restaurants by city, cuisine, rating, and availability.
- **Menu exploration:** Browse dishes and filter by dietary preferences, Jain suitability, price, and allergens.
- **User authentication:** Email/password registration and login, Google sign-in, and Firebase phone authentication integration.
- **User profiles:** Manage profile information and dietary preferences.
- **Cart management:** Add items, update quantities, view carts, and validate cart contents.
- **AI food assistant:** Natural-language food discovery and ordering assistance powered by Gemini.
- **Order safety:** Review an order through a preview step before explicit confirmation.
- **Order management:** Place, track, and cancel orders.
- **Voice interaction:** Voice-enabled interaction through the frontend.
- **MCP integration:** Expose restaurant discovery and ordering operations through twelve MCP tools.

## Technology Stack

**Backend**
- Python
- FastAPI
- SQLAlchemy
- Neon PostgreSQL (production)
- SQLite (local development)
- Pydantic
- JWT authentication
- Firebase Admin SDK
- Google Auth
- Gemini API
- FastMCP

**Frontend**
- React 19
- Vite
- JavaScript
- Firebase Web SDK
- React Markdown
- CSS

**Testing and Development**
- Pytest
- ESLint
- Git and GitHub

## Project Architecture

The application follows a frontend-backend architecture:

1. The React frontend handles user interaction, authentication, restaurant discovery, cart management, and AI chat.
2. The FastAPI backend provides REST APIs, authentication, business logic, and database operations.
3. The database stores user, restaurant, menu, cart, and order information.
4. The Gemini-powered assistant handles natural-language food requests.
5. The MCP server exposes food discovery and ordering functionality to compatible AI clients.

For the detailed architecture diagram, data model, request flows, security considerations, and design trade-offs, see [ARCHITECTURE.md](ARCHITECTURE.md).

## Project Setup

### Prerequisites

- Python 3.10 or later
- Node.js and npm
- Git

### 1. Clone the repository

```bash
git clone https://github.com/architawasthi99/Twiggy-Genie-order-food-from-any-AI-assistant-over-MCP.git
cd Twiggy-Genie-order-food-from-any-AI-assistant-over-MCP
```

### 2. Set up the backend

Create and activate a virtual environment:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
pip install -r requirements.txt
```

Create the backend environment file:

```powershell
Copy-Item .env.example .env
```

Configure the required environment variables in `.env`:

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | Database connection string |
| `JWT_SECRET` | Secret used for JWT signing |
| `JWT_ALGORITHM` | JWT signing algorithm |
| `ACCESS_TOKEN_MINUTES` | Access token lifetime |
| `FIREBASE_CREDENTIALS_PATH` | Firebase Admin credentials path, when configured |
| `GOOGLE_CLIENT_ID` | Google OAuth client ID |
| `GEMINI_API_KEY` | Gemini API key |
| `MCP_SERVER_URL` | MCP server URL |
| `PUBLIC_BASE_URL` | Public backend base URL |
| `FRONTEND_ORIGIN` | Allowed frontend origin for CORS |

Use strong, private credentials in deployment. Never commit `.env` or private credential files. Replace the development JWT secret with a strong, randomly generated secret before deployment.

Start the backend:

```powershell
uvicorn app.main:app --reload
```

Backend URL: `http://127.0.0.1:8000`

Swagger API documentation: `http://127.0.0.1:8000/docs`

Health check: `http://127.0.0.1:8000/health`

### 3. Set up the frontend

Open a separate terminal:

```powershell
cd frontend
npm install
Copy-Item .env.example .env.local
```

Configure the Firebase web application and Google OAuth variables in `frontend/.env.local`:

- `VITE_FIREBASE_API_KEY`
- `VITE_FIREBASE_AUTH_DOMAIN`
- `VITE_FIREBASE_PROJECT_ID`
- `VITE_FIREBASE_STORAGE_BUCKET`
- `VITE_FIREBASE_MESSAGING_SENDER_ID`
- `VITE_FIREBASE_APP_ID`
- `VITE_GOOGLE_CLIENT_ID`

Start the frontend:

```powershell
npm run dev
```

Frontend URL: `http://localhost:5173`

Authentication providers require their respective provider configurations and authorized domains. Firebase phone authentication must be enabled and configured in the Firebase project.

## API Endpoints

The backend exposes REST APIs for the following application modules:

| Endpoint | Purpose |
|---|---|
| `/health` | Health check |
| `/api/eval/token` | Generate evaluation token |
| `/api/auth/register` | Register user |
| `/api/auth/login` | Email/password login |
| `/api/auth/me` | Get or update user profile |
| `/api/auth/google` | Google authentication |
| `/api/auth/firebase` | Firebase authentication |
| `/api/restaurants` | Restaurant discovery and menu operations |
| `/api/cart` | Cart operations |
| `/api/orders` | Order operations |
| `/api/ai` | AI assistant operations |
| `/mcp` | MCP server endpoint |

For exact request and response schemas, use the Swagger documentation at `/docs`.

## MCP Tool Interface

Twiggy Genie exposes the following twelve MCP tools:

| Tool | Purpose |
|---|---|
| `search_restaurants` | Search for restaurants |
| `get_menu` | Retrieve restaurant menus |
| `search_dishes` | Search for dishes |
| `add_to_cart` | Add items to the cart |
| `view_cart` | View cart contents |
| `update_cart_item` | Update cart item quantities |
| `remove_from_cart` | Remove cart items |
| `preview_order` | Preview an order before confirmation |
| `place_order` | Place an explicitly confirmed order |
| `track_order` | Track an order |
| `get_order_history` | Retrieve previous orders |
| `cancel_order` | Cancel an order |

The order workflow includes a preview and confirmation step to prevent unintended order placement.

MCP endpoint: `http://127.0.0.1:8000/mcp` (local development).

## Testing

Run backend tests from the repository root:

```powershell
python -m pytest -v
```

Build the frontend:

```powershell
cd frontend
npm run build
```

The project has been locally verified with:

- **Backend:** 38 passing automated tests.
- **Frontend:** Production build completed successfully.

These are local verification results. The application is also deployed using Vercel, Render, and Neon PostgreSQL.

## Test Access

Evaluators can create an account through the registration interface using their own test email and password.

Google sign-in requires an authorized Google OAuth client and, when applicable, an account included in the OAuth testing audience.

Firebase phone authentication requires a correctly configured Firebase project and supported authentication settings.

No personal passwords, API keys, or private test credentials are included in this repository.

## Security and Safety

- Passwords are stored using secure password hashing.
- JWT authentication protects authorized operations.
- Google ID tokens are verified by the backend.
- Firebase authentication is integrated for phone-based login.
- User-specific cart and order operations enforce user access.
- Sensitive configuration is supplied through environment variables.
- Order placement follows an explicit preview and confirmation workflow.
- Private credentials must never be committed to Git.

## AI Usage Log

AI assistance was used during development for the following activities:

- Debugging and troubleshooting.
- Reviewing implementation approaches.
- Improving documentation.
- Exploring edge cases and test scenarios.

Gemini is also used as the application's runtime AI provider for natural-language food assistance.

The developer reviewed, adapted, and tested the resulting implementation. AI assistance did not replace understanding or verification of the application code.

### Runtime AI usage

Gemini powers the application's natural-language food assistant. It interprets food requests and supports tool-based restaurant discovery, menu exploration, dietary filtering, cart operations, and order workflows. Order placement retains an explicit preview and confirmation step.

## Feature Status

| Feature | Status |
|---|---|
| React frontend | Implemented and deployed |
| FastAPI backend | Implemented and deployed |
| Email/password authentication | Implemented |
| Google sign-in | Implemented; production login verified |
| Firebase phone authentication | Integrated; verify with a test account |
| Restaurant and menu discovery | Implemented |
| Cart management | Implemented |
| Gemini AI assistant | Integrated |
| MCP server and 12 tools | Implemented |
| Order preview and confirmation | Implemented |
| Neon PostgreSQL production database | Configured and migrated |
| Automated backend tests | 38 passing locally |
| MCP external-client interoperability | Requires independent client verification |

## Production Deployment

- **Frontend:** https://twiggy-genie-order-food-from-any-ai-nu.vercel.app/
- **Backend:** https://twiggy-genie-api-f9zp.onrender.com
- **Health check:** https://twiggy-genie-api-f9zp.onrender.com/health
- **API documentation:** https://twiggy-genie-api-f9zp.onrender.com/docs
- **Database:** Neon PostgreSQL

The backend health endpoint has returned `{"status":"ok"}` after deployment. Google sign-in and frontend-to-backend connectivity have also been verified.

## Project Status

Twiggy Genie is deployed with a React frontend, FastAPI backend, Neon PostgreSQL database, Gemini-powered food assistant, authentication integrations, and MCP-based food-ordering tools.

Some integrations, including Firebase phone OTP and external MCP-client interoperability, should be independently tested in the target evaluation environment.
