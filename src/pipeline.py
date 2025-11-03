"""
Main pipeline orchestrator for the AI Book Proofreading System.
"""
import logging
from typing import List, Dict, Any, Tuple
from pathlib import Path

# Add tqdm support with fallback
try:
    from tqdm import tqdm
    PROGRESS_BAR_AVAILABLE = True
except ImportError:
    PROGRESS_BAR_AVAILABLE = False
    # Simple fallback progress indicator
    def tqdm(iterable, desc="", total=None, **kwargs):
        class SimpleProgress:
            def __init__(self, iterable, desc):
                self.iterable = iterable
                self.desc = desc
                self.current = 0
            def __iter__(self):
                print(f"\r{self.desc} (0%)", end="", flush=True)
                for item in self.iterable:
                    yield item
                    self.current += 1
                    percent = (self.current * 100) // len(self.iterable) if len(self.iterable) > 0 else 0
                    print(f"\r{self.desc} ({percent}%)", end="", flush=True)
                print()  # newline at end
        return SimpleProgress(iterable, desc)

from preprocessor import TextPreprocessor
from inference import GrammarModel
from validator import SemanticValidator
from db import FeedbackDB

logger = logging.getLogger(__name__)


class ProofreaderPipeline:
    """Main pipeline that orchestrates the proofreading workflow."""
    
    def __init__(self, config: Dict[str, Any] = None):
        """Initialize the proofreader pipeline with configurable components."""
        self.config = config or {}
        self.preprocessor = TextPreprocessor()
        self.grammar_model = GrammarModel(config=self.config.get("model", {}))
        self.validator = SemanticValidator(config=self.config.get("validator", {}))
        self.feedback_db = FeedbackDB(config=self.config.get("db", {}))
        
        logger.info("ProofreaderPipeline initialized")
    
    def run_text(self, text: str, show_progress: bool = True) -> Dict[str, Any]:
        """
        Process a single text through the complete pipeline while preserving formatting.
        
        Args:
            text: Input text to proofread
            show_progress: Whether to show progress bar during processing
            
        Returns:
            Dict with original, corrected, suggestions, and similarity scores
        """
        import time
        
        # First split into paragraphs to preserve structure
        paragraphs = self.preprocessor.split_paragraphs(text)
        processed_paragraphs = []
        all_processed_sentences = []
        all_sentences = []
        
        # Collect all sentences first for progress tracking
        for paragraph in paragraphs:
            sentences = self.preprocessor.split_sentences(paragraph)
            all_sentences.extend(sentences)
        
        total_sentences = len(all_sentences)
        
        # Create single progress bar with time estimation
        progress_bar = None
        if show_progress and total_sentences > 0:
            progress_bar = tqdm(
                total=total_sentences,
                desc="🔄 Processing sentences",
                unit="sentence",
                ncols=80,
                bar_format='{desc} | {bar} | {percentage:3.0f}% | {remaining} ETA | {rate_fmt}'
            )
        
        # Process each paragraph with overall progress tracking
        sentence_idx = 0
        for paragraph_idx, paragraph in enumerate(paragraphs):
            # Split paragraph into sentences
            sentences = self.preprocessor.split_sentences(paragraph)
            processed_sentences = []
            
            # Process each sentence within the paragraph
            for sentence in sentences:
                # Get grammar correction
                corrected = self.grammar_model.correct(sentence)
                
                # Validate semantic similarity
                similarity = self.validator.compute_similarity(sentence, corrected)
                
                sentence_result = {
                    "original": sentence,
                    "corrected": corrected,
                    "similarity": similarity,
                    "needs_review": similarity < self.validator.threshold
                }
                processed_sentences.append(sentence_result)
                all_processed_sentences.append(sentence_result)
                sentence_idx += 1
                
                # Update progress bar
                if progress_bar:
                    progress_bar.update(1)
            
            # Reconstruct paragraph from processed sentences
            corrected_paragraph = self._reconstruct_paragraph(processed_sentences)
            processed_paragraphs.append(corrected_paragraph)
        
        # Close progress bar
        if progress_bar:
            progress_bar.close()
        
        # Rejoin paragraphs with double line breaks to preserve structure
        corrected_text = "\n\n".join(processed_paragraphs)
        
        return {
            "original": text,
            "corrected": corrected_text,
            "sentences": all_processed_sentences,
            "total_sentences": len(all_processed_sentences),
            "needs_review_count": sum(1 for s in all_processed_sentences if s["needs_review"])
        }
    
    def run_file(self, file_path: str, output_path: str = None) -> str:
        """
        Process a file through the pipeline.
        
        Args:
            file_path: Path to input file
            output_path: Optional path for output file
            
        Returns:
            Corrected text content
        """
        input_path = Path(file_path)
        if not input_path.exists():
            raise FileNotFoundError(f"Input file not found: {file_path}")
        
        # Read input file
        with open(input_path, 'r', encoding='utf-8') as f:
            text = f.read()
        
        # Process through pipeline
        result = self.run_text(text)
        corrected_text = result["corrected"]
        
        # Write output if specified
        if output_path:
            output_file = Path(output_path)
            output_file.parent.mkdir(parents=True, exist_ok=True)
            
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(corrected_text)
            
            # Log correction statistics
            logger.info(f"Processed {result['total_sentences']} sentences, "
                       f"{result['needs_review_count']} need review")
        
        return corrected_text
    
    def _reconstruct_paragraph(self, processed_sentences: List[Dict[str, Any]]) -> str:
        """Reconstruct a paragraph from processed sentences while preserving structure."""
        if not processed_sentences:
            return ""
        
        # Join sentences with single space to preserve sentence structure
        paragraph = " ".join(s["corrected"] for s in processed_sentences)
        return paragraph
    
    def _reconstruct_text(self, processed_sentences: List[Dict[str, Any]]) -> str:
        """Legacy method - kept for backward compatibility."""
        return " ".join(s["corrected"] for s in processed_sentences)
    
    def log_feedback(self, original: str, corrected: str, 
                    similarity: float, accepted: bool) -> None:
        """Log user feedback for learning."""
        self.feedback_db.log_feedback(original, corrected, similarity, accepted)
        logger.debug(f"Logged feedback: accepted={accepted}, similarity={similarity:.3f}")
    
    def close(self):
        """Clean up resources."""
        self.feedback_db.close()