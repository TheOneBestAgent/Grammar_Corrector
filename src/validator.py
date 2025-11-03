"""
Semantic validation module for the AI Book Proofreading System.
Uses sentence embeddings to ensure corrections preserve meaning.
"""
import logging
from typing import Dict, Any
from sentence_transformers import SentenceTransformer, util

logger = logging.getLogger(__name__)


class SemanticValidator:
    """Validates semantic similarity between original and corrected text."""
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        Initialize the semantic validator.
        
        Args:
            config: Configuration dict with validation parameters
        """
        self.config = config or {}
        self.model_name = self.config.get("model_name", "all-MiniLM-L6-v2")
        self.threshold = self.config.get("similarity_threshold", 0.85)
        
        # Model state
        self.model = None
        
        logger.info(f"Initializing SemanticValidator with {self.model_name}")
        
    def load_model(self) -> None:
        """Load the sentence transformer model."""
        if self.model is None:
            logger.info(f"Loading sentence transformer model: {self.model_name}")
            self.model = SentenceTransformer(self.model_name)
            logger.info("Sentence transformer model loaded successfully")
    
    def compute_similarity(self, original: str, corrected: str) -> float:
        """
        Compute semantic similarity between original and corrected text.
        
        Args:
            original: Original text
            corrected: Corrected text
            
        Returns:
            Similarity score between 0 and 1
        """
        if not original.strip() or not corrected.strip():
            return 0.0
            
        try:
            if self.model is None:
                self.load_model()
            
            # Encode both texts
            embeddings = self.model.encode([original, corrected], convert_to_tensor=True)
            
            # Compute cosine similarity
            similarity = util.cos_sim(embeddings[0], embeddings[1])
            
            # Convert to float
            similarity_score = float(similarity)
            
            logger.debug(f"Similarity: '{original[:50]}...' vs '{corrected[:50]}...' = {similarity_score:.3f}")
            return similarity_score
            
        except Exception as e:
            logger.error(f"Error computing similarity: {e}")
            return 0.0
    
    def needs_review(self, original: str, corrected: str) -> bool:
        """
        Determine if correction needs manual review based on similarity.
        
        Args:
            original: Original text
            corrected: Corrected text
            
        Returns:
            True if similarity is below threshold
        """
        similarity = self.compute_similarity(original, corrected)
        needs_review = similarity < self.threshold
        
        if needs_review:
            logger.info(f"Correction flagged for review (similarity: {similarity:.3f} < {self.threshold})")
        
        return needs_review
    
    def validate_batch(self, pairs: list) -> list:
        """
        Validate a batch of text pairs.
        
        Args:
            pairs: List of (original, corrected) tuples
            
        Returns:
            List of (similarity, needs_review) tuples
        """
        if not pairs:
            return []
            
        try:
            if self.model is None:
                self.load_model()
            
            # Separate originals and corrected texts
            originals = [pair[0] for pair in pairs]
            corrected_texts = [pair[1] for pair in pairs]
            
            # Encode all texts
            embeddings = self.model.encode(originals + corrected_texts, convert_to_tensor=True)
            
            # Compute similarities
            original_embeddings = embeddings[:len(originals)]
            corrected_embeddings = embeddings[len(originals):]
            
            similarities = []
            for orig_emb, corr_emb in zip(original_embeddings, corrected_embeddings):
                similarity = float(util.cos_sim(orig_emb, corr_emb))
                needs_review = similarity < self.threshold
                similarities.append((similarity, needs_review))
            
            logger.debug(f"Batch validated {len(pairs)} pairs")
            return similarities
            
        except Exception as e:
            logger.error(f"Error in batch validation: {e}")
            # Return default values on error
            return [(0.0, True) for _ in pairs]
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the loaded model."""
        return {
            "model_name": self.model_name,
            "threshold": self.threshold,
            "model_loaded": self.model is not None
        }
    
    def cleanup(self):
        """Clean up model resources."""
        if self.model is not None:
            del self.model
            self.model = None
        
        logger.info("Semantic validator resources cleaned up")