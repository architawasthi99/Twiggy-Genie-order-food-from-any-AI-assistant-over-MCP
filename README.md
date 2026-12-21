# Twiggy Genie – Order Food from Any AI Assistant over MCP

Twiggy Genie is an AI-powered food ordering platform designed to let users discover restaurants, explore menus and order food through natural-language conversations with AI assistants.

## Tech Stack

- Python
- FastAPI
- SQLAlchemy
- SQLite (local development)
- JWT Authentication
- Pydantic

## Current Implementation – Day 1

- FastAPI project foundation.
- SQLAlchemy database configuration and models.
- Imported 120 restaurants and 3,000 dishes from the provided dataset.
- Dataset verification.
- User registration and login.
- Secure password hashing using PBKDF2.
- JWT-based authentication.
- Get and update user profiles.
- Dietary preferences, allergens and default budget support.
- Evaluation token endpoint.

## Project Setup

### 1. Clone the repository

```bash
git clone https://github.com/architawasthi99/Twiggy-Genie-order-food-from-any-AI-assistant-over-MCP.git
cd Twiggy-Genie-order-food-from-any-AI-assistant-over-MCP
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

```powershell
Copy-Item .env.example .env
```

Update the JWT secret in `.env` before deployment.

### 5. Start the API

```bash
uvicorn app.main:app --reload
```

Open Swagger documentation:

http://127.0.0.1:8000/docs

## API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Health check |
| POST | `/api/eval/token` | Generate evaluation token |
| POST | `/api/auth/register` | Register user |
| POST | `/api/auth/login` | Login user |
| GET | `/api/auth/me` | Get user profile |
| PUT | `/api/auth/me` | Update user profile |

## Development Roadmap

- Day 1: Foundation, database, dataset import and authentication.
- Day 2: Restaurant, menu and cart APIs.
- Day 3: Remote MCP server and eight commerce tools.
- Day 4: AI agent, chat interface and voice ordering.
- Day 5: Safety guardrails and evaluation suite.
- Day 6: Deployment, documentation and final testing.

## Project Status

Day 1 foundation completed. Development is ongoing.