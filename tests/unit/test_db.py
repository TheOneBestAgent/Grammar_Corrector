"""
Unit tests for the feedback database module.
"""
import pytest
import tempfile
import os
import json
from pathlib import Path
import sys
from datetime import datetime

# Add src to path for imports
sys.path.append(str(Path(__file__).parent.parent.parent / "src"))

from src.db import FeedbackDB


class TestFeedbackDB:
    """Test cases for FeedbackDB class."""
    
    @pytest.fixture
    def temp_db(self):
        """Create a temporary database for testing."""
        with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as f:
            db_path = f.name
        
        try:
            config = {"db_path": db_path}
            db = FeedbackDB(config=config)
            yield db
        finally:
            # Cleanup
            if os.path.exists(db_path):
                os.unlink(db_path)
    
    def test_init_database(self, temp_db):
        """Test database initialization."""
        db_path = temp_db.config["db_path"]
        assert os.path.exists(db_path)
        
        # Database should be initialized without errors
        assert os.path.exists(db_path)
    
    def test_log_feedback(self, temp_db):
        """Test logging feedback."""
        feedback_id = temp_db.log_feedback(
            original="I has went to the store.",
            correction="I have gone to the store.",
            similarity=0.92,
            accepted=True,
            user="test_user",
            source="test"
        )
        
        assert feedback_id is not None
        assert isinstance(feedback_id, int)
    
    def test_get_feedback(self, temp_db):
        """Test retrieving feedback."""
        # Add some test feedback
        temp_db.log_feedback("text1", "corrected1", 0.9, True, "user1")
        temp_db.log_feedback("text2", "corrected2", 0.8, False, "user2")
        
        # Get all feedback
        feedback = temp_db.get_feedback(limit=10)
        assert len(feedback) == 2
        
        # Check first record
        first = feedback[0]
        assert "original" in first
        assert "correction" in first
        assert "accepted" in first
        assert "similarity" in first
        assert "timestamp" in first
    
    def test_get_feedback_accepted_only(self, temp_db):
        """Test retrieving only accepted feedback."""
        # Add mixed feedback
        temp_db.log_feedback("text1", "corrected1", 0.9, True, "user1")
        temp_db.log_feedback("text2", "corrected2", 0.8, False, "user2")
        temp_db.log_feedback("text3", "corrected3", 0.95, True, "user3")
        
        # Get only accepted
        accepted = temp_db.get_feedback(accepted_only=True)
        assert len(accepted) == 2
        
        # Verify all are accepted
        for record in accepted:
            assert record["accepted"] is True
    
    def test_prepare_training_dataset(self, temp_db):
        """Test preparing training dataset."""
        # Add test data with varying similarity
        temp_db.log_feedback("text1", "corrected1", 0.9, True)  # High similarity
        temp_db.log_feedback("text2", "corrected2", 0.7, True)  # Accept but low similarity
        temp_db.log_feedback("text3", "corrected3", 0.5, True)  # Low similarity
        temp_db.log_feedback("text4", "corrected4", 0.8, False)  # Rejected
        
        # Get training data with default threshold
        dataset = temp_db.prepare_training_dataset()
        assert len(dataset) == 3  # All accepted corrections
        
        # Check format
        for input_text, target_text in dataset:
            assert isinstance(input_text, str)
            assert isinstance(target_text, str)
    
    def test_prepare_training_dataset_min_similarity(self, temp_db):
        """Test training dataset with minimum similarity threshold."""
        temp_db.log_feedback("text1", "corrected1", 0.9, True)
        temp_db.log_feedback("text2", "corrected2", 0.7, True)
        temp_db.log_feedback("text3", "corrected3", 0.5, True)
        
        # Filter by similarity >= 0.8
        dataset = temp_db.prepare_training_dataset(min_similarity=0.8)
        assert len(dataset) == 1  # Only high similarity
    
    def test_get_stats(self, temp_db):
        """Test database statistics."""
        # Add test data
        temp_db.log_feedback("text1", "corrected1", 0.9, True)
        temp_db.log_feedback("text2", "corrected2", 0.7, True)
        temp_db.log_feedback("text3", "corrected3", 0.8, False)
        
        stats = temp_db.get_stats()
        
        assert stats["total_feedback"] == 3
        assert stats["accepted_count"] == 2
        assert stats["rejected_count"] == 1
        assert stats["acceptance_rate"] == 2/3
        assert 0.0 <= stats["avg_similarity_accepted"] <= 1.0
        assert stats["recent_24h"] >= 0
    
    def test_backup_database(self, temp_db):
        """Test database backup."""
        # Add some data
        temp_db.log_feedback("text1", "corrected1", 0.9, True)
        
        # Create backup
        backup_path = temp_db.backup_database()
        assert os.path.exists(backup_path)
        
        # Verify backup contains data
        import sqlite3
        backup_conn = sqlite3.connect(backup_path)
        cursor = backup_conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM feedback")
        count = cursor.fetchone()[0]
        backup_conn.close()
        
        assert count == 1
    
    def test_compute_hash(self, temp_db):
        """Test sentence hash computation."""
        text = "This is a test sentence."
        hash1 = temp_db._compute_hash(text)
        hash2 = temp_db._compute_hash(text)
        
        assert len(hash1) == 16
        assert hash1 == hash2  # Same input should give same hash
        
        # Different text should give different hash
        different_text = "This is a different sentence."
        hash3 = temp_db._compute_hash(different_text)
        assert hash1 != hash3
    
    def test_delete_old_records(self, temp_db):
        """Test deleting old rejected records."""
        # This is a simplified test since we can't easily manipulate timestamps
        # In a real scenario, you'd need to manually set up old records
        deleted = temp_db.delete_old_records(days=1)
        assert isinstance(deleted, int)
    
    def test_metadata_handling(self, temp_db):
        """Test metadata storage and retrieval."""
        metadata = {"source": "test", "session": "test123"}
        
        temp_db.log_feedback(
            original="text1",
            correction="corrected1",
            similarity=0.9,
            accepted=True,
            metadata=metadata
        )
        
        # Retrieve and check metadata
        feedback = temp_db.get_feedback(limit=1)
        assert len(feedback) == 1
        assert feedback[0]["metadata"] == metadata
    
    def test_close_method(self, temp_db):
        """Test close method doesn't raise errors."""
        # Should not raise any exceptions
        temp_db.close()
    
    def test_feedback_with_special_characters(self, temp_db):
        """Test feedback with special characters and Unicode."""
        special_text = "Hello 世界! ñoé çãráctërś @#$%"
        
        feedback_id = temp_db.log_feedback(
            original=special_text,
            correction=special_text.upper(),
            similarity=0.95,
            accepted=True
        )
        
        # Retrieve and verify
        feedback = temp_db.get_feedback(limit=1)
        assert len(feedback) == 1
        assert feedback[0]["original"] == special_text