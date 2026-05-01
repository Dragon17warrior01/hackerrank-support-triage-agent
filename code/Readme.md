# Support Triage Agent

An AI-powered customer support triage system that automatically classifies incoming support tickets, generates helpful responses, and escalates sensitive issues to human agents — built for HackerRank, Claude, and Visa.

---

## Architecture
support_tickets.csv (29 tickets)
↓
main.py
↓
agent.py
├── TF-IDF Retriever → finds top 5 relevant docs from corpus
├── Safety Gate → keyword check, escalates dangerous issues instantly
└── Single Groq API call → classifies + generates response together
↓
output.csv (Status, Product Area, Response, Justification, Request Type)

The system uses a **RAG (Retrieval-Augmented Generation)** approach:
1. For each ticket, relevant documentation is retrieved using TF-IDF similarity
2. A safety keyword check runs locally (no API call) to catch sensitive issues
3. A single LLM call classifies the ticket AND generates the customer response
4. Results are saved to `output.csv`

---

## File Descriptions

### `code/main.py`
Entry point of the project. Loads the 29 support tickets from `support_tickets/sample_support_tickets.csv`, runs each ticket through the agent, and saves the final results to `support_tickets/output.csv`. Includes retry logic in case of API errors.

### `code/agent.py`
The core brain of the system. Contains:
- **Hardcoded Knowledge Base** — 22 support articles covering HackerRank, Claude, and Visa
- **Corpus Loader** — merges hardcoded docs with any scraped `corpus.json` files
- **TF-IDF Retriever** — finds the top 5 most relevant docs for each ticket
- **Safety Gate** — keyword-based escalation checker (no API call needed)
- **classify_and_respond()** — single Groq LLM call that classifies and responds in one shot
- **process_ticket()** — main function called per ticket, returns structured output

### `code/scraper.py`
Scrapes help and support pages from HackerRank (8 pages), Claude (5 pages), and Visa (6 pages). Saves scraped content as `corpus.json` in each company's data folder under `data/`. If scraping is blocked, the hardcoded knowledge base in `agent.py` serves as fallback.

---

## Setup Instructions

### 1. Clone the repository
```bash
git clone <repo-url>
cd hackerrank-orchestrate-may26
```

### 2. Create and activate a virtual environment
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Mac/Linux
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Set up your API key
Create a `.env` file in the root directory:
GROQ_API_KEY=your_groq_api_key_here
Get a free API key at: https://console.groq.com

### 5. Run the scraper (optional)
```bash
python code/scraper.py
```

### 6. Run the agent
```bash
python code/main.py
```

Output will be saved to `support_tickets/output.csv`.

---

## Dependencies

| Package | Purpose |
|---|---|
| `groq` | LLM API for ticket classification and response generation |
| `scikit-learn` | TF-IDF vectorizer and cosine similarity for document retrieval |
| `pandas` | Loading and saving CSV files |
| `requests` | HTTP requests for web scraping |
| `beautifulsoup4` | HTML parsing for scraper |
| `python-dotenv` | Loading API keys from `.env` file |
| `tqdm` | Progress bar while processing tickets |

---

## Output Format

The output CSV contains one row per ticket with these columns:

| Column | Description |
|---|---|
| `Status` | `Replied`, `Escalated` |
| `Product Area` | e.g. `account_access`, `billing`, `interviews`, `card_services` |
| `Response` | The generated reply to the customer |
| `Justification` | Why the ticket was classified this way |
| `Request Type` | `product_issue`, `billing_issue`, `bug`, `feature_request`, `invalid` |

---

## Escalation Logic

Tickets are automatically escalated (no LLM call) if they contain sensitive phrases such as:
- "hacked my account" / "account was hacked"
- "identity theft" / "stolen my identity"
- "legal action" / "lawsuit"
- "card cloned" / "card skimmed"

Escalated tickets get `Status = Escalated` and `Response = Escalate to a human`.