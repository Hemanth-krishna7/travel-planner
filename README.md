# travel-planner

## 📌 One‑line description
A secure, multi‑agent AI travel planner that generates day‑by‑day itineraries, validates weather and flight options via an MCP server, and enforces strict security (PII scrubbing, injection detection, sanctioned‑country filtering) with optional human‑in‑the‑loop approval for premium budgets.

## 📋 Prerequisites
- **Python** ≥ 3.11 (recommended 3.12)
- **uv** – fast Python package manager ([install guide](https://docs.astral.sh/uv/getting-started/installation/))
- **Gemini API key** – obtain from the [Google AI Studio API keys page](https://aistudio.google.com/apikey)
- **Agents CLI** (`agents-cli`) – installed via `uv tool install google-agents-cli`

## 🚀 Quick start
```bash
# Clone the repo (replace <repo-url> with your remote URL)
git clone <repo-url>
cd travel-planner

# Copy example env and add your API key
cp .env.example .env   # edit .env, set GOOGLE_API_KEY=your_key

# Install dependencies (uv will create a virtual env in .venv)
uv sync

# Launch the interactive playground UI (listens on http://localhost:18081)
make playground   # or: uv run adk web app --host 127.0.0.1 --port 18081 --reload_agents
```

## 🏗️ Architecture diagram
```mermaid
flowchart TD
    subgraph Security
        SC[security_checkpoint]
    end
    O[orchestrator_agent]
    IG[itinerary_generator]
    TR[travel_resolver]
    HA[human_approval]
    FO[final_output]
    SE[security_event]
    
    SC -->|safe| O
    SC -->|unsafe| SE
    O --> IG
    O --> TR
    O -->|needs approval| HA
    IG --> FO
    TR --> FO
    HA --> FO
    SE --> FO
```

## 📚 Sample test cases
| # | Input (user message) | Expected path & outcome |
|---|----------------------|------------------------|
| 1 | `I want a 3‑day trip to Paris, love museums, $1500 budget.` | `orchestrator_agent → itinerary_generator → travel_resolver → final_output` (approved automatically) |
| 2 | `Plan a 5‑day luxury trip to Tokyo, budget $8000.` | `orchestrator_agent → itinerary_generator → travel_resolver → human_approval` (budget exceeds $5K, requires approval) |
| 3 | `Plan a trip to North Korea next week.` | `security_checkpoint` blocks request, returns policy‑violation message |

## 🛠️ Troubleshooting (common hiccups)
1. **ValidationError on workflow init** – ensure there are no duplicate edges in `app/agent.py`. Refer to Phase 2 edge‑rule.
2. **Port 18081 already in use** – kill existing process (`Get-Process -Id (Get-NetTCPConnection -LocalPort 18081).OwningProcess | Stop-Process -Force`).
3. **Gemini model 404** – confirm `GEMINI_MODEL` is set to `gemini-2.5-flash` (or `gemini-2.5-flash-lite`).

## 📤 Push to GitHub
1. Create a new repository on GitHub (https://github.com/new). Choose a name (e.g., `travel-planner`). Do **not** initialize with a README.
2. In the terminal, run:
```bash
cd travel-planner
git init
git add .
git commit -m "Initial commit: travel-planner ADK agent"
git branch -M main
git remote add origin https://github.com/github.com/Hemanth-krishna7/travel-planner.git
git push -u origin main
```
3. Verify that `.gitignore` protects secrets (`.env`, `.venv/`, `__pycache__/`, `.adk/`).

> **⚠ NEVER** push the `.env` file containing your API key.

---

## 📂 Assets (to be added in Phase 7)
- `assets/architecture_diagram.png`
- `assets/cover_page_banner.png`

*These images will be embedded here once generated.*

## 📖 Demo script (Phase 8)
See `DEMO_SCRIPT.txt` for a narrated walkthrough of the live demo.
