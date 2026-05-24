"""
AI Document Processing Pipeline
Ingests PDFs/text files, classifies them, extracts structured data,
and enables semantic search — all locally using open-source tools only.
"""

import argparse
import json
import sys
from pathlib import Path

from src.ingestion import DocumentIngestion
from src.classifier import DocumentClassifier
from src.extractor import DataExtractor
from src.retrieval import SemanticRetrieval


def process_documents(docs_folder: str, output_path: str = "output/output.json") -> dict:
    """
    Full pipeline: ingest → classify → extract → index.
    Returns the combined output dict.
    """
    docs_folder = Path(docs_folder)
    if not docs_folder.exists():
        print(f"[ERROR] Documents folder not found: {docs_folder}")
        sys.exit(1)

    print("\n" + "="*60)
    print("  AI Document Processing Pipeline")
    print("="*60)

    # Step 1: Ingest
    print("\n[1/4] Ingesting documents...")
    ingestion = DocumentIngestion()
    documents = ingestion.load_folder(docs_folder)
    if not documents:
        print("[ERROR] No documents found in the specified folder.")
        sys.exit(1)
    print(f"  ✓ Loaded {len(documents)} document(s).")

    # Step 2: Classify
    print("\n[2/4] Classifying documents...")
    classifier = DocumentClassifier()
    classifications = classifier.classify_all(documents)
    for fname, label in classifications.items():
        print(f"  • {fname}: {label}")

    # Step 3: Extract structured data
    print("\n[3/4] Extracting structured data...")
    extractor = DataExtractor()
    results = {}
    for fname, doc_text in documents.items():
        label = classifications[fname]
        fields = extractor.extract(doc_text, label)
        results[fname] = {"class": label, **fields}

    # Step 4: Build semantic index
    print("\n[4/4] Building semantic search index...")
    retrieval = SemanticRetrieval()
    retrieval.index_documents(documents)
    retrieval.save_index("output/search_index")
    print("  ✓ Index saved to output/search_index/")

    # Save output.json
    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"\n✓ Results saved to: {output_file}")
    print("="*60 + "\n")

    return results


def search_mode(query: str, index_dir: str = "output/search_index", top_k: int = 5):
    """Run a semantic search query against the pre-built index."""
    retrieval = SemanticRetrieval()
    index_path = Path(index_dir)
    if not index_path.exists():
        print("[ERROR] Search index not found. Run the pipeline first.")
        sys.exit(1)
    retrieval.load_index(index_dir)

    print(f"\n🔍 Query: \"{query}\"")
    print("-" * 50)
    hits = retrieval.search(query, top_k=top_k)
    if not hits:
        print("No results found.")
        return
    for rank, (doc_name, score, snippet) in enumerate(hits, 1):
        print(f"\n[{rank}] {doc_name}  (score: {score:.4f})")
        print(f"    ...{snippet}...")


def main():
    parser = argparse.ArgumentParser(
        description="Local AI Document Processing Pipeline",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # Process command
    proc = subparsers.add_parser("process", help="Ingest, classify, extract, and index documents")
    proc.add_argument("--docs", default="documents", help="Path to folder with PDF/TXT files (default: documents/)")
    proc.add_argument("--output", default="output/output.json", help="Path for output JSON (default: output/output.json)")

    # Search command
    srch = subparsers.add_parser("search", help="Semantic search over indexed documents")
    srch.add_argument("query", help="Natural language search query")
    srch.add_argument("--index", default="output/search_index", help="Path to saved index (default: output/search_index)")
    srch.add_argument("--top-k", type=int, default=5, help="Number of results to return (default: 5)")

    args = parser.parse_args()

    if args.command == "process":
        process_documents(args.docs, args.output)
    elif args.command == "search":
        search_mode(args.query, args.index, args.top_k)


if __name__ == "__main__":
    main()
