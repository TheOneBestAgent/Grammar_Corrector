"""
Feedback database module for the AI Book Proofreading System.
Handles SQLite database operations for user feedback and learning data.
"""
import sqlite3
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple

logger = logging.getLogger(__name__)


class FeedbackDB:
    """Handles feedback database operations."""
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        Initialize the feedback database.
        
        Args:
            config: Configuration dict with database parameters
        """
        self.config = config or {}
        self.db_path = self.config.get("db_path", "proofreader.db")
        self.enable_backup = self.config.get("enable_backup", True)
        
        # Ensure db directory exists
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        
        # Initialize database
        self._init_database()
        
        logger.info(f"FeedbackDB initialized with database at {self.db_path}")
    
    def _init_database(self) -> None:
        """Initialize database schema."""
        conn = sqlite3.connect(self.db_path)
        try:
            # Create feedback table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS feedback (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    user TEXT,
                    original TEXT NOT NULL,
                    correction TEXT NOT NULL,
                    accepted INTEGER NOT NULL,
                    similarity REAL,
                    source TEXT,
                    sentence_hash TEXT,
                    metadata TEXT
                )
            """)
            
            # Create indexes for performance
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_feedback_timestamp 
                ON feedback(timestamp)
            """)
            
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_feedback_accepted 
                ON feedback(accepted)
            """)
            
            # Create model_store table for tracking model versions
            conn.execute("""
                CREATE TABLE IF NOT EXISTS model_store (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    version TEXT UNIQUE NOT NULL,
                    path TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    metrics TEXT,
                    promoted INTEGER DEFAULT 0
                )
            """)
            
            conn.commit()
            logger.info("Database schema initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing database: {e}")
            raise
        finally:
            conn.close()
    
    def log_feedback(self, original: str, correction: str, 
                    similarity: float, accepted: bool, 
                    user: str = "default", source: str = "api",
                    metadata: Dict[str, Any] = None) -> int:
        """
        Log user feedback.
        
        Args:
            original: Original text
            correction: Corrected text
            similarity: Semantic similarity score
            accepted: Whether user accepted the correction
            user: User identifier
            source: Source of the feedback (cli/gui/batch)
            metadata: Additional metadata
            
        Returns:
            ID of the inserted record
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Generate sentence hash for privacy (optional)
            sentence_hash = self._compute_hash(original)
            
            # Prepare metadata
            metadata_json = json.dumps(metadata or {})
            
            # Insert feedback record
            cursor.execute("""
                INSERT INTO feedback 
                (timestamp, user, original, correction, accepted, similarity, 
                 source, sentence_hash, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                datetime.now().isoformat(),
                user,
                original,
                correction,
                1 if accepted else 0,
                similarity,
                source,
                sentence_hash,
                metadata_json
            ))
            
            feedback_id = cursor.lastrowid
            conn.commit()
            
            logger.debug(f"Logged feedback ID {feedback_id}: accepted={accepted}, similarity={similarity:.3f}")
            return feedback_id
            
        except Exception as e:
            logger.error(f"Error logging feedback: {e}")
            raise
        finally:
            conn.close()
    
    def get_feedback(self, limit: int = 100, accepted_only: bool = False) -> List[Dict[str, Any]]:
        """
        Retrieve feedback records.
        
        Args:
            limit: Maximum number of records to retrieve
            accepted_only: If True, only return accepted corrections
            
        Returns:
            List of feedback records
        """
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            query = "SELECT * FROM feedback"
            params = []
            
            if accepted_only:
                query += " WHERE accepted = 1"
            
            query += " ORDER BY timestamp DESC LIMIT ?"
            params.append(limit)
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            # Convert to dict format
            feedback_list = []
            for row in rows:
                record = dict(row)
                record['accepted'] = bool(record['accepted'])
                if record['metadata']:
                    record['metadata'] = json.loads(record['metadata'])
                feedback_list.append(record)
            
            logger.debug(f"Retrieved {len(feedback_list)} feedback records")
            return feedback_list
            
        except Exception as e:
            logger.error(f"Error retrieving feedback: {e}")
            raise
        finally:
            conn.close()
    
    def prepare_training_dataset(self, min_similarity: float = 0.0) -> List[Tuple[str, str]]:
        """
        Prepare training dataset from accepted feedback.
        
        Args:
            min_similarity: Minimum similarity threshold for training data
            
        Returns:
            List of (input_text, target_text) pairs
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT original, correction 
                FROM feedback 
                WHERE accepted = 1 AND similarity >= ?
                ORDER BY timestamp DESC
            """, (min_similarity,))
            
            rows = cursor.fetchall()
            training_pairs = [(row[0], row[1]) for row in rows]
            
            logger.info(f"Prepared {len(training_pairs)} training pairs (min_similarity={min_similarity})")
            return training_pairs
            
        except Exception as e:
            logger.error(f"Error preparing training dataset: {e}")
            raise
        finally:
            conn.close()
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get database statistics.
        
        Returns:
            Dictionary with database statistics
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Total feedback count
            cursor.execute("SELECT COUNT(*) FROM feedback")
            total_count = cursor.fetchone()[0]
            
            # Accepted vs rejected count
            cursor.execute("SELECT accepted, COUNT(*) FROM feedback GROUP BY accepted")
            acceptance_stats = dict(cursor.fetchall())
            
            # Recent activity (last 24 hours)
            cursor.execute("""
                SELECT COUNT(*) FROM feedback 
                WHERE timestamp > datetime('now', '-1 day')
            """)
            recent_count = cursor.fetchone()[0]
            
            # Average similarity for accepted corrections
            cursor.execute("""
                SELECT AVG(similarity) FROM feedback 
                WHERE accepted = 1 AND similarity IS NOT NULL
            """)
            avg_similarity = cursor.fetchone()[0] or 0.0
            
            stats = {
                "total_feedback": total_count,
                "accepted_count": acceptance_stats.get(1, 0),
                "rejected_count": acceptance_stats.get(0, 0),
                "recent_24h": recent_count,
                "acceptance_rate": acceptance_stats.get(1, 0) / max(total_count, 1),
                "avg_similarity_accepted": round(avg_similarity, 3)
            }
            
            return stats
            
        except Exception as e:
            logger.error(f"Error getting stats: {e}")
            raise
        finally:
            conn.close()
    
    def backup_database(self, backup_path: str = None) -> str:
        """
        Create a backup of the database.
        
        Args:
            backup_path: Custom backup path (optional)
            
        Returns:
            Path to backup file
        """
        if not self.enable_backup:
            logger.info("Backup disabled in configuration")
            return ""
            
        try:
            if backup_path is None:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                backup_path = f"backup_{timestamp}.db"
            
            import shutil
            shutil.copy2(self.db_path, backup_path)
            
            logger.info(f"Database backed up to {backup_path}")
            return backup_path
            
        except Exception as e:
            logger.error(f"Error creating backup: {e}")
            raise
    
    def _compute_hash(self, text: str) -> str:
        """Compute a simple hash for privacy (optional)."""
        import hashlib
        return hashlib.sha256(text.encode()).hexdigest()[:16]
    
    def close(self):
        """Close database connection (placeholder for connection pooling)."""
        logger.info("FeedbackDB closed")
    
    def delete_old_records(self, days: int = 180) -> int:
        """
        Delete records older than specified days (keeping accepted corrections).
        
        Args:
            days: Number of days to keep
            
        Returns:
            Number of records deleted
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Keep accepted corrections, delete rejected ones older than specified days
            cursor.execute("""
                DELETE FROM feedback
                WHERE accepted = 0
                AND timestamp < datetime('now', '-{} days')
            """.format(days))
            
            deleted_count = cursor.rowcount
            conn.commit()
            
            logger.info(f"Deleted {deleted_count} old rejected records")
            return deleted_count
            
        except Exception as e:
            logger.error(f"Error deleting old records: {e}")
            raise
        finally:
            conn.close()
    
    def get_learning_insights(self) -> Dict[str, Any]:
        """
        Get insights about what the system is learning.
        
        Returns:
            Dictionary with learning insights
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Most common accepted corrections (pattern analysis)
            cursor.execute("""
                SELECT
                    original,
                    correction,
                    COUNT(*) as frequency,
                    AVG(similarity) as avg_similarity
                FROM feedback
                WHERE accepted = 1
                GROUP BY original, correction
                ORDER BY frequency DESC
                LIMIT 10
            """)
            
            common_corrections = cursor.fetchall()
            
            # Corrections by similarity threshold
            cursor.execute("""
                SELECT
                    CASE
                        WHEN similarity >= 0.9 THEN 'high'
                        WHEN similarity >= 0.75 THEN 'medium'
                        ELSE 'low'
                    END as quality_level,
                    AVG(similarity) as avg_similarity,
                    COUNT(*) as count,
                    SUM(accepted) as accepted
                FROM feedback
                GROUP BY quality_level
            """)
            
            similarity_analysis = cursor.fetchall()
            
            # Learning trends (last 7 days vs previous 7 days)
            cursor.execute("""
                SELECT
                    'last_7_days' as period,
                    COUNT(*) as corrections,
                    AVG(similarity) as avg_similarity
                FROM feedback
                WHERE timestamp >= datetime('now', '-7 days')
                
                UNION ALL
                
                SELECT
                    'previous_7_days' as period,
                    COUNT(*) as corrections,
                    AVG(similarity) as avg_similarity
                FROM feedback
                WHERE timestamp >= datetime('now', '-14 days')
                AND timestamp < datetime('now', '-7 days')
            """)
            
            trends = cursor.fetchall()
            
            # User preference patterns
            cursor.execute("""
                SELECT
                    source,
                    COUNT(*) as frequency,
                    AVG(similarity) as avg_similarity
                FROM feedback
                WHERE source IS NOT NULL
                GROUP BY source
                ORDER BY frequency DESC
            """)
            
            source_patterns = cursor.fetchall()
            
            # Performance improvement over time
            cursor.execute("""
                SELECT
                    date(timestamp) as date,
                    COUNT(*) as daily_corrections,
                    SUM(accepted) as daily_accepted,
                    AVG(similarity) as daily_avg_similarity
                FROM feedback
                WHERE timestamp >= date('now', '-7 days')
                GROUP BY date(timestamp)
                ORDER BY date
            """)
            
            daily_performance = cursor.fetchall()
            
            conn.close()
            
            return {
                "common_corrections": [
                    {
                        "original": row[0],
                        "correction": row[1],
                        "frequency": row[2],
                        "avg_similarity": round(row[3], 3) if row[3] is not None else 0.0
                    } for row in common_corrections
                ],
                "similarity_analysis": [
                    {
                        "quality_level": row[0],
                        "avg_similarity": round(row[1], 3) if row[1] is not None else 0.0,
                        "total_count": row[2],
                        "accepted": row[3]
                    } for row in similarity_analysis
                ],
                "learning_trends": [
                    {
                        "period": row[0],
                        "corrections": row[1],
                        "avg_similarity": round(row[2], 3) if row[2] is not None else 0.0
                    } for row in trends
                ],
                "source_patterns": [
                    {
                        "source": row[0],
                        "frequency": row[1],
                        "avg_similarity": round(row[2], 3) if row[2] is not None else 0.0
                    } for row in source_patterns
                ],
                "daily_performance": [
                    {
                        "date": row[0],
                        "corrections": row[1],
                        "accepted": row[2],
                        "avg_similarity": round(row[3], 3) if row[3] is not None else 0.0
                    } for row in daily_performance
                ]
            }
            
        except Exception as e:
            logger.error(f"Failed to get learning insights: {e}")
            return {}
    
    def get_learning_report(self) -> str:
        """
        Generate a comprehensive learning report.
        
        Returns:
            Formatted learning report string
        """
        stats = self.get_stats()
        insights = self.get_learning_insights()
        
        report = []
        report.append("🧠 AI LEARNING REPORT")
        report.append("=" * 50)
        
        # Overall statistics
        report.append(f"\n📊 OVERALL STATISTICS")
        report.append(f"Total Feedback: {stats.get('total_feedback', 0)}")
        report.append(f"Accepted Corrections: {stats.get('accepted_count', 0)}")
        report.append(f"Rejected Corrections: {stats.get('rejected_count', 0)}")
        report.append(f"Acceptance Rate: {stats.get('acceptance_rate', 0)*100:.1f}%")
        report.append(f"Recent Activity (24h): {stats.get('recent_24h', 0)}")
        report.append(f"Average Similarity (accepted): {stats.get('avg_similarity_accepted', 0):.3f}")
        
        # Quality distribution
        quality_dist = insights.get('similarity_analysis', [])
        if quality_dist:
            report.append(f"\n🎯 QUALITY DISTRIBUTION")
            for quality in quality_dist:
                level = quality['quality_level']
                total = quality['total_count']
                accepted = quality['accepted']
                rate = (accepted / total * 100) if total > 0 else 0
                report.append(f"{level.title()}: {accepted}/{total} accepted ({rate:.1f}%)")
        
        # Learning trends
        trends = insights.get('learning_trends', [])
        if len(trends) >= 2:
            report.append(f"\n📈 LEARNING TRENDS")
            last_week = trends[0]
            prev_week = trends[1]
            improvement = last_week['corrections'] - prev_week['corrections']
            sim_improvement = last_week['avg_similarity'] - prev_week['avg_similarity']
            report.append(f"Last 7 days: {last_week['corrections']} corrections")
            report.append(f"Previous 7 days: {prev_week['corrections']} corrections")
            report.append(f"Week-over-week change: {improvement:+d} corrections")
            report.append(f"Similarity improvement: {sim_improvement:+.3f}")
        
        # Common corrections learned
        common_corrections = insights.get('common_corrections', [])
        if common_corrections:
            report.append(f"\n🔄 MOST LEARNED PATTERNS")
            for i, correction in enumerate(common_corrections[:5], 1):
                report.append(f"{i}. '{correction['original']}' → '{correction['correction']}'")
                report.append(f"   Frequency: {correction['frequency']} | Similarity: {correction['avg_similarity']}")
        
        # Source patterns
        source_patterns = insights.get('source_patterns', [])
        if source_patterns:
            report.append(f"\n📝 SOURCE USAGE PATTERNS")
            for pattern in source_patterns:
                report.append(f"{pattern['source'].title()}: {pattern['frequency']} corrections (avg similarity: {pattern['avg_similarity']:.3f})")
        
        # Daily performance trend
        daily_perf = insights.get('daily_performance', [])
        if daily_perf:
            report.append(f"\n📅 DAILY PERFORMANCE TREND")
            for day in daily_perf[-5:]:  # Last 5 days
                acceptance_rate = (day['accepted'] / day['corrections']) * 100 if day['corrections'] > 0 else 0
                report.append(f"{day['date']}: {day['corrections']} corrections, {acceptance_rate:.1f}% accepted")
        
        # Learning readiness assessment
        total_feedback = stats.get('total_feedback', 0)
        accepted_count = stats.get('accepted_count', 0)
        
        if total_feedback < 10:
            report.append(f"\n⚠️  LEARNING STATUS: Gathering feedback (need {10 - total_feedback} more corrections)")
        elif accepted_count < 5:
            report.append(f"\n📚 LEARNING STATUS: Learning patterns (need {5 - accepted_count} more accepted corrections)")
        elif accepted_count < 50:
            report.append(f"\n✅ LEARNING STATUS: Pattern recognition active (good progress)")
        else:
            report.append(f"\n🎉 LEARNING STATUS: Advanced learning (ready for retraining)")
        
        # Training dataset readiness
        training_pairs = self.prepare_training_dataset()
        if len(training_pairs) >= 10:
            report.append(f"\n🚀 TRAINING READINESS: {len(training_pairs)} training pairs available")
            report.append(f"   Recommended for model fine-tuning!")
        else:
            report.append(f"\n🔄 TRAINING PREPARATION: {len(training_pairs)} pairs (need {10 - len(training_pairs)} more for training)")
        
        return "\n".join(report)