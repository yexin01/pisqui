"""
Tabular Data Processor - Handles CSV and Excel file processing.

Responsibilities:
- Parse CSV and Excel files into structured data
- Extract column headers and rows
- Generate natural-language sentences for embedding in Qdrant
- Detect and extract KPI-like values from tabular data
"""

import io
import logging
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)


class TabularProcessor:
    """
    Processes CSV and Excel files into structured data and embeddable sentences.
    """

    # Common KPI column name patterns (lowercase)
    KPI_PATTERNS = {
        "revenue": ("revenue", "EUR"),
        "mrr": ("mrr", "EUR"),
        "arr": ("arr", "EUR"),
        "cac": ("cac", "EUR"),
        "ltv": ("ltv", "EUR"),
        "churn_rate": ("churn", "%"),
        "burn_rate": ("burn_rate", "EUR"),
        "gross_margin": ("gross_margin", "%"),
        "net_margin": ("net_margin", "%"),
        "runway_months": ("runway", "months"),
        "headcount": ("headcount", ""),
        "customers": ("customers", ""),
        "conversion_rate": ("conversion", "%"),
        "arpu": ("arpu", "EUR"),
    }

    def parse_csv(self, content: bytes, filename: str = "") -> Dict[str, Any]:
        """
        Parse CSV file content into structured data.

        Args:
            content: Raw CSV file bytes
            filename: Original filename for context

        Returns:
            Dict with headers, rows, row_count, and raw_text
        """
        try:
            import pandas as pd
        except ImportError:
            logger.error("pandas is required for tabular processing")
            return {"error": "pandas not installed", "headers": [], "rows": [], "raw_text": ""}

        try:
            df = pd.read_csv(io.BytesIO(content))
            return self._dataframe_to_result(df, filename)
        except Exception as e:
            logger.error(f"Error parsing CSV: {e}")
            return {"error": str(e), "headers": [], "rows": [], "raw_text": ""}

    def parse_excel(self, content: bytes, filename: str = "") -> Dict[str, Any]:
        """
        Parse Excel file content into structured data.

        Args:
            content: Raw Excel file bytes
            filename: Original filename for context

        Returns:
            Dict with headers, rows, row_count, and raw_text
        """
        try:
            import pandas as pd
        except ImportError:
            logger.error("pandas is required for tabular processing")
            return {"error": "pandas not installed", "headers": [], "rows": [], "raw_text": ""}

        try:
            df = pd.read_excel(io.BytesIO(content))
            return self._dataframe_to_result(df, filename)
        except Exception as e:
            logger.error(f"Error parsing Excel: {e}")
            return {"error": str(e), "headers": [], "rows": [], "raw_text": ""}

    def _dataframe_to_result(self, df, filename: str) -> Dict[str, Any]:
        """Convert a pandas DataFrame to a structured result dict."""
        import pandas as pd

        # Clean column names
        df.columns = [str(c).strip() for c in df.columns]

        # Drop fully empty rows
        df = df.dropna(how="all")

        headers = list(df.columns)
        rows = []
        for _, row in df.iterrows():
            row_dict = {}
            for col in headers:
                val = row[col]
                if pd.isna(val):
                    row_dict[col] = None
                else:
                    row_dict[col] = str(val).strip()
            rows.append(row_dict)

        # Generate plain text representation
        raw_text = df.to_string(index=False)

        return {
            "headers": headers,
            "rows": rows,
            "row_count": len(rows),
            "raw_text": raw_text,
            "filename": filename,
        }

    def generate_embedding_sentences(
        self, parsed_data: Dict[str, Any]
    ) -> List[str]:
        """
        Generate natural-language sentences from parsed tabular data.

        Each row becomes one or more sentences suitable for vector embedding.
        Example: "Revenue in Q3 2024 was EUR 450,000"

        Args:
            parsed_data: Output from parse_csv or parse_excel

        Returns:
            List of natural-language sentences
        """
        sentences = []
        headers = parsed_data.get("headers", [])
        rows = parsed_data.get("rows", [])
        filename = parsed_data.get("filename", "data file")

        if not headers or not rows:
            return sentences

        # Try to detect a label/period column (first text column)
        label_col = self._detect_label_column(headers, rows)

        for row in rows:
            label = row.get(label_col, "") if label_col else ""
            parts = []
            for col in headers:
                if col == label_col:
                    continue
                val = row.get(col)
                if val is None or val == "":
                    continue
                if label:
                    parts.append(f"{col} for {label} is {val}")
                else:
                    parts.append(f"{col} is {val}")

            if parts:
                sentences.extend(parts)
            elif label:
                # Fallback: serialize full row
                vals = [f"{c}: {row[c]}" for c in headers if row.get(c)]
                sentences.append(f"{label}: " + ", ".join(vals))

        logger.info(f"Generated {len(sentences)} embedding sentences from {filename}")
        return sentences

    def extract_kpis(
        self, parsed_data: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        Detect and extract KPI-like values from tabular data.

        Matches column names against known KPI patterns.

        Args:
            parsed_data: Output from parse_csv or parse_excel

        Returns:
            List of dicts with kpi_name, kpi_value, kpi_unit
        """
        headers = parsed_data.get("headers", [])
        rows = parsed_data.get("rows", [])
        kpis = []

        if not headers or not rows:
            return kpis

        # Use the last row as "current" values (most recent)
        last_row = rows[-1]

        for col in headers:
            col_lower = col.lower().replace(" ", "_").replace("-", "_")
            for kpi_name, (pattern, unit) in self.KPI_PATTERNS.items():
                if pattern in col_lower:
                    val = last_row.get(col)
                    if val is not None and val != "":
                        kpis.append({
                            "kpi_name": kpi_name,
                            "kpi_value": str(val),
                            "kpi_unit": unit,
                            "source_column": col,
                        })
                    break

        logger.info(f"Extracted {len(kpis)} KPIs from tabular data")
        return kpis

    @staticmethod
    def kpi_to_sentence(kpi_name: str, kpi_value: str, kpi_unit: str = "") -> str:
        """
        Convert a single KPI to a natural-language sentence for embedding.

        Example: "Customer acquisition cost (CAC) is EUR 120 per customer"
        """
        readable_names = {
            "revenue": "Revenue",
            "mrr": "Monthly Recurring Revenue (MRR)",
            "arr": "Annual Recurring Revenue (ARR)",
            "cac": "Customer Acquisition Cost (CAC)",
            "ltv": "Customer Lifetime Value (LTV)",
            "churn_rate": "Churn rate",
            "burn_rate": "Monthly burn rate",
            "gross_margin": "Gross margin",
            "net_margin": "Net margin",
            "runway_months": "Cash runway",
            "headcount": "Headcount",
            "customers": "Number of customers",
            "conversion_rate": "Conversion rate",
            "arpu": "Average Revenue Per User (ARPU)",
        }

        name = readable_names.get(kpi_name, kpi_name.replace("_", " ").title())

        if kpi_unit:
            return f"{name} is {kpi_unit} {kpi_value}" if kpi_unit in ("EUR", "USD", "GBP") else f"{name} is {kpi_value}{kpi_unit}"
        return f"{name} is {kpi_value}"

    def _detect_label_column(
        self, headers: List[str], rows: List[Dict[str, Any]]
    ) -> Optional[str]:
        """
        Detect which column is a label/period column (e.g., 'Quarter', 'Month', 'Year').

        Heuristic: first column where most values are non-numeric strings.
        """
        for col in headers:
            non_numeric_count = 0
            for row in rows[:5]:  # Sample first 5 rows
                val = row.get(col, "")
                if val and not self._is_numeric(str(val)):
                    non_numeric_count += 1
            if non_numeric_count > len(rows[:5]) * 0.5:
                return col
        return None

    @staticmethod
    def _is_numeric(s: str) -> bool:
        """Check if a string represents a number."""
        try:
            s = s.replace(",", "").replace("%", "").replace("€", "").replace("$", "").strip()
            float(s)
            return True
        except (ValueError, AttributeError):
            return False
