# PISQUI - Multi-Agent Strategic Decision Platform

A demo-ready MVP web application that proves a deterministic multi-agent decision system for SMEs. This platform delivers structured, decision-grade analyses through a coordinated AI agent pipeline.

**This is productized consulting, not a chatbot.**

## Overview

PISQUI enables users to run predefined consulting-style analyses that execute through a deterministic multi-agent AI pipeline, producing structured reports that a CEO could act on.

### Key Principles

- **Deterministic**: Fixed pipeline, no autonomous behavior
- **Structured**: Predefined analyses with consistent output formats
- **Decision-Grade**: Reports with clear recommendations, not ambiguous suggestions
- **Traceable**: Every analysis can be traced end-to-end

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                          Frontend (React/Vite)                   │
│  ┌──────────┐  ┌──────────┐  ┌───────────┐  ┌──────────────┐   │
│  │Dashboard │  │Input Form│  │Processing │  │ Report View  │   │
│  └──────────┘  └──────────┘  └───────────┘  └──────────────┘   │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                       Backend (FastAPI)                          │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │                    Agent Orchestrator                     │  │
│  │                                                           │  │
│  │  1. Moderator frames problem                             │  │
│  │  2. Three agents analyze in parallel:                    │  │
│  │     ┌────────────┐  ┌────────────┐  ┌────────────┐      │  │
│  │     │ Strategy   │  │  Finance   │  │    GTM     │      │  │
│  │     │   Agent    │  │   Agent    │  │   Agent    │      │  │
│  │     └────────────┘  └────────────┘  └────────────┘      │  │
│  │  3. Moderator synthesizes and decides                    │  │
│  │  4. Final report generated                               │  │
│  └──────────────────────────────────────────────────────────┘  │
│                              │                                   │
│                              ▼                                   │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │                    SQLite Database                        │  │
│  │              (Inputs, Reports, Timestamps)                │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

## Supported Analyses

The platform supports exactly 6 analysis types:

1. **Market Entry Strategy** - Evaluate entry into new markets
2. **Product Launch Analysis** - Comprehensive launch planning
3. **Growth Strategy Assessment** - Identify growth opportunities
4. **Competitive Positioning** - Strengthen market position
5. **Investment Decision Analysis** - Evaluate capital allocation
6. **Digital Transformation Strategy** - Plan digital initiatives

## Multi-Agent System

### The 4 Agents

| Agent | Role | Focus |
|-------|------|-------|
| **Strategy Agent** | Senior Strategy Consultant | Long-term positioning, strategic options, competitive implications |
| **Finance Agent** | Chief Financial Advisor | Financial viability, ROI, costs, risks |
| **GTM Agent** | Go-To-Market Lead | Commercial approach, channels, execution |
| **Moderator Agent** | Lead Partner | Problem framing, synthesis, final decision |

### Orchestration Flow

```
1. Moderator frames the problem
         ↓
2. Strategy, Finance, GTM agents run IN PARALLEL
         ↓
3. Moderator receives ALL agent outputs
         ↓
4. Moderator synthesizes and decides
         ↓
5. Final report generated
```

**Critical constraints:**
- Single deliberation round
- No agent-to-agent conversations
- No recursion or loops
- All agents return structured JSON

## Report Structure

Every analysis produces a report with these 5 sections:

1. **Executive Recommendation** - Clear, actionable primary recommendation
2. **Alternative Approaches** - 2-4 alternatives with pros/cons
3. **Action Plan** - Phased implementation steps
4. **Risk Assessment** - Key risks with likelihood, impact, mitigation
5. **Assumptions** - All assumptions explicitly stated

## Quick Start

### Prerequisites

- Docker and Docker Compose
- OpenAI API key

### Running with Docker

```bash
# 1. Clone the repository
git clone <repository-url>
cd pisqui

# 2. Create environment file
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY

# 3. Start the application
docker compose up --build
```

The application will be available at:
- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000

### Local Development

#### Backend

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create .env file
cp .env.example .env
# Add your OPENAI_API_KEY

# Run the server
uvicorn app.main:app --reload --port 8000
```

#### Frontend

```bash
cd frontend

# Install dependencies
npm install

# Run development server
npm run dev
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/analysis-types` | List all 6 analysis types |
| POST | `/api/analyze` | Run a new analysis |
| GET | `/api/reports/{id}` | Get completed report |
| GET | `/api/reports/{id}/pdf` | Download report as PDF |
| GET | `/api/analyses` | List recent analyses |
| POST | `/api/assistant/message` | Send message to assistant |

## Project Structure

```
pisqui/
├── backend/
│   ├── app/
│   │   ├── agents/           # Agent implementations
│   │   │   ├── base.py       # Base agent class
│   │   │   ├── strategy.py   # Strategy agent
│   │   │   ├── finance.py    # Finance agent
│   │   │   ├── gtm.py        # GTM agent
│   │   │   ├── moderator.py  # Moderator agent
│   │   │   └── orchestrator.py # Pipeline orchestration
│   │   ├── api/              # API routes
│   │   ├── services/         # Business logic
│   │   ├── config.py         # Configuration
│   │   ├── database.py       # Database setup
│   │   ├── models.py         # SQLAlchemy models
│   │   ├── schemas.py        # Pydantic schemas
│   │   └── main.py           # FastAPI app
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/       # React components
│   │   ├── pages/            # Page components
│   │   ├── services/         # API service
│   │   ├── styles/           # CSS styles
│   │   └── App.jsx           # Main app
│   ├── Dockerfile
│   └── package.json
├── docker-compose.yml
└── README.md
```

## Technology Stack

### Backend
- Python 3.11
- FastAPI
- Pydantic (validation)
- SQLAlchemy (async)
- SQLite (persistence)
- ReportLab (PDF generation)
- OpenAI API

### Frontend
- React 18
- Vite
- React Router
- Lucide Icons
- Custom CSS (no heavy frameworks)

## Design Principles

1. **Trust over cleverness** - Deterministic, explainable behavior
2. **Structure over flexibility** - Fixed schemas, predictable output
3. **Consulting over chatbot** - Decision-grade reports, not conversations
4. **Simplicity over features** - Demo MVP, not production system

## Success Criteria

The implementation is successful if:
- ✅ A developer can trace one analysis end-to-end
- ✅ A non-technical user can understand the report
- ✅ The output feels like consulting deliverables
- ✅ The system is clearly extensible

## License

MIT License
