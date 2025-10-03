# Excel RAG Assistant (Flask + Rakuten AI)

A small Flask app that reads all Excel files and sheets in `knowledge-base/`, builds a TF-IDF index over row-level chunks, and queries Rakuten AI (OpenAI-compatible) with strict formatting rules for precise data retrieval.

## Prerequisites

- Python 3.10+
- Excel files in `knowledge-base/` (e.g., `.xlsx`)

## Setup

```bash
cd "/Users/darkshadow/Desktop/Office projects/GrassRoot-jyoti"
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Optionally, set environment variables (defaults already provided):

```bash
export RAKUTEN_AI_BASE_URL="https://stg-api-ai-public-rakuten-it.azure-api.net/openai/v1/"
export RAKUTEN_AI_GATEWAY_KEY="<your-key>"
export RAKUTEN_AI_MODEL="gpt-4o-mini"
export KNOWLEDGE_BASE_DIR="/Users/darkshadow/Desktop/Office projects/GrassRoot-jyoti/knowledge-base"
```

## Run

```bash
python app.py
```

Open `http://127.0.0.1:8000` in your browser.

## How it works

- `excel_indexer.py`: loads every Excel file and all sheets, treating each row as a retrieval chunk with `sheet`, `key=<col>=<val>`, and all columns.
- `retriever.py`: TF-IDF + cosine similarity retrieves top-k relevant rows.
- `app.py`: sends system instructions and top chunks as context to Rakuten AI; returns strictly formatted responses.

## Strict output format

- Single match:

```
Sheet: <sheet_name>
Key: <key_column>=<key_value>
<column_name>: <value>
```

- Multiple matches:

```
Matches: <N> (showing top 3)
Sheet: <sheet_name> | Key: <key_column>=<key_value>
<column_name>: <value>
```

- Not found:

```
Not found in provided context.
```

## Notes

- Key columns are detected heuristically (id, ticket_id, invoice_no, msisdn, site_id, sku, etc.). Falls back to first column.
- Matching is exact (case-insensitive, trimmed). If ambiguous, the model is instructed to ask for clarification.
- For large sheets, rows are capped by `MAX_EXCEL_ROWS_PER_SHEET` (env-configurable).
