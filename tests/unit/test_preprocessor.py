"""
Unit tests for the text preprocessor module.
"""
import pytest
import sys
from pathlib import Path

# Add src to path for imports
sys.path.append(str(Path(__file__).parent.parent.parent / "src"))

from src.preprocessor import TextPreprocessor


class TestTextPreprocessor:
    """Test cases for TextPreprocessor class."""
    
    @pytest.fixture
    def preprocessor(self):
        """Create a preprocessor instance for testing."""
        return TextPreprocessor()
    
    def test_normalize_basic(self, preprocessor):
        """Test basic text normalization."""
        test_cases = [
            ("Hello world", "Hello world"),
            ("Hello   world", "Hello world"),  # Multiple spaces
            ("Hello\tworld", "Hello world"),   # Tab characters
            ("\n\nHello world\n\n", "Hello world"),  # Leading/trailing newlines
            ("Hello world", "Hello world"),   # Non-breaking space
        ]
        
        for input_text, expected in test_cases:
            result = preprocessor.normalize(input_text)
            assert result == expected
    
    def test_normalize_unicode_quotes(self, preprocessor):
        """Test Unicode quote normalization."""
        test_cases = [
            ("Hello 'world'", "Hello 'world'"),
            ("Hello ‘world’", "Hello 'world'"),
            ("Hello \"world\"", "Hello \"world\""),
            ("Hello \"world\"", "Hello \"world\""),
        ]
        
        for input_text, expected in test_cases:
            result = preprocessor.normalize(input_text)
            assert result == expected
    
    def test_normalize_empty_text(self, preprocessor):
        """Test normalization of empty text."""
        assert preprocessor.normalize("") == ""
        assert preprocessor.normalize(None) == ""
    
    def test_split_sentences_basic(self, preprocessor):
        """Test basic sentence splitting."""
        text = "This is the first sentence. This is the second sentence!"
        result = preprocessor.split_sentences(text)
        expected = ["This is the first sentence.", "This is the second sentence!"]
        assert result == expected
    
    def test_split_sentences_with_multiple_punctuation(self, preprocessor):
        """Test sentence splitting with multiple punctuation marks."""
        text = "First sentence... Second sentence? Third sentence!"
        result = preprocessor.split_sentences(text)
        expected = ["First sentence...", "Second sentence?", "Third sentence!"]
        assert result == expected
    
    def test_split_sentences_empty_input(self, preprocessor):
        """Test sentence splitting with empty input."""
        assert preprocessor.split_sentences("") == []
        assert preprocessor.split_sentences(None) == []
    
    def test_split_sentences_no_punctuation(self, preprocessor):
        """Test sentence splitting when no punctuation found."""
        text = "This is just one long sentence without punctuation"
        result = preprocessor.split_sentences(text)
        assert len(result) == 1
        assert result[0] == text
    
    def test_split_paragraphs(self, preprocessor):
        """Test paragraph splitting."""
        text = "First paragraph.\n\nSecond paragraph.\n\nThird paragraph."
        result = preprocessor.split_paragraphs(text)
        expected = ["First paragraph.", "Second paragraph.", "Third paragraph."]
        assert result == expected
    
    def test_split_paragraphs_empty_input(self, preprocessor):
        """Test paragraph splitting with empty input."""
        assert preprocessor.split_paragraphs("") == []
        assert preprocessor.split_paragraphs(None) == []
    
    def test_tokenize_words(self, preprocessor):
        """Test word tokenization."""
        text = "Hello, world! This is a test."
        result = preprocessor.tokenize_words(text)
        expected = ["Hello", "world", "This", "is", "a", "test"]
        assert result == expected
    
    def test_tokenize_words_empty(self, preprocessor):
        """Test word tokenization with empty input."""
        assert preprocessor.tokenize_words("") == []
        assert preprocessor.tokenize_words(None) == []
    
    def test_clean_text(self, preprocessor):
        """Test comprehensive text cleaning."""
        test_cases = [
            # Remove excessive punctuation
            ("Hello!!!", "Hello!!"),
            # Fix spacing around punctuation
            ("Hello ,world", "Hello,world"),
            ("Hello world ,", "Hello world,"),
            # Normalize unicode
            ("Hello world", "Hello world"),
        ]
        
        for input_text, expected in test_cases:
            result = preprocessor.clean_text(input_text)
            assert result == expected
    
    def test_clean_text_empty(self, preprocessor):
        """Test cleaning of empty text."""
        assert preprocessor.clean_text("") == ""
        assert preprocessor.clean_text(None) == ""
    
    def test_split_sentences_integration(self, preprocessor):
        """Test complete preprocessing pipeline."""
        text = "Hello world! This is a test. How are you?"
        
        # First normalize
        normalized = preprocessor.normalize(text)
        
        # Then split sentences
        sentences = preprocessor.split_sentences(normalized)
        
        assert len(sentences) == 3
        assert "Hello world!" in sentences
        assert "This is a test." in sentences
        assert "How are you?" in sentences