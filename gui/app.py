#!/usr/bin/env python3
"""
Gradio GUI for the AI Book Proofreading System.
Provides an interactive interface for reviewing and accepting corrections.
"""
import sys
import os
import json
import logging
from pathlib import Path

# Add src to path for imports
sys.path.append(str(Path(__file__).parent.parent / "src"))

import gradio as gr
from pipeline import ProofreaderPipeline
from db import FeedbackDB


def setup_logging():
    """Setup basic logging."""
    logging.basicConfig(level=logging.INFO)
    return logging.getLogger(__name__)


class ProofreaderGUI:
    """GUI wrapper for the proofreader pipeline."""
    
    def __init__(self):
        """Initialize the GUI."""
        self.logger = setup_logging()
        
        # Initialize pipeline
        config = {
            "model": {"model_name": "prithivida/grammar_error_correcter_v1"},
            "validator": {"similarity_threshold": 0.85},
            "db": {"db_path": "proofreader.db"}
        }
        self.pipeline = ProofreaderPipeline(config=config)
        self.feedback_db = FeedbackDB(config=config)
        
        self.logger.info("Proofreader GUI initialized")
    
    def process_text(self, text, threshold):
        """
        Process text and return results for GUI.
        
        Args:
            text: Input text
            threshold: Similarity threshold
            
        Returns:
            Processed results for display
        """
        if not text.strip():
            return "", "", [], "Please enter some text to process."
        
        try:
            # Update pipeline threshold
            self.pipeline.validator.threshold = threshold
            
            # Process text
            result = self.pipeline.run_text(text)
            
            # Prepare display data
            original_sentences = [s["original"] for s in result["sentences"]]
            corrected_sentences = [s["corrected"] for s in result["sentences"]]
            similarities = [f"{s['similarity']:.3f}" for s in result["sentences"]]
            needs_review = [s["needs_review"] for s in result["sentences"]]
            
            # Store current result for feedback
            self.current_result = result
            
            # Create summary
            summary = f"""
            Processed {result['total_sentences']} sentences
            Auto-applied: {result['total_sentences'] - result['needs_review_count']}
            Needs review: {result['needs_review_count']}
            """
            
            return (result["corrected"], "\n\n".join(original_sentences), 
                   similarities, summary)
            
        except Exception as e:
            self.logger.error(f"Error processing text: {e}")
            return "", "", [], f"Error: {str(e)}"
    
    def accept_correction(self, index):
        """
        Accept a correction and log feedback.
        
        Args:
            index: Index of the sentence to accept
            
        Returns:
            Status message
        """
        try:
            if not hasattr(self, 'current_result') or index >= len(self.current_result["sentences"]):
                return "No correction available to accept."
            
            sentence_data = self.current_result["sentences"][index]
            original = sentence_data["original"]
            corrected = sentence_data["corrected"]
            similarity = sentence_data["similarity"]
            
            # Log feedback
            self.feedback_db.log_feedback(
                original=original,
                correction=corrected,
                similarity=similarity,
                accepted=True,
                user="gui_user",
                source="gui"
            )
            
            self.logger.info(f"Accepted correction for sentence {index + 1}")
            return f"Correction accepted for sentence {index + 1} (similarity: {similarity:.3f})"
            
        except Exception as e:
            self.logger.error(f"Error accepting correction: {e}")
            return f"Error: {str(e)}"
    
    def reject_correction(self, index):
        """
        Reject a correction and log feedback.
        
        Args:
            index: Index of the sentence to reject
            
        Returns:
            Status message
        """
        try:
            if not hasattr(self, 'current_result') or index >= len(self.current_result["sentences"]):
                return "No correction available to reject."
            
            sentence_data = self.current_result["sentences"][index]
            original = sentence_data["original"]
            corrected = sentence_data["corrected"]
            similarity = sentence_data["similarity"]
            
            # Log feedback
            self.feedback_db.log_feedback(
                original=original,
                correction=corrected,
                similarity=similarity,
                accepted=False,
                user="gui_user",
                source="gui"
            )
            
            self.logger.info(f"Rejected correction for sentence {index + 1}")
            return f"Correction rejected for sentence {index + 1} (similarity: {similarity:.3f})"
            
        except Exception as e:
            self.logger.error(f"Error rejecting correction: {e}")
            return f"Error: {str(e)}"
    
    def get_feedback_stats(self):
        """Get feedback statistics."""
        try:
            stats = self.feedback_db.get_stats()
            return json.dumps(stats, indent=2)
        except Exception as e:
            return f"Error getting stats: {str(e)}"
    
    def close(self):
        """Clean up resources."""
        self.pipeline.close()
        self.feedback_db.close()


def create_interface():
    """Create the Gradio interface."""
    gui = ProofreaderGUI()
    
    # Custom CSS for better appearance
    css = """
    .gradio-container {
        max-width: 1200px;
        margin: auto;
    }
    .correction-box {
        background-color: #f0f8ff;
        border: 1px solid #ddd;
        border-radius: 8px;
        padding: 10px;
        margin: 5px 0;
    }
    .similarity-good {
        color: green;
        font-weight: bold;
    }
    .similarity-bad {
        color: red;
        font-weight: bold;
    }
    """
    
    with gr.Blocks(css=css, title="AI Book Proofreading System") as interface:
        gr.Markdown("# 📝 AI Book Proofreading System")
        gr.Markdown("Correct grammar while preserving meaning with semantic validation")
        
        with gr.Row():
            with gr.Column(scale=1):
                input_text = gr.Textbox(
                    label="Input Text",
                    placeholder="Enter your text here...",
                    lines=10,
                    info="Enter the text you want to proofread"
                )
                
                threshold = gr.Slider(
                    minimum=0.0,
                    maximum=1.0,
                    value=0.85,
                    step=0.05,
                    label="Similarity Threshold",
                    info="Minimum similarity required to auto-apply corrections"
                )
                
                process_btn = gr.Button("Process Text", variant="primary")
            
            with gr.Column(scale=1):
                corrected_text = gr.Textbox(
                    label="Corrected Text",
                    lines=10,
                    readonly=True
                )
                
                original_display = gr.JSON(
                    label="Original Sentences",
                    info="Original sentences for comparison"
                )
                
                similarities_display = gr.JSON(
                    label="Similarity Scores",
                    info="Semantic similarity scores for each sentence"
                )
        
        gr.Markdown("---")
        gr.Markdown("## Feedback & Control")
        
        with gr.Row():
            sentence_index = gr.Number(
                label="Sentence Index",
                value=0,
                minimum=0,
                info="Index of sentence to accept/reject (0-based)"
            )
            
            with gr.Column():
                accept_btn = gr.Button("Accept Correction", variant="success")
                reject_btn = gr.Button("Reject Correction", variant="stop")
                stats_btn = gr.Button("Show Stats")
        
        status_output = gr.Textbox(label="Status", readonly=True)
        stats_output = gr.JSON(label="Feedback Statistics")
        
        # Wire up the interface
        process_btn.click(
            fn=gui.process_text,
            inputs=[input_text, threshold],
            outputs=[corrected_text, original_display, similarities_display, status_output]
        )
        
        accept_btn.click(
            fn=gui.accept_correction,
            inputs=[sentence_index],
            outputs=[status_output]
        )
        
        reject_btn.click(
            fn=gui.reject_correction,
            inputs=[sentence_index],
            outputs=[status_output]
        )
        
        stats_btn.click(
            fn=gui.get_feedback_stats,
            outputs=[stats_output]
        )
        
        # Cleanup on close
        interface.load(
            lambda: None,
            outputs=None,
            queue=False
        )
        
        interface.close = lambda: gui.close()
    
    return interface


def main():
    """Main entry point for GUI."""
    interface = create_interface()
    
    print("Starting AI Book Proofreading System GUI...")
    print("The interface will be available at: http://localhost:7860")
    
    # Launch the interface
    interface.launch(
        server_name="0.0.0.0",
        server_port=7860,
        share=False,
        show_error=True,
        inbrowser=False
    )


if __name__ == "__main__":
    main()