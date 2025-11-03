#!/usr/bin/env python3
"""
CLI tool for the AI Book Proofreading System.
Provides command-line interface for processing files and text.
"""
import argparse
import json
import logging
import sys
from pathlib import Path
from typing import Optional

# Add src to path for imports
sys.path.append(str(Path(__file__).parent.parent / "src"))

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

from pipeline import ProofreaderPipeline
from preprocessor import TextPreprocessor


def setup_logging(verbosity: int = 0):
    """Setup logging configuration."""
    level = logging.WARNING
    if verbosity == 1:
        level = logging.INFO
    elif verbosity >= 2:
        level = logging.DEBUG
    
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )


def interactive_review(pipeline: ProofreaderPipeline, result: dict, enable_feedback: bool = True) -> dict:
    """
    Interactive review of sentences needing manual attention.
    
    Args:
        pipeline: The proofreader's pipeline
        result: The processing result containing sentences
        enable_feedback: Whether to log feedback to database
        
    Returns:
        Updated result with user decisions
    """
    sentences_needing_review = [s for s in result["sentences"] if s["needs_review"]]
    
    if not sentences_needing_review:
        print("\n✅ No sentences need manual review!")
        return result
    
    print(f"\n🔍 Interactive Review - {len(sentences_needing_review)} sentences need your attention:")
    print("="*80)
    
    for i, sentence_data in enumerate(sentences_needing_review, 1):
        print(f"\n📝 Sentence {i}/{len(sentences_needing_review)}")
        print(f"Similarity Score: {sentence_data['similarity']:.3f}")
        print("-"*40)
        print(f"ORIGINAL:  {sentence_data['original']}")
        print(f"CORRECTED: {sentence_data['corrected']}")
        print("-"*40)
        
        while True:
            choice = input("Choose: [a]ccept AI correction, [c]hange to your text, [s]kip: ").lower().strip()
            
            if choice in ['a', 'accept']:
                sentence_data['user_decision'] = 'accept'
                sentence_data['final_correction'] = sentence_data['corrected']
                sentence_data['needs_review'] = False
                print("✅ AI correction accepted")
                break
            elif choice in ['c', 'change']:
                new_text = input("Enter your corrected version: ").strip()
                if new_text:
                    sentence_data['user_decision'] = 'change'
                    sentence_data['final_correction'] = new_text
                    sentence_data['needs_review'] = False
                    print("✅ Custom correction accepted")
                    break
                else:
                    print("❌ Please enter a non-empty correction")
            elif choice in ['s', 'skip']:
                sentence_data['user_decision'] = 'skip'
                sentence_data['final_correction'] = sentence_data['original']
                print("⏭️  Skipped")
                break
            else:
                print("❌ Please choose: a (accept), c (change), or s (skip)")
        
        # Log feedback to database
        if enable_feedback:
            is_accepted = sentence_data['user_decision'] in ['accept', 'change']
            pipeline.log_feedback(
                sentence_data['original'],
                sentence_data['final_correction'],
                sentence_data['similarity'],
                is_accepted
            )
    
    # Reconstruct corrected text with user decisions
    final_sentences = []
    for sentence_data in result["sentences"]:
        if sentence_data["needs_review"]:
            # Find the corresponding reviewed sentence
            reviewed = next((s for s in sentences_needing_review if s["original"] == sentence_data["original"]), None)
            if reviewed:
                sentence_data = reviewed.copy()
        
        final_sentences.append(sentence_data)
    
    # Reconstruct the final corrected text
    final_corrected = reconstruct_final_text(final_sentences)
    
    result["corrected"] = final_corrected
    result["sentences"] = final_sentences
    result["needs_review_count"] = 0  # All reviewed
    
    print(f"\n✅ Interactive review completed! All {len(sentences_needing_review)} sentences processed.")
    return result


def reconstruct_final_text(sentences_data: list) -> str:
    """
    Reconstruct the final corrected text from processed sentences.
    This version handles formatting preservation better.
    """
    if not sentences_data:
        return ""
    
    # Group sentences by paragraphs (simple heuristic)
    paragraphs = []
    current_paragraph = []
    
    for sentence_data in sentences_data:
        # Simple heuristic: if sentence is short and ends with a period, it might be a new paragraph
        if len(current_paragraph) > 0 and len(sentence_data.get('final_correction', sentence_data['corrected'])) < 50:
            # Check if this looks like a title or header
            text = sentence_data.get('final_correction', sentence_data['corrected']).strip()
            if text and (text.isupper() or text.endswith('.') and len(text.split()) <= 10):
                # Start new paragraph
                if current_paragraph:
                    paragraphs.append(" ".join(current_paragraph))
                    current_paragraph = []
        
        current_paragraph.append(sentence_data.get('final_correction', sentence_data['corrected']))
    
    # Add the last paragraph
    if current_paragraph:
        paragraphs.append(" ".join(current_paragraph))
    
    return "\n\n".join(paragraphs)


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="AI Book Proofreading System - Grammar correction with semantic validation"
    )
    
    # Input options - make optional when using learning report
    parser.add_argument(
        "--input", "-i",
        help="Input file to process"
    )
    parser.add_argument(
        "--text", "-t",
        help="Input text to process directly"
    )
    
    # Output options
    parser.add_argument(
        "--export", "-o",
        help="Output file for corrected text"
    )
    parser.add_argument(
        "--export-json", "-j",
        help="Output file for detailed results (JSON)"
    )
    
    # Configuration options
    parser.add_argument(
        "--model-name",
        default="prithivida/grammar_error_correcter_v1",
        help="Grammar correction model name"
    )
    parser.add_argument(
        "--similarity-threshold", "-s",
        type=float,
        default=0.85,
        help="Semantic similarity threshold (0.0-1.0)"
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=4,
        help="Batch size for model inference"
    )
    parser.add_argument(
        "--max-length",
        type=int,
        default=512,
        help="Maximum token length for model input"
    )
    
    # Output formatting
    parser.add_argument(
        "--quiet", "-q",
        action="store_true",
        help="Suppress progress output"
    )
    parser.add_argument(
        "--verbose", "-v",
        action="count",
        default=0,
        help="Increase verbosity (can be used multiple times)"
    )
    parser.add_argument(
        "--stats",
        action="store_true",
        help="Show processing statistics"
    )
    
    # Feedback options
    parser.add_argument(
        "--no-feedback",
        action="store_true",
        help="Disable logging feedback to database"
    )
    parser.add_argument(
        "--interactive-review",
        action="store_true",
        help="Interactive review of sentences needing manual attention"
    )
    
    parser.add_argument(
        "--learning-report",
        action="store_true",
        help="Show AI learning insights and feedback statistics (no text processing)"
    )
    
    args = parser.parse_args()
    
    # Validate arguments
    if not args.learning_report and not args.input and not args.text:
        parser.error("Either --input, --text, or --learning-report must be specified")
    
    if args.learning_report and (args.input or args.text):
        parser.error("Cannot use --learning-report with --input or --text")
    
    # Show learning report if requested
    if args.learning_report:
        try:
            # Import using the same path setup as other imports
            from db import FeedbackDB
            db = FeedbackDB()
            report = db.get_learning_report()
            print(report)
            return 0
        except Exception as e:
            print(f"Error generating learning report: {e}")
            return 1
    
    # Setup logging
    setup_logging(args.verbose)
    logger = logging.getLogger(__name__)
    
    if args.quiet:
        logger.setLevel(logging.ERROR)
    
    try:
        # Read input
        if args.input:
            input_path = Path(args.input)
            if not input_path.exists():
                logger.error(f"Input file not found: {args.input}")
                sys.exit(1)
            
            with open(input_path, 'r', encoding='utf-8') as f:
                text = f.read()
        else:
            text = args.text
        
        # Setup pipeline configuration
        config = {
            "model": {
                "model_name": args.model_name,
                "batch_size": args.batch_size,
                "max_length": args.max_length
            },
            "validator": {
                "similarity_threshold": args.similarity_threshold
            },
            "db": {
                "db_path": "proofreader.db"
            }
        }
        
        if args.no_feedback:
            config["db"]["enabled"] = False
        
        # Initialize pipeline
        pipeline = ProofreaderPipeline(config=config)
        
        if not args.quiet:
            print(f"Processing text with model: {args.model_name}")
            print(f"Similarity threshold: {args.similarity_threshold}")
        
        # Process text with progress bar
        result = pipeline.run_text(text, show_progress=not args.quiet)
        
        # Interactive review if requested
        if args.interactive_review:
            result = interactive_review(pipeline, result, enable_feedback=not args.no_feedback)
        
        # Output corrected text
        if args.export:
            output_path = Path(args.export)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(result["corrected"])
            
            if not args.quiet:
                print(f"Corrected text saved to: {args.export}")
        else:
            print("\n" + "="*50)
            print("CORRECTED TEXT:")
            print("="*50)
            print(result["corrected"])
        
        # Output detailed results
        if args.export_json:
            json_path = Path(args.export_json)
            json_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump(result, f, indent=2, ensure_ascii=False)
            
            if not args.quiet:
                print(f"Detailed results saved to: {args.export_json}")
        
        # Show statistics
        if args.stats:
            print("\n" + "="*50)
            print("PROCESSING STATISTICS:")
            print("="*50)
            print(f"Total sentences: {result['total_sentences']}")
            print(f"Needs review: {result['needs_review_count']}")
            print(f"Auto-applied: {result['total_sentences'] - result['needs_review_count']}")
            
            if result['sentences']:
                similarities = [s['similarity'] for s in result['sentences'] if s['similarity'] is not None]
                if similarities:
                    avg_similarity = sum(similarities) / len(similarities)
                    print(f"Average similarity: {avg_similarity:.3f}")
        
        # Clean up
        pipeline.close()
        
        if not args.quiet:
            print("\nProcessing completed successfully!")
            
    except KeyboardInterrupt:
        print("\nProcessing interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Error during processing: {e}")
        if args.verbose >= 2:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()