# PACE Bot — Clean Energy Career Chatbot

UNSW COMP3900 Capstone Project 2025 T1 · Developed **April 2025**

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Key Technical Achievements](#2-key-technical-achievements)
3. [Tech Stack](#3-tech-stack)
4. [Repository Structure](#4-repository-structure)
5. [System Architecture](#5-system-architecture)
6. [Features](#6-features)
7. [Backend Deep Dive](#7-backend-deep-dive)
   - [API Routes](#api-routes)
   - [Services Layer](#services-layer)
   - [AI & Chat Pipeline](#ai--chat-pipeline)
   - [Vector Database (Qdrant)](#vector-database-qdrant)
   - [Knowledge Graph (Neo4j)](#knowledge-graph-neo4j)
   - [Web Scraping (Crawl4AI)](#web-scraping-crawl4ai)
   - [Authentication System](#authentication-system)
   - [Chat Storage (MongoDB)](#chat-storage-mongodb)
8. [Frontend Deep Dive](#8-frontend-deep-dive)
   - [Pages & Routes](#pages--routes)
   - [Component Library](#component-library)
   - [Authentication Flow](#authentication-flow)
9. [Data Models](#9-data-models)
10. [Getting Started](#10-getting-started)
11. [Testing](#11-testing)
12. [Deployment](#12-deployment)

---

## 1. Project Overview

**PACE Bot** is an AI-powered conversational career guidance platform purpose-built for the **clean energy sector**. It helps job seekers, university students, career changers, and high school students discover career opportunities in renewable energy, sustainable technology, and environmental roles — all through a natural-language chat interface.

Users describe their background (skills, location, experience level, field of study) and PACE Bot:

- Recommends **real, scraped job listings** from Australian job boards using semantic search
- Explains **required skills and qualifications** for any clean energy role using a knowledge graph
- Identifies **skill gaps** between a user's current role and their target role
- Suggests **relevant university courses** (including UNSW offerings) to fill those gaps
- Maintains **persistent, multi-turn conversation history** so users can continue sessions later

The application was conceived to address the growing need to expand Australia's clean energy workforce by making career information in the sector more accessible and personalised.

---

## 2. Key Technical Achievements

| Achievement | Technology Used |
|---|---|
| Multi-database architecture (4 databases, each optimised for its data type) | PostgreSQL, MongoDB, Qdrant, Neo4j |
| Semantic job and course search via dense vector embeddings | SentenceTransformers (`all-MiniLM-L6-v2`), Qdrant |
| Knowledge graph for career pathway reasoning (skill gaps, role transitions) | Neo4j with Cypher queries + fuzzy text indexes |
| LLM-powered conversational AI with structured JSON output | GPT-4.1 via OpenRouter API |
| Real-time streaming LLM responses (token-by-token) | FastAPI `StreamingResponse` + OpenRouter streaming |
| Automated job scraping pipeline with LLM-based data extraction | Crawl4AI async crawler, GPT extraction strategy |
| Secure authentication with email verification and password reset | JWT (access + refresh tokens), bcrypt, aiosmtplib |
| Containerised, one-command full-stack deployment | Docker Compose (5 services) |
| 80%+ backend test coverage across 5 test modules (~2,200 lines of tests) | pytest, pytest-cov |
| Dynamic, user-segment-aware system prompt engineering | Custom `create_system_prompt()` service |

---

## 3. Tech Stack

### Frontend

| Layer | Technology | Version |
|---|---|---|
| Framework | React + Vite | React 18.2.0, Vite 4.3.9 |
| Styling | Tailwind CSS + PostCSS | 4.0.14 |
| UI Components | Material-UI (MUI) | 6.4.7 |
| Routing | React Router DOM | 7.4.0 |
| Chat Rendering | react-markdown | 10.1.0 |
| Typing Animation | typed.js | 2.1.0 |
| Location Picker | country-state-city | 3.2.1 |
| Icons | Lucide React, MUI Icons | — |
| Testing | Cypress (E2E + Component) | 14.3.1 |
| Linting | ESLint | 9.21.0 |

### Backend

| Layer | Technology | Notes |
|---|---|---|
| Framework | FastAPI + Uvicorn | Async Python web framework |
| Language | Python 3.10+ | |
| Relational DB | PostgreSQL 16 | User accounts, auth tokens |
| NoSQL DB | MongoDB | Chat history, conversation metadata |
| Vector DB | Qdrant | Semantic search for jobs & courses |
| Graph DB | Neo4j | Career knowledge graph |
| ORM | SQLAlchemy | PostgreSQL access |
| Embeddings | SentenceTransformers | `all-MiniLM-L6-v2` (384-dim vectors) |
| LLM | GPT-4.1 via OpenRouter | Chat + structured JSON extraction |
| Web Scraping | Crawl4AI | Async browser-based crawler |
| Auth | PyJWT, bcrypt, passlib | JWT access/refresh token model |
| Email | aiosmtplib | Async SMTP for verification + reset |
| Testing | pytest, pytest-cov | |
| Code Quality | pylint | |

### DevOps

| Tool | Purpose |
|---|---|
| Docker + Docker Compose | Full-stack containerisation |

---

## 4. Repository Structure

```
.
├── backend/                        FastAPI application
│   ├── main.py                     App entry point — CORS, router registration, startup
│   ├── routes/                     HTTP layer (thin; delegates to services)
│   │   ├── auth.py                 Register, login, verify, reset, delete account
│   │   └── chat.py                 Chat send/stream, history, metadata CRUD
│   ├── services/                   Business logic — the substance of the backend
│   │   ├── chat.py                 ChatService — orchestrates the 9-step message pipeline
│   │   ├── llm.py                  LLMService — OpenRouter calls, intent parsing, Qdrant search
│   │   ├── knowledge_graph.py      Neo4j Cypher queries — skills, roles, gaps, qualifications
│   │   ├── mongodb.py              Conversation persistence and chat metadata
│   │   ├── auth_db.py              PostgreSQL user store, JWT issue/verify, email dispatch
│   │   └── system_prompt.py        Dynamic prompt construction per user segment
│   ├── models/                     Pydantic + SQLAlchemy schemas
│   ├── tests/                      pytest suite — one module per service
│   ├── job_scraper/                Standalone scraping pipeline (run offline, not at request time)
│   │   ├── scrape_search.py        Stage 1 — collect job links from search pages
│   │   ├── scrape_jobs.py          Stage 2 — crawl each listing, LLM-extract to schema
│   │   ├── scrapers/               Crawl4AI wrappers (base, search, details)
│   │   ├── pipelines/              Qdrant upsert + null-record cleanup
│   │   └── data/                   Scraped output (job_links.json, job_listings.json)
│   └── neo4j_pipeline/             Knowledge-graph construction (run once to seed Neo4j)
│       ├── datagen.py              LLM-generates the clean-energy role/skill dataset
│       └── to_neo4j.py             Loads that dataset into Neo4j as nodes and relationships
│
├── frontend/                       React + Vite client
│   ├── src/
│   │   ├── App.jsx                 Route table and top-level layout
│   │   ├── pages/                  Route-level screens (HomePage, auth/, chat/)
│   │   ├── components/             Reusable UI — sidebar, modals, job cards, forms
│   │   ├── services/apiService.js  Single fetch wrapper — attaches JWT to every request
│   │   └── utils/                  Streaming response reader, form field mappings
│   └── tests/                      Cypress component and E2E specs
│
├── docker-compose.yaml             5-service stack — Postgres, backend, frontend
└── env-setup.sh                    Generates backend/.env (placeholders — fill in your own)
```

**Start here.** To follow the interesting path through the system, read in this order:

1. `backend/routes/chat.py` — where a user message enters the backend
2. `backend/services/chat.py` — `process_message()`, the 9-step orchestration described in [§7](#7-backend-deep-dive)
3. `backend/services/llm.py` — intent extraction and the two Qdrant searches
4. `backend/services/knowledge_graph.py` — the Neo4j enrichment that makes answers pathway-aware

The scraper (`backend/job_scraper/`) and the graph builder (`backend/neo4j_pipeline/`) are **offline pipelines**. They populate Qdrant and Neo4j ahead of time and are not invoked during a chat request.

---

## 5. System Architecture

```
┌────────────────────────────────────────────────────────────┐
│                  FRONTEND  (Port 5173)                      │
│   React + Vite · Tailwind CSS · Material-UI                 │
│                                                             │
│  ┌──────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │ Auth     │  │ Chat UI      │  │ Job / Course Cards   │  │
│  │ Pages    │  │ + Sidebar    │  │ (rendered from JSON) │  │
│  └──────────┘  └──────────────┘  └──────────────────────┘  │
└────────────────────────┬───────────────────────────────────┘
                         │  REST API (JWT Bearer)
┌────────────────────────▼───────────────────────────────────┐
│                  BACKEND  (Port 8000)                       │
│   FastAPI + Uvicorn                                         │
│                                                             │
│  ┌──────────────┐  ┌───────────────────────────────────┐   │
│  │ /auth routes │  │ /api/chat routes                  │   │
│  │  Register    │  │  POST /api/chat (+ streaming)     │   │
│  │  Login       │  │  GET  /api/chat/{id}              │   │
│  │  Verify      │  │  GET  /api/chat/metadata          │   │
│  │  Reset Pwd   │  │  PUT  /api/chat/metadata/{id}     │   │
│  │  Delete Acct │  │  DELETE /api/chat/delete/...      │   │
│  └──────────────┘  └───────────────────────────────────┘   │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │                  SERVICES LAYER                     │   │
│  │  ChatService · LLMService · KnowledgeGraphService   │   │
│  │  AuthDBService · MongoDBService · SystemPromptSvc   │   │
│  └─────────────────────────────────────────────────────┘   │
└──────┬─────────────┬────────────────┬──────────┬───────────┘
       │             │                │          │
  ┌────▼───┐   ┌─────▼──┐   ┌────────▼─┐  ┌────▼────┐
  │Postgres│   │MongoDB │   │  Qdrant  │  │  Neo4j  │
  │ Auth   │   │ Chats  │   │ Jobs     │  │ Career  │
  │ Users  │   │ History│   │ Courses  │  │ Graph   │
  └────────┘   └────────┘   └────────┬─┘  └─────────┘
                                      │
                               ┌──────▼──────┐
                               │  Crawl4AI   │
                               │  Job Scraper│
                               │  (offline)  │
                               └─────────────┘
```

**Design Principles:**
- **Separation of concerns** — routes, services, and models are fully decoupled
- **Polyglot persistence** — each database is chosen for its specific data access pattern
- **Async throughout** — FastAPI + async drivers for all database and HTTP operations
- **Stateless API** — JWT tokens carry identity; no server-side sessions

---

## 6. Features

### Core Functionality
- 💬 **Conversational job search** — natural language queries like "I'm a solar technician in Sydney looking for senior roles"
- 🎯 **Semantic job recommendations** — vector similarity search returns the most contextually relevant listings, not just keyword matches
- 🗺️ **Career pathway guidance** — knowledge graph answers "what skills do I need to become a Wind Energy Engineer?"
- 📊 **Skill gap analysis** — compare current role vs target role and see exactly which skills are missing
- 🎓 **Course recommendations** — matched university courses to fill skill gaps
- 💡 **Follow-up suggestions** — LLM generates 3 suggested follow-up questions after every response

### User Experience
- 📱 **Responsive design** — works on desktop and mobile
- ⚡ **Real-time streaming** — LLM tokens stream to the UI as they are generated
- 🗂️ **Conversation management** — create, rename, edit context for, and delete conversations
- 👤 **User context** — personalise responses by providing name, role type, field of study, and location
- 🌏 **Australian location filtering** — filter jobs by 8 major Australian cities

### Security & Accounts
- 📧 **Email verification** — accounts require email verification before login is allowed
- 🔒 **Secure password reset** — time-limited reset tokens sent to verified email addresses
- 🔑 **JWT authentication** — short-lived access tokens (15 min) paired with 7-day refresh tokens
- 🗑️ **Account deletion** — full GDPR-style deletion of user data including all chat history

---

## 7. Backend Deep Dive

> File paths in this section are relative to `backend/`.

### API Routes

#### Authentication — `/auth`

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/auth/register` | Register a new user (triggers verification email) |
| `GET` | `/auth/verify-email` | Verify email using URL token |
| `POST` | `/auth/login` | Authenticate user, receive JWT access + refresh tokens |
| `POST` | `/auth/logout` | Invalidate server-side refresh token |
| `POST` | `/auth/reset-password-req` | Request a password reset email |
| `POST` | `/auth/reset-password` | Reset password with emailed token |
| `DELETE` | `/auth/delete-account` | Delete account (requires password confirmation) |

#### Chat — `/api/chat`

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/chat` | Send a message; returns AI response (supports `stream=true`) |
| `GET` | `/api/chat/metadata` | List all conversations for the authenticated user |
| `GET` | `/api/chat/{conversation_id}` | Fetch full message history of a conversation |
| `GET` | `/api/chat/metadata/{conversation_id}` | Get metadata (title, context) for a single conversation |
| `PUT` | `/api/chat/metadata/{conversation_id}` | Update user context attached to a conversation |
| `DELETE` | `/api/chat/delete/all` | Delete all conversations for user |
| `DELETE` | `/api/chat/delete/{conversation_id}` | Delete a single conversation |

---

### Services Layer

#### `ChatService` (`services/chat.py`)
Orchestrates the full chat lifecycle. The `process_message()` method:
1. Creates a new conversation in MongoDB or fetches an existing one
2. Stores the incoming user message
3. Calls `LLMService.gen_query()` to parse the user's intent into structured search parameters (skill, role, location, seniority, etc.)
4. Calls `KnowledgeGraphService` to enrich the context with Neo4j data (roles by skill, skill gaps, qualifications, etc.)
5. Calls `LLMService.recommend_jobs()` and `recommend_courses()` for Qdrant semantic search results
6. Builds a dynamic system prompt via `create_system_prompt()`
7. Calls `LLMService.generate()` with the full conversation history
8. Stores the assistant's response in MongoDB
9. Returns a `ChatResponse` or `StreamingResponse`

#### `LLMService` (`services/llm.py`)
Wraps all interactions with the LLM and the vector database:
- `generate(messages, stream, system_prompt)` — Calls GPT-4.1 via OpenRouter; supports token streaming
- `gen_query(messages)` — Sends conversation history to the LLM to extract structured intent (job vs course search, extracted skill, location, seniority, etc.) as a JSON object
- `recommend_jobs(k, query, location, seniority)` — Encodes query with SentenceTransformers and performs a filtered cosine-similarity search in Qdrant
- `recommend_courses(k, course_area_and_study_level)` — Semantic search in the `unsw_courses` Qdrant collection
- `generate_title(messages)` — Generates a short auto-title for a new conversation

#### `KnowledgeGraphService` (`services/knowledge_graph.py`)
Queries Neo4j to surface career-domain knowledge:
- `search_roles_by_skill(skill, threshold, limit)` — Which roles need this skill?
- `search_skills_by_role(role, threshold, limit)` — What skills does this role require?
- `search_qualifications_by_role(role, threshold, limit)` — What degrees/certs are needed?
- `find_skill_gap(current_role, target_role, threshold)` — What skills must I develop for a role transition?
- `search_roles_by_area(area, threshold, limit)` — What roles exist in a given career area?

All searches use Neo4j **full-text fuzzy indexes** (`~`) to tolerate spelling variations.

#### `AuthDBService` (`services/auth_db.py`)
Manages all PostgreSQL authentication operations:
- Password hashing with bcrypt
- JWT generation: access tokens (HS256, 15-min expiry) and refresh tokens (7-day expiry)
- Email verification token lifecycle
- Password reset token generation and expiry enforcement
- Cascading account deletion (PostgreSQL → MongoDB)

#### `MongoDBService` (`services/mongodb.py`)
Handles two MongoDB collections:
- **`chat_metadata`** — conversation titles, creation timestamps, user context
- **`chat_history`** — full message arrays per conversation (role, content, timestamp)

#### `SystemPromptService` (`services/system_prompt.py`)
Dynamically builds the LLM's system prompt based on:
- **User segment** (K–12 student, university student, recent graduate, professional, career changer)
- **Retrieved job listings** from Qdrant (embedded in the prompt context)
- **Knowledge graph results** from Neo4j (skills, qualifications, career areas)
- **Course suggestions** from Qdrant
- Instructs the LLM to output a structured JSON object with `job_recommendations[]` and `follow_ups[]` fields that the frontend parses to render job cards and suggestion buttons

---

### AI & Chat Pipeline

```
User Message
     │
     ▼
gen_query()         ← Parse intent: skill, location, seniority, query string
     │
     ├──► Neo4j     ← Enrich with graph: related roles, skills, qualifications
     │
     ├──► Qdrant    ← Semantic job search (SentenceTransformers embeddings)
     │
     ├──► Qdrant    ← Semantic course search
     │
     ▼
create_system_prompt()  ← Inject job data + graph data + user segment guidance
     │
     ▼
GPT-4.1 (OpenRouter)    ← Generate response (plain text + embedded JSON block)
     │
     ▼
MongoDB              ← Store assistant message
     │
     ▼
Frontend             ← Parse JSON block → render JobCards + follow-up buttons
```

**Embedding model:** `sentence-transformers/all-MiniLM-L6-v2` (384-dimensional dense vectors)
**LLM:** GPT-4.1 via OpenRouter (allows model swapping without code changes)
**Streaming:** FastAPI `StreamingResponse` yields tokens from OpenRouter's streaming API directly to the browser

---

### Vector Database (Qdrant)

Two collections are maintained in Qdrant:

| Collection | Content | Vector dimensions | Filter fields |
|---|---|---|---|
| `jobs` | Scraped clean energy job listings | 384 | `location`, `seniority` |
| `unsw_courses` | University course descriptions | 384 | `study_level` |

**Job payload fields:** `title`, `company`, `location`, `salary`, `seniority`, `skills`, `experience`, `postedDate`, `summary`, `url`, `search_location`

Queries encode the user's natural language search into a 384-dim embedding and retrieve the top-k most similar results, optionally filtered by the structured `location` and `seniority` fields extracted by `gen_query()`.

---

### Knowledge Graph (Neo4j)

The graph models the clean energy job domain as a network of interconnected entities:

```
(JobRole)-[:REQUIRES_SKILL]→(Skill)
(JobRole)-[:TYPICALLY_REQUIRES]→(QualificationType)
(JobRole)-[:PART_OF]→(CareerArea)
```

**Full-text indexes** allow fuzzy matching on role names, skill names, qualification types, and career areas. This means a query for "solar engineer" will also match "Solar Panel Engineer" and "Solar Energy Systems Engineer".

The graph data was generated by the custom **`neo4j_pipeline/`** module (`datagen.py` → `to_neo4j.py`), which creates nodes and relationships from a structured dataset of clean energy roles.

---

### Web Scraping (Crawl4AI)

The `job_scraper/` module is an offline pipeline that populates Qdrant with real job data:

1. **`JobSearchScraper`** (`scrapers/search.py`) — Crawls job board search result pages (e.g., Seek Australia) and extracts job URLs, titles, and company names
2. **`JobDetailsScraper`** (`scrapers/details.py`) — For each URL, crawls the job detail page and uses **GPT's `LLMExtractionStrategy`** to extract structured fields: salary, required skills, experience level, description
3. Results are validated against Pydantic schemas and uploaded to Qdrant via the embedding pipeline

**Technology:** Crawl4AI's `AsyncWebCrawler` with `BrowserConfig` (headless Chromium) and page caching to avoid redundant requests.

---

### Authentication System

| Component | Implementation |
|---|---|
| Password storage | bcrypt (salted hash via passlib) |
| Access token | JWT (HS256), 15-minute expiry |
| Refresh token | JWT (HS256), 7-day expiry, stored server-side in PostgreSQL |
| Email verification | Random URL-safe token embedded in verification link |
| Password reset | Time-limited token (stored with expiry in PostgreSQL) |
| Account deletion | Cascades: removes PostgreSQL row and all MongoDB chat data |

The frontend stores only the access token in `localStorage`. Every API request that requires authentication includes `Authorization: Bearer <token>` in the request header.

---

### Chat Storage (MongoDB)

MongoDB was chosen for chat data because conversation messages are naturally document-structured and do not require relational joins.

- **Collection `chat_metadata`:** `{ user_id, chat_id, title, created_at, user_context }`
- **Collection `chat_history`:** `{ user_id, chat_id, messages: [{ role, content, created_at }] }`

User context (name, role type, field of study, location) is stored alongside each conversation so that the system prompt can be personalised on every message.

---

## 8. Frontend Deep Dive

### Pages & Routes

| Route | Page | Auth Required |
|---|---|---|
| `/home` | Home — welcome screen with typing animation | No |
| `/login` | Login — email + password form | No |
| `/register` | Register — email + password registration | No |
| `/verify-email` | Email verification (token from URL query param) | No |
| `/forgot-password` | Request password reset email | No |
| `/reset-password` | Reset password (token from URL query param) | No |
| `/chat` | New chat session with context form | ✅ Yes |
| `/chat/:conversationId` | Resume existing conversation | ✅ Yes |

Protected routes are guarded by the `ProtectedRoute` wrapper component, which checks for a valid JWT in `localStorage` and redirects unauthenticated users to `/login`.

---

### Component Library

> Paths are relative to `frontend/src/`. Note that the chat surface lives under
> `pages/chat/` rather than `components/` — those files are route-scoped, not shared.

#### Layout

| Component | File | Purpose |
|---|---|---|
| `SideBar` | `components/SideBar.jsx` | Lists all user conversations; rename, edit context, delete per conversation |
| `ChatHeader` | `pages/chat/ChatHeader.jsx` | Current conversation info with a settings icon |
| `SettingsPopup` | `components/SettingsPopup.jsx` | Modal for account settings, delete account, delete all chats |
| `ProtectedRoute` | `components/ProtectedRoute.jsx` | Route guard — checks JWT, redirects to `/login` |

#### Chat

| Component | File | Purpose |
|---|---|---|
| `InitialChatForm` | `components/InitialChatForm.jsx` | Multi-step wizard capturing user context (name → user type → field/role → location) |
| `ChatInput` | `pages/chat/ChatInput.jsx` | Text area with send button; handles streaming and loading states |
| `ChatMessage` | `pages/chat/ChatMessage.jsx` | Renders a single message with full Markdown support |
| `MarkdownCode` | `pages/chat/MarkdownCode.jsx` | Syntax-highlighted code block renderer (inside markdown) |
| `JobCard` | `components/JobCard.jsx` | Recommended job card (title, company, salary, skills, seniority, posted date, link) |

#### Modals

| Component | File | Purpose |
|---|---|---|
| `DeleteChatModal` | `components/DeleteChatModal.jsx` | Confirms single conversation deletion |
| `DeleteAllChatsModal` | `components/DeleteAllChatsModal.jsx` | Confirms clearing all conversations |
| `DeleteAccountModal` | `components/DeleteAccountModal.jsx` | Requires password re-entry to confirm account deletion |
| `EditChatForm` | `components/EditChatForm.jsx` | Edit user context for an existing conversation |
| `ErrorModal` | `components/ErrorModal.jsx` | Displays error messages in a consistent format |

#### Helpers

| Component | File | Purpose |
|---|---|---|
| `TypingText` | `components/TypingText.jsx` | Typewriter animation for the home page heading |
| `HomeAnimation` | `components/HomeAnimation.jsx` | Animated welcome text sequence |

---

### Authentication Flow

```
Register → (email sent) → Verify Email → Login → JWT stored in localStorage
                                                        │
                                          All /api/* requests include:
                                          Authorization: Bearer <token>
                                                        │
                                          Backend validates JWT → extracts user_id
```

---

## 9. Data Models

### User (PostgreSQL)

```sql
users (
    id                      UUID PRIMARY KEY,
    email                   VARCHAR UNIQUE NOT NULL,
    password                VARCHAR NOT NULL,           -- bcrypt hash
    is_verified             BOOLEAN DEFAULT FALSE,
    email_verification_token VARCHAR,
    refresh_token           VARCHAR,
    reset_password_token    VARCHAR,
    reset_password_expires  TIMESTAMPTZ
)
```

### Chat Models (Pydantic)

```python
UserContext:
    name, userType, userTypeDisplay
    fieldOfStudy | currentField (with display variants)
    country, state, city, locationDisplay
    context, formattedMessage

ChatRequest:
    conversation_id: Optional[UUID]
    message: str
    user_context: Optional[UserContext]

Message:
    id: UUID
    role: Literal["user", "assistant"]
    content: str
    created_at: datetime
```

---

## 10. Getting Started

### Prerequisites
- Docker Desktop (or Docker + Docker Compose CLI)

### Clone the Repository
```bash
git clone https://github.com/dhwanu19/job-scraper-and-recommender.git
cd job-scraper-and-recommender
```

### Configure Environment Variables

Run the interactive setup script to configure all API keys and service URLs:

```bash
bash env-setup.sh
```

You will be prompted for:
- `OPENROUTER_API_KEY` — LLM API access (OpenRouter)
- `OPENAI_API_KEY` — Used by the Crawl4AI extraction strategy
- `QDRANT_URL` + `QDRANT_API_KEY` — Qdrant cloud or local instance
- `NEO4J_URI` + `NEO4J_USER` + `NEO4J_PASSWORD` — Neo4j AuraDB or local
- `MONGODB_URI` — MongoDB Atlas or local
- `JWT_ACCESS_SECRET` + `JWT_REFRESH_SECRET` — Random secret strings
- `EMAIL_*` — SMTP credentials for sending verification / reset emails

### Start the Application (Docker)

```bash
docker compose up --build
```

This starts five services: PostgreSQL, MongoDB, the FastAPI backend, the React frontend, and Qdrant (if configured locally). The first build may take a few minutes to download images and install dependencies.

| Service | URL |
|---|---|
| Frontend (React) | http://localhost:5173 |
| Backend API | http://localhost:8000 |
| API Documentation | http://localhost:8000/docs |
| PostgreSQL | localhost:5433 |

---

## 11. Testing

### Backend Tests

Tests are located in `backend/tests/` and cover five modules:

| File | Lines | What is tested |
|---|---|---|
| `test_auth.py` | ~700 | Registration, email verification, login, logout, password reset, account deletion, JWT lifecycle |
| `test_llm.py` | ~620 | LLM generation, title generation, job/course recommendations, query parsing, streaming, error handling |
| `test_mongodb.py` | ~430 | Chat metadata and history CRUD, user chat operations |
| `test_knowledge_graph.py` | ~245 | Neo4j connection, fuzzy search functions, deduplication |
| `test_chat.py` | ~210 | Full message processing flow, conversation management |

**Run all backend tests with coverage:**
```bash
PYTHONPATH=$(pwd)/backend pytest --cov --cov-config=.coveragerc --cov-report=term --cov-report=html backend/tests
```

### Frontend Tests (Cypress)

E2E and component tests are located in `frontend/cypress/`.

```bash
# Interactive Cypress GUI
cd frontend
npm run cy:open

# Headless (CI) mode
cd frontend
npm run cy:run
```

---

## 12. Deployment

The application ships as a multi-container Docker Compose stack:

```yaml
services:
  postgres_db:   # PostgreSQL 16  — user auth data
  backend:       # FastAPI / Uvicorn — port 8000
  frontend:      # Vite dev server  — port 5173
```

**Volumes:**
- `postgres_data` — persistent PostgreSQL storage survives container restarts
- Source code directories are bind-mounted so changes are reflected without rebuilding (development mode)

**Service dependencies:** the backend waits for PostgreSQL to be healthy; the frontend waits for the backend.

**Environment:** all sensitive configuration (API keys, secrets, DB credentials) is injected via environment variables — no secrets are hardcoded in the repository.
