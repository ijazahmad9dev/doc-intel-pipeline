"""
Structured Data Extraction Module
Extracts key fields from classified documents using regex patterns.

Fields extracted:
  Invoice      → invoice_number, date, company, total_amount
  Resume       → name, email, phone, experience_years
  Utility Bill → account_number, date, usage_kwh, amount_due
  Other/Unclassifiable → (no extraction)
"""

import re
from typing import Any, Dict, Optional


class DataExtractor:
    """Extract structured fields from document text based on its class."""

    def extract(self, text: str, doc_class: str) -> Dict[str, Any]:
        """Dispatch extraction based on document class."""
        if doc_class == "Invoice":
            return self._extract_invoice(text)
        if doc_class == "Resume":
            return self._extract_resume(text)
        if doc_class == "Utility Bill":
            return self._extract_utility(text)
        return {}  # Other / Unclassifiable

    # ------------------------------------------------------------------
    # Invoice extraction
    # ------------------------------------------------------------------
    def _extract_invoice(self, text: str) -> Dict[str, Any]:
        return {
            "invoice_number": self._invoice_number(text),
            "date": self._date(text),
            "company": self._company_name(text),
            "total_amount": self._amount(text, kind="total"),
        }

    def _invoice_number(self, text: str) -> Optional[str]:
        # Require the label to be followed by an explicit number/code token
        patterns = [
            r"invoice\s*(?:no\.?|number|num\.?|#)\s*[:\-]?\s*([A-Za-z0-9][\w\-/]{2,})",
            r"inv\s*[-#]\s*([A-Za-z0-9][\w\-/]{1,})",
            r"invoice\s*[:\-]\s*([A-Za-z]{0,4}[-#]?\d[\w\-/]*)",
        ]
        for pat in patterns:
            m = re.search(pat, text, re.IGNORECASE)
            if m:
                candidate = m.group(1).strip()
                # Reject if it's just a plain dictionary word (all letters, no digits)
                if re.search(r"\d", candidate):
                    return candidate
        return None

    def _date(self, text: str) -> Optional[str]:
        # Covers: 2025-01-15 | 01/15/2025 | January 15, 2025 | 15 Jan 2025
        patterns = [
            r"\b(\d{4}-\d{2}-\d{2})\b",
            r"\b(\d{1,2}[/\-]\d{1,2}[/\-]\d{2,4})\b",
            r"\b(\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{4})\b",
            r"\b((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2},?\s+\d{4})\b",
        ]
        for pat in patterns:
            # Prefer date near "date:" label
            m = re.search(r"(?:invoice\s+date|date)[:\s]+(" + pat[2:-2] + ")", text, re.IGNORECASE)
            if m:
                return m.group(1).strip()
        for pat in patterns:
            m = re.search(pat, text, re.IGNORECASE)
            if m:
                return m.group(1).strip()
        return None

    def _company_name(self, text: str) -> Optional[str]:
        """Heuristic: first non-empty line, or line after 'From:'/'Company:'."""
        # Look for labeled field
        m = re.search(r"(?:from|company|billed?\s+by|seller)[:\s]+(.+)", text, re.IGNORECASE)
        if m:
            candidate = m.group(1).strip().splitlines()[0].strip()
            if 2 < len(candidate) < 80:
                return candidate

        # Fall back to first meaningful line (skip address-like lines)
        lines = [l.strip() for l in text.splitlines() if l.strip()]
        for line in lines[:10]:
            if re.search(r"(ltd|llc|inc|corp|co\.|pvt|gmbh|sdn|plc|group|company)", line, re.IGNORECASE):
                return line
        # Return very first non-trivial line as best guess
        for line in lines[:5]:
            if len(line) > 3 and not re.match(r"^[\d/\-]+$", line):
                return line
        return None

    def _amount(self, text: str, kind: str = "total") -> Optional[float]:
        labels = {
            "total": r"(?:total|grand\s+total|total\s+amount|amount\s+due|balance\s+due)",
            "due": r"(?:amount\s+due|balance\s+due|due\s+amount)",
        }
        label = labels.get(kind, labels["total"])
        # Match label followed by optional currency symbol and number
        m = re.search(
            label + r"[:\s]*[$£€]?\s*([\d,]+\.?\d*)",
            text, re.IGNORECASE
        )
        if m:
            return self._parse_float(m.group(1))
        # Generic: last currency-prefixed value in doc
        amounts = re.findall(r"[$£€]\s*([\d,]+\.?\d+)", text)
        if amounts:
            return self._parse_float(amounts[-1])
        return None

    # ------------------------------------------------------------------
    # Resume extraction
    # ------------------------------------------------------------------
    def _extract_resume(self, text: str) -> Dict[str, Any]:
        return {
            "name": self._person_name(text),
            "email": self._email(text),
            "phone": self._phone(text),
            "experience_years": self._experience_years(text),
        }

    def _person_name(self, text: str) -> Optional[str]:
        # Name often appears on the first 1-3 lines; skip lines that look like addresses/emails
        lines = [l.strip() for l in text.splitlines() if l.strip()]
        for line in lines[:5]:
            # Must look like a name: 2-4 words, title-cased, no digits, no @
            if re.match(r"^[A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,3}$", line) and "@" not in line:
                return line
        # Fallback: look for "Name:" label
        m = re.search(r"\bname\s*[:\-]\s*(.+)", text, re.IGNORECASE)
        if m:
            return m.group(1).strip().splitlines()[0].strip()
        return None

    def _email(self, text: str) -> Optional[str]:
        m = re.search(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}", text)
        return m.group(0) if m else None

    def _phone(self, text: str) -> Optional[str]:
        patterns = [
            r"\+?1?\s*[-.]?\s*\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}",  # US/CA
            r"\+?\d[\d\s\-().]{7,15}\d",  # International
        ]
        for pat in patterns:
            m = re.search(pat, text)
            if m:
                return m.group(0).strip()
        return None

    def _experience_years(self, text: str) -> Optional[int]:
        # "X years of experience" / "experience: X years"
        m = re.search(
            r"(\d+)\+?\s*years?\s*(?:of\s*)?(?:professional\s*)?experience",
            text, re.IGNORECASE
        )
        if m:
            return int(m.group(1))

        # Count distinct year ranges like "2018 – 2023"
        year_ranges = re.findall(
            r"(\d{4})\s*[-–—to]+\s*(\d{4}|present|current|now)",
            text, re.IGNORECASE
        )
        if year_ranges:
            total = 0
            import datetime
            current_year = datetime.datetime.now().year
            for start, end in year_ranges:
                end_year = current_year if re.match(r"present|current|now", end, re.IGNORECASE) else int(end)
                total += max(0, end_year - int(start))
            return total if total > 0 else None
        return None

    # ------------------------------------------------------------------
    # Utility Bill extraction
    # ------------------------------------------------------------------
    def _extract_utility(self, text: str) -> Dict[str, Any]:
        return {
            "account_number": self._account_number(text),
            "date": self._date(text),
            "usage_kwh": self._usage_kwh(text),
            "amount_due": self._amount(text, kind="due"),
        }

    def _account_number(self, text: str) -> Optional[str]:
        m = re.search(
            r"(?:account\s*(?:no\.?|number|#)?|acct\.?)\s*[:\-]?\s*([A-Za-z0-9\-]+)",
            text, re.IGNORECASE
        )
        return m.group(1).strip() if m else None

    def _usage_kwh(self, text: str) -> Optional[float]:
        # Prefer labeled usage/consumption lines over raw meter readings
        labeled = [
            r"(?:usage|consumption|used|energy\s+used)\s*[:\-]?\s*([\d,]+\.?\d*)\s*kwh",
            r"([\d,]+\.?\d*)\s*kwh\s+(?:used|consumed|usage)",
        ]
        for pat in labeled:
            m = re.search(pat, text, re.IGNORECASE)
            if m:
                return self._parse_float(m.group(1))

        # Generic: first kWh number that isn't obviously a meter reading (>10,000)
        for m in re.finditer(r"([\d,]+\.?\d*)\s*kwh", text, re.IGNORECASE):
            val = self._parse_float(m.group(1))
            if val is not None and val <= 9999:
                return val

        m = re.search(r"usage\s*[:\-]?\s*([\d,]+\.?\d*)", text, re.IGNORECASE)
        if m:
            return self._parse_float(m.group(1))
        return None

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _parse_float(value: str) -> Optional[float]:
        try:
            return float(value.replace(",", ""))
        except (ValueError, AttributeError):
            return None
