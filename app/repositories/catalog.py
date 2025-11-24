from typing import List, Dict, Optional
from app.services.catalog_rag import get_relevant_chunks

class CatalogRepository:
    """Repository for searching products in the local RAG index."""
    
    async def search(self, query: str, filter: Optional[Dict] = None, k: int = 5) -> List[Dict]:
        """
        Search for products using the local vector store.
        
        Args:
            query: The search query string.
            filter: Optional dictionary for filtering (currently ignored by simple RAG, 
                    but kept for interface compatibility).
            k: Number of results to return.
            
        Returns:
            List of dictionaries containing product info (citations).
        """
        # Note: 'filter' is not yet implemented in the simple FAISS setup 
        # unless we add metadata filtering logic. For now, we just search by text.
        
        results = get_relevant_chunks(query, k=k)
        
        # Transform to the format expected by the agent (similar to Pinecone results)
        citations = []
        for r in results:
            citations.append({
                "metadata": {
                    "product_name": r["title"],
                    "url": r["source"],
                    "price": 0, # Price parsing would require regex on content if not in metadata
                    # We can try to extract price from content if needed, 
                    # but for now let's leave it to the LLM to parse the content.
                    "text": r["content"]
                },
                "text": r["content"]
            })
            
        return citations

# Singleton instance
catalog_repo = CatalogRepository()
