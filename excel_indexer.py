import os
import re
from dataclasses import dataclass
from typing import Dict, List, Optional

import pandas as pd

from config import config


# Heuristics to detect common key columns by name (case-insensitive)
LIKELY_KEY_PATTERNS = [
	re.compile(p, re.IGNORECASE)
	for p in [
		r"^(id|_id)$",
		r"(ticket|case|issue).*id",
		r"(user|employee|owner).*id",
		r"(invoice|bill).*no|number",
		r"(msisdn|imsi|imei)",
		r"(site|cell|enodeb|gnodeb).*id",
		r"(sku|product).*id|code",
		r"^(name|key)$",
	]
]


@dataclass
class ExcelChunk:
	"""A small text chunk representing one row, for retrieval and grounding."""

	sheet_name: str
	key_column: str
	key_value: str
	headers: List[str]
	row_values: List[str]
	text: str  # concatenated, normalized text used by vectorizer


class ExcelKnowledgeBase:
	"""
	Loads all Excel files from knowledge base directory, all sheets.
	Builds row-level chunks that include: sheet name, headers, and values.
	"""

	def __init__(self, kb_dir: Optional[str] = None):
		self.kb_dir = kb_dir or config.KNOWLEDGE_BASE_DIR
		self.workbooks: Dict[str, Dict[str, pd.DataFrame]] = {}
		self.chunks: List[ExcelChunk] = []

	def _is_excel_file(self, filename: str) -> bool:
		lower = filename.lower()
		return lower.endswith(".xlsx") or lower.endswith(".xlsm")

	def _detect_key_column(self, columns: List[str]) -> str:
		for col in columns:
			for pat in LIKELY_KEY_PATTERNS:
				if pat.search(col or ""):
					return col
		# fallback to first column
		return columns[0] if columns else "index"

	def load(self) -> None:
		if not os.path.isdir(self.kb_dir):
			raise FileNotFoundError(f"Knowledge base directory not found: {self.kb_dir}")

		for filename in os.listdir(self.kb_dir):
			if not self._is_excel_file(filename):
				continue
			path = os.path.join(self.kb_dir, filename)
			try:
				# Read all sheets
				sheets: Dict[str, pd.DataFrame] = pd.read_excel(
					path, sheet_name=None, engine="openpyxl"
				)
			except Exception:
				# Skip unreadable files
				continue

			self.workbooks[filename] = {}

			for sheet_name, df in sheets.items():
				if not isinstance(df, pd.DataFrame) or df.empty:
					continue
				# Normalize headers to strings
				df.columns = [str(c) for c in df.columns]
				# Limit rows if enormous
				if len(df) > config.MAX_EXCEL_ROWS_PER_SHEET:
					df = df.head(config.MAX_EXCEL_ROWS_PER_SHEET)

				key_col = self._detect_key_column(list(df.columns))

				# Fill NaNs for safe casting to str
				safe_df = df.fillna("")
				for _, row in safe_df.iterrows():
					headers = list(safe_df.columns)
					values = [str(row[h]) for h in headers]
					key_value = str(row.get(key_col, ""))
					# Construct normalized chunk text for retrieval
					fields = [
						f"sheet:{sheet_name}",
						f"key:{key_col}={key_value}",
					] + [f"{h}:{str(row[h])}" for h in headers]
					text = " | ".join(fields)

					self.chunks.append(
						ExcelChunk(
							sheet_name=sheet_name,
							key_column=key_col,
							key_value=key_value,
							headers=headers,
							row_values=values,
							text=text,
						)
					)

				# Keep the DataFrame in memory for lookup
				self.workbooks[filename][sheet_name] = safe_df

	def find_row_by_key(self, sheet_name: str, key_column: str, key_value: str) -> Optional[pd.Series]:
		for wb in self.workbooks.values():
			if sheet_name in wb:
				df = wb[sheet_name]
				if key_column in df.columns:
					matches = df[df[key_column].astype(str).str.strip().str.casefold() == str(key_value).strip().casefold()]
					if not matches.empty:
						return matches.iloc[0]
		return None

	def get_informative_columns(self, headers: List[str]) -> List[str]:
		# Select up to 3 non-key, descriptive columns
		candidates = [h for h in headers if h]
		preferred = []
		for name in [
			"status",
			"owner",
			"amount",
			"price",
			"band",
			"earfcn",
			"description",
			"remarks",
		]:
			for c in candidates:
				if c.lower() == name and c not in preferred:
					preferred.append(c)
		# Fill up to 3
		for c in candidates:
			if c not in preferred:
				preferred.append(c)
			if len(preferred) >= 3:
				break
		return preferred[:3]
