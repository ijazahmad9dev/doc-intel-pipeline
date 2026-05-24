"""
Document Classification Module
Classifies documents into: Invoice, Resume, Utility Bill, Other, Unclassifiable.

Strategy:
  1. Keyword scoring (fast, rules-based, no model required).
  2. If the keyword scores are ambiguous (too close), fall back to
     TF-IDF cosine similarity against prototype descriptions.
  3. If confidence is still below threshold → Unclassifiable.
"""

import re
from typing import Dict, List, Tuple

CATEGORIES = ["Invoice", "Resume", "Utility Bill", "Other", "Unclassifiable"]

# Keywords per category — each hit scores +1; double-weighted keys score +2
KEYWORD_RULES: Dict[str, List[Tuple[str, int]]] = {
    "Invoice": [
        (r"\binvoice\b", 3),
        (r"\binv[-#]?\s*\d+", 3),
        (r"\bbill\s+to\b", 2),
        (r"\bdue\s+date\b", 2),
        (r"\btotal\s+amount\b", 2),
        (r"\bsubtotal\b", 2),
        (r"\btax\b", 1),
        (r"\bpayment\s+terms\b", 2),
        (r"\bpurchase\s+order\b", 1),
        (r"\bremit\b", 1),
        (r"\bquantity\b", 1),
        (r"\bunit\s+price\b", 2),
    ],
    "Resume": [
        (r"\bresume\b", 3),
        (r"\bcurriculum\s+vitae\b", 3),
        (r"\bcv\b", 2),
        (r"\bwork\s+experience\b", 2),
        (r"\bemployment\s+history\b", 2),
        (r"\beducation\b", 2),
        (r"\bskills\b", 1),
        (r"\bcertifications?\b", 1),
        (r"\breferences?\b", 1),
        (r"\bobjective\b", 1),
        (r"\blinkedin\b", 2),
        (r"\bgithub\b", 1),
        (r"\bprojects?\b", 1),
    ],
    "Utility Bill": [
        (r"\butility\b", 3),
        (r"\belectric(ity)?\b", 3),
        (r"\bwater\s+bill\b", 3),
        (r"\bgas\s+bill\b", 3),
        (r"\bkwh\b", 3),
        (r"\bkilowatt\b", 2),
        (r"\bmetered?\b", 2),
        (r"\baccount\s+number\b", 2),
        (r"\bservice\s+address\b", 2),
        (r"\bbilling\s+period\b", 2),
        (r"\bcurrent\s+charges\b", 2),
        (r"\bprevious\s+balance\b", 2),
        (r"\bamount\s+due\b", 2),
        (r"\butility\s+provider\b", 2),
        (r"\bmeter\s+reading\b", 2),
    ],
}

# Prototype text used for TF-IDF fallback
PROTOTYPES: Dict[str, str] = {
    "Invoice": (
        "invoice number date company total amount subtotal tax due payment terms "
        "purchase order bill to ship to quantity unit price"
    ),
    "Resume": (
        "resume curriculum vitae work experience employment education skills "
        "certifications references linkedin github objective summary"
    ),
    "Utility Bill": (
        "utility electricity water gas bill kwh kilowatt account number service address "
        "billing period meter reading current charges previous balance amount due"
    ),
    "Other": "document report letter memo notice agreement contract policy",
}

# Minimum keyword score to be confident in a category
CONFIDENCE_THRESHOLD = 4


class DocumentClassifier:
    """Classifies documents using keyword scoring with TF-IDF fallback."""

    def __init__(self):
        self._vectorizer = None
        self._proto_matrix = None

    def classify_all(self, documents: Dict[str, str]) -> Dict[str, str]:
        """Return {filename: category} for all documents."""
        return {fname: self.classify(text) for fname, text in documents.items()}

    def classify(self, text: str) -> str:
        """Classify a single document text."""
        text_lower = text.lower()

        # --- Pass 1: keyword scoring ---
        scores: Dict[str, int] = {}
        for category, rules in KEYWORD_RULES.items():
            total = sum(
                weight * len(re.findall(pattern, text_lower))
                for pattern, weight in rules
            )
            scores[category] = total

        best_cat = max(scores, key=lambda c: scores[c])
        best_score = scores[best_cat]

        # Check ambiguity: if top-2 are too close
        sorted_scores = sorted(scores.values(), reverse=True)
        is_ambiguous = (
            len(sorted_scores) >= 2
            and (sorted_scores[0] - sorted_scores[1]) < 3
        )

        if best_score >= CONFIDENCE_THRESHOLD and not is_ambiguous:
            return best_cat

        if best_score == 0:
            return "Unclassifiable"

        # --- Pass 2: TF-IDF cosine fallback ---
        tfidf_cat = self._tfidf_classify(text)
        if tfidf_cat:
            return tfidf_cat

        # Low-confidence keyword match → Other
        if best_score > 0:
            return "Other"
        return "Unclassifiable"

    def _tfidf_classify(self, text: str) -> str:
        """Use TF-IDF cosine similarity against prototype descriptions."""
        try:
            from sklearn.feature_extraction.text import TfidfVectorizer
            from sklearn.metrics.pairwise import cosine_similarity
            import numpy as np

            proto_names = list(PROTOTYPES.keys())
            proto_texts = list(PROTOTYPES.values())

            vec = TfidfVectorizer(stop_words="english")
            all_texts = proto_texts + [text]
            matrix = vec.fit_transform(all_texts)

            proto_matrix = matrix[: len(proto_texts)]
            doc_vector = matrix[len(proto_texts):]

            sims = cosine_similarity(doc_vector, proto_matrix)[0]
            best_idx = int(np.argmax(sims))
            best_sim = float(sims[best_idx])

            if best_sim < 0.05:
                return "Unclassifiable"
            return proto_names[best_idx]

        except ImportError:
            return ""
        except Exception:
            return ""
