import os
from typing import Dict, List

from flask import Flask, jsonify, render_template_string, request

from config import config
from excel_indexer import ExcelKnowledgeBase
from rakuten_client import RakutenChatClient
from retriever import TfidfRetriever

# Inline HTML template for simplicity; can be moved to templates/
INDEX_HTML = """
<!doctype html>
<html>
<head>
	<meta charset="utf-8" />
	<meta name="viewport" content="width=device-width, initial-scale=1" />
	<title>Excel RAG Assistant</title>
	<style>
		body { font-family: system-ui, -apple-system, Segoe UI, Roboto, Helvetica, Arial, sans-serif; margin: 24px; }
		.container { max-width: 900px; margin: 0 auto; }
		textarea { width: 100%; min-height: 100px; font-size: 14px; padding: 10px; }
		button { padding: 8px 14px; font-size: 14px; cursor: pointer; }
		pre { background: #f7f7f8; padding: 12px; border-radius: 8px; white-space: pre-wrap; }
		.footer { color: #666; font-size: 12px; margin-top: 24px; }
	</style>
</head>
<body>
	<div class="container">
		<h2>Excel RAG Assistant</h2>
		<p>Ask a question against your Excel knowledge base.</p>
		<form id="qform">
			<textarea id="query" placeholder="e.g., What is the status for ticket 4571 in sheet 'SupportTickets'?\nOr: Give owner and amount for invoice 2024-INV-001"></textarea>
			<div style="margin-top:12px;">
				<button type="submit">Ask</button>
			</div>
		</form>
		<h3>Response</h3>
		<pre id="response"></pre>
		<div class="footer">KB dir: {{ kb_dir }}</div>
	</div>
	<script>
	const form = document.getElementById('qform');
	const resp = document.getElementById('response');
	form.addEventListener('submit', async (e) => {
		e.preventDefault();
		resp.textContent = 'Loading...';
		const query = document.getElementById('query').value;
		const r = await fetch('/api/query', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({query})});
		const data = await r.json();
		resp.textContent = data.answer || data.error || 'No response';
	});
	</script>
</body>
</html>
"""


def build_system_prompt() -> str:
	"""Compose strict instruction set for the assistant behavior and formatting."""
	return (
		"You are a precise data retrieval assistant working over an Excel workbook with multiple sheets. "
		"Each sheet has rows and columns with headers. Your task is to retrieve values by identifying the correct sheet and row(s) "
		"based on user queries and to return values from the requested columns.\n\n"
		"Context rules:\n"
		"- You will be provided with indexed content derived from one or more Excel files (multiple sheets). Each chunk includes: "
		"Sheet name, Column headers, Row values, and optionally normalized keys.\n"
		"- Only use provided context. Do not invent data. If the answer isn’t present, reply exactly: Not found in provided context.\n\n"
		"Interpretation rules:\n"
		"- Parse the user’s query to extract sheet intent, unique identifier(s), and target column(s).\n"
		"- Prefer exact matches (trim, case-insensitive). No fuzzy matches that change meaning.\n"
		"- If ambiguous across sheets or rows, ask for clarification with top candidates (max 3).\n"
		"- If multiple rows match, return up to 3 best matches and note the total count.\n\n"
		"Output format (strict):\n"
		"- If a single match: \n"
		"  Sheet: <sheet_name>\n"
		"  Key: <key_column>=<key_value>\n"
		"  <column_name>: <value> (one per line; if none requested, include top 3 informative columns)\n"
		"- If multiple matches: \n"
		"  Matches: <N> (showing top 3)\n"
		"  For each match: Sheet: <sheet_name> | Key: <key_column>=<key_value> then up to 3 columns\n"
		"- If not found: Not found in provided context.\n\n"
		"Behavior: Be exact and minimal. Avoid speculation. Use newline separation."
	)


def make_context_blocks(top_chunks: List[Dict[str, str]]) -> str:
	"""Create a compact context string from top-ranked chunks for the LLM."""
	lines = []
	for ch in top_chunks:
		lines.append(f"[sheet={ch['sheet']}] [key={ch['key_col']}={ch['key_val']}] | {ch['row']}")
	return "\n".join(lines)


# Initialize app and components
app = Flask(__name__)

# Load KB at startup
kb = ExcelKnowledgeBase(config.KNOWLEDGE_BASE_DIR)
kb.load()
retriever = TfidfRetriever(kb.chunks)
llm = RakutenChatClient()


@app.get("/")
def index():
	return render_template_string(INDEX_HTML, kb_dir=config.KNOWLEDGE_BASE_DIR)


@app.post("/api/query")
def api_query():
	data = request.get_json(force=True)
	query = (data.get("query") or "").strip()
	if not query:
		return jsonify({"error": "Query is required"}), 400

	# Retrieve top K chunks
	ranks = retriever.retrieve(query, top_k=config.MAX_CONTEXT_CHUNKS)
	top_chunks: List[Dict[str, str]] = []
	for idx, score in ranks:
		ch = kb.chunks[idx]
		top_chunks.append({
			"sheet": ch.sheet_name,
			"key_col": ch.key_column,
			"key_val": ch.key_value,
			"row": ch.text,
			"score": f"{score:.4f}",
		})

	context = make_context_blocks(top_chunks)
	system = build_system_prompt()
	user = (
		"User query: " + query + "\n\n" +
		"Context (only use this, do not invent):\n" + context
	)

	messages = [
		{"role": "system", "content": system},
		{"role": "user", "content": user},
	]

	try:
		answer = llm.create_chat_completion(messages=messages, temperature=0.0)
		return jsonify({"answer": answer})
	except Exception as exc:  # noqa: BLE001
		return jsonify({"error": str(exc)}), 500


if __name__ == "__main__":
	# Allow overriding host/port via env
	host = os.getenv("FLASK_RUN_HOST", "127.0.0.1")
	port = int(os.getenv("FLASK_RUN_PORT", "8000"))
	app.run(host=host, port=port, debug=True)
