"""
Text preprocessing module for the AI Book Proofreading System.
Handles normalization, sentence splitting, and basic sanitization.
"""
import re
import logging
from typing import List

logger = logging.getLogger(__name__)


class TextPreprocessor:
    """Handles text preprocessing tasks."""
    
    def __init__(self):
        """Initialize the preprocessor."""
        # Common sentence-ending patterns
        self.sentence_endings = r'[.!?]+'
        # Paragraph separators
        self.paragraph_separators = r'\n\s*\n'
        
    def normalize(self, text: str) -> str:
        """
        Normalize text by cleaning encoding issues and standardizing whitespace.
        Preserves paragraph breaks and structure.
        
        Args:
            text: Raw input text
            
        Returns:
            Normalized text
        """
        if not text:
            return ""
        
        # Remove null bytes and other control characters except basic whitespace and newlines
        text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', text)
        
        # Normalize Unicode characters
        text = text.replace('\xa0', ' ')  # non-breaking space
        text = text.replace('\u2018', "'")  # smart single quotes
        text = text.replace('\u2019', "'")
        text = text.replace('\u201c', '"')  # smart double quotes
        text = text.replace('\u201d', '"')
        
        # Standardize whitespace but preserve paragraph breaks
        # Replace multiple spaces with single space, but keep newlines
        text = re.sub(r'[ \t]+', ' ', text)  # only spaces and tabs
        text = re.sub(r'\r\n', '\n', text)   # normalize line endings
        text = text.strip()
        
        return text
    
    def split_sentences(self, text: str) -> List[str]:
        """
        Split text into individual sentences.
        
        Args:
            text: Input text to split
            
        Returns:
            List of sentences
        """
        if not text:
            return []
        
        # Normalize the text first
        normalized = self.normalize(text)
        
        # Split on sentence endings while preserving the punctuation
        sentences = re.split(f'({self.sentence_endings})', normalized)
        
        # Reconstruct sentences with their punctuation
        reconstructed = []
        for i in range(0, len(sentences), 2):
            if i < len(sentences):
                sentence = sentences[i].strip()
                if i + 1 < len(sentences):
                    sentence += sentences[i + 1]
                
                if sentence.strip():  # Only add non-empty sentences
                    reconstructed.append(sentence.strip())
        
        # Handle the case where no sentence endings were found
        if not reconstructed and normalized:
            reconstructed = [normalized]
        
        logger.debug(f"Split text into {len(reconstructed)} sentences")
        return reconstructed
    
    def split_paragraphs(self, text: str) -> List[str]:
        """
        Split text into paragraphs.
        
        Args:
            text: Input text to split
            
        Returns:
            List of paragraphs
        """
        if not text:
            return []
        
        # Split on double newlines before normalization
        paragraphs = text.split('\n\n')
        
        # Filter out empty paragraphs and normalize each one
        cleaned_paragraphs = []
        for p in paragraphs:
            if p.strip():
                cleaned_paragraphs.append(self.normalize(p.strip()))
        
        logger.debug(f"Split text into {len(cleaned_paragraphs)} paragraphs")
        return cleaned_paragraphs
    
    def tokenize_words(self, text: str) -> List[str]:
        """
        Tokenize text into words.
        
        Args:
            text: Input text
            
        Returns:
            List of words
        """
        if not text:
            return []
        
        # Simple word tokenization
        words = re.findall(r'\b\w+\b', text)
        return words
    
    def clean_text(self, text: str) -> str:
        """
        Perform comprehensive text cleaning.
        
        Args:
            text: Input text to clean
            
        Returns:
            Cleaned text
        """
        if not text:
            return ""
        
        # Apply all cleaning steps
        text = self.normalize(text)
        
        # Remove excessive punctuation (keep only double punctuation)
        text = re.sub(r'([.!?]){3,}', r'\1\1', text)
        
        # Fix common spacing issues around punctuation
        text = re.sub(r'\s+([,.!?])', r'\1', text)
        text = re.sub(r'([.!?])([A-Za-z])', r'\1 \2', text)
        
        # Ensure proper spacing after sentences
        text = re.sub(r'([.!?])\s*([A-Z])', r'\1 \2', text)
        
        return text.strip()