"""
Integration tests for the complete proofreading pipeline.
"""
import pytest
import tempfile
import os
import json
from pathlib import Path
import sys

# Add src to path for imports
sys.path.append(str(Path(__file__).parent.parent.parent / "src"))

from src.pipeline import ProofreaderPipeline
from src.preprocessor import TextPreprocessor
from src.db import FeedbackDB


class TestPipelineIntegration:
    """Integration tests for the complete pipeline."""
    
    @pytest.fixture
    def test_config(self):
        """Create test configuration."""
        return {
            "model": {
                "model_name": "prithivida/grammar_error_correcter_v1",
                "batch_size": 2,
                "max_length": 256
            },
            "validator": {
                "similarity_threshold": 0.7  # Lower threshold for testing
            },
            "db": {
                "db_path": "test_proofreader.db"
            }
        }
    
    @pytest.fixture
    def pipeline(self, test_config):
        """Create a test pipeline."""
        # Use temporary database
        pipeline = ProofreaderPipeline(config=test_config)
        yield pipeline
        # Cleanup
        if os.path.exists("test_proofreader.db"):
            os.unlink("test_proofreader.db")
    
    def test_preprocessor_only(self, pipeline):
        """Test preprocessor component in isolation."""
        text = "Hello world! This is a test sentence. How are you?"
        
        sentences = pipeline.preprocessor.split_sentences(text)
        
        assert len(sentences) == 3
        assert "Hello world!" in sentences
        assert "This is a test sentence." in sentences
        assert "How are you?" in sentences
    
    def test_preprocessor_normalization(self, pipeline):
        """Test text normalization."""
        text_with_quotes = "Hello ‘world’ and \"friend\"!"
        normalized = pipeline.preprocessor.normalize(text_with_quotes)
        
        assert "'" in normalized or '"' in normalized
        assert "Hello" in normalized
    
    def test_simple_correction_pipeline(self, pipeline):
        """Test simple text correction without model inference."""
        # This test uses mock behavior since we're not loading heavy models
        original_text = "Hello world! This is a test."
        
        # Test that pipeline initializes correctly
        assert pipeline.preprocessor is not None
        assert pipeline.validator is not None
        assert pipeline.feedback_db is not None
        
        # Test basic pipeline structure
        sentences = pipeline.preprocessor.split_sentences(original_text)
        assert len(sentences) > 0
    
    def test_feedback_integration(self, pipeline):
        """Test feedback logging integration."""
        original = "I has went to the store."
        corrected = "I have gone to the store."
        similarity = 0.9
        
        # Log feedback through pipeline
        pipeline.log_feedback(original, corrected, similarity, True)
        
        # Verify feedback was logged
        feedback = pipeline.feedback_db.get_feedback(limit=1)
        assert len(feedback) == 1
        assert feedback[0]["original"] == original
        assert feedback[0]["accepted"] is True
        assert feedback[0]["similarity"] == similarity
    
    def test_pipeline_with_custom_config(self):
        """Test pipeline with custom configuration."""
        custom_config = {
            "model": {"batch_size": 8},
            "validator": {"similarity_threshold": 0.9},
            "db": {"db_path": "custom_test.db"}
        }
        
        pipeline = ProofreaderPipeline(config=custom_config)
        
        assert pipeline.grammar_model.batch_size == 8
        assert pipeline.validator.threshold == 0.9
        
        # Cleanup
        if os.path.exists("custom_test.db"):
            os.unlink("custom_test.db")
    
    def test_pipeline_file_processing_structure(self, pipeline):
        """Test file processing structure without actual file I/O."""
        # Test that the pipeline can handle file paths
        # (without actually creating files since we're testing structure)
        try:
            # This should raise FileNotFoundError for non-existent file
            pipeline.run_file("nonexistent_file.txt")
            assert False, "Should have raised FileNotFoundError"
        except FileNotFoundError:
            # Expected behavior
            pass
    
    def test_preprocessor_integration(self, pipeline):
        """Test preprocessor integration with pipeline."""
        text = "First sentence. Second sentence! Third sentence?"
        
        # Process through preprocessor
        sentences = pipeline.preprocessor.split_sentences(text)
        normalized_text = pipeline.preprocessor.normalize(text)
        paragraphs = pipeline.preprocessor.split_paragraphs(text)
        
        # Verify integration
        assert len(sentences) == 3
        assert normalized_text == text  # Should be unchanged for clean text
        assert len(paragraphs) == 1
        assert text in paragraphs
    
    def test_pipeline_configuration_loading(self, pipeline):
        """Test that pipeline properly loads configuration."""
        # Verify all components are properly initialized
        assert pipeline.preprocessor is not None
        assert pipeline.grammar_model is not None
        assert pipeline.validator is not None
        assert pipeline.feedback_db is not None
        
        # Test component configurations
        assert hasattr(pipeline.grammar_model, 'batch_size')
        assert hasattr(pipeline.validator, 'threshold')
    
    def test_text_processing_edge_cases(self, pipeline):
        """Test edge cases in text processing."""
        edge_cases = [
            "",  # Empty text
            "   ",  # Whitespace only
            "A",  # Single character
            "Sentence with no ending punctuation",  # No punctuation
            "Multiple!!! punctuation??? marks",  # Multiple punctuation
        ]
        
        for text in edge_cases:
            # Should not raise exceptions
            sentences = pipeline.preprocessor.split_sentences(text)
            normalized = pipeline.preprocessor.normalize(text)
            
            # Basic validation
            assert isinstance(sentences, list)
            assert isinstance(normalized, str)
    
    def test_feedback_statistics_integration(self, pipeline):
        """Test that feedback statistics work through pipeline."""
        # Add some test feedback
        pipeline.log_feedback("text1", "corrected1", 0.9, True, "test_user")
        pipeline.log_feedback("text2", "corrected2", 0.7, False, "test_user")
        
        # Get statistics
        stats = pipeline.feedback_db.get_stats()
        
        # Verify statistics are reasonable
        assert stats["total_feedback"] == 2
        assert stats["accepted_count"] == 1
        assert stats["rejected_count"] == 1
        assert stats["acceptance_rate"] == 0.5
        assert 0.0 <= stats["avg_similarity_accepted"] <= 1.0
    
    def test_pipeline_cleanup(self, pipeline):
        """Test that pipeline cleanup works."""
        # Should not raise any exceptions
        pipeline.close()
        
        # Database should still be accessible after close for cleanup operations
        # (this simulates real-world usage where cleanup doesn't break everything)
        feedback = pipeline.feedback_db.get_feedback(limit=1)
        assert isinstance(feedback, list)