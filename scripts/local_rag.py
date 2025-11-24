"""CLI wrapper for local RAG service."""
import sys
import json
import argparse
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).parents[1]))

from app.services.catalog_rag import get_relevant_chunks, rebuild_index

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Local RAG search in catalog.md")
    parser.add_argument("query", nargs="?", help="Search query")
    parser.add_argument("-k", type=int, default=5, help="Number of results")
    parser.add_argument("--rebuild", action="store_true", help="Force rebuild index")
    
    args = parser.parse_args()
    
    if args.rebuild:
        rebuild_index()
        
    if args.query:
        hits = get_relevant_chunks(args.query, k=args.k)
        print(json.dumps(hits, ensure_ascii=False, indent=2))
