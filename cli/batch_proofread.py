#!/usr/bin/env python3
"""
Batch processing CLI tool for the AI Book Proofreading System.
Process multiple files simultaneously with progress tracking and summary reporting.
"""
import argparse
import json
import logging
import sys
import time
import platform
from pathlib import Path
from typing import List, Dict, Any, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
import torch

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
from db import FeedbackDB


class BatchProcessor:
    """Handles batch processing of multiple files."""
    
    def __init__(self, config: Dict[str, Any] = None):
        """Initialize batch processor."""
        self.config = config or {}
        self.results = []
        self.lock = threading.Lock()
        self.db = FeedbackDB(config=self.config.get('db', {}))
        
    def process_file(self, file_path: Path, output_dir: Optional[Path] = None, 
                    config_override: Dict[str, Any] = None) -> Dict[str, Any]:
        """Process a single file."""
        try:
            # Read input file
            with open(file_path, 'r', encoding='utf-8') as f:
                text = f.read()
            
            # Setup pipeline configuration
            pipeline_config = self.config.copy()
            if config_override:
                pipeline_config.update(config_override)
            
            pipeline = ProofreaderPipeline(config=pipeline_config)
            
            # Process text
            result = pipeline.run_text(text, show_progress=False)
            
            # Save corrected text if output directory specified
            output_path = None
            if output_dir:
                output_dir.mkdir(parents=True, exist_ok=True)
                output_path = output_dir / f"{file_path.stem}_corrected{file_path.suffix}"
                
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write(result['corrected'])
            
            # Save detailed results
            json_path = None
            if output_dir:
                json_path = output_dir / f"{file_path.stem}_results.json"
                with open(json_path, 'w', encoding='utf-8') as f:
                    json.dump(result, f, indent=2, ensure_ascii=False)
            
            pipeline.close()
            
            return {
                'file_path': str(file_path),
                'success': True,
                'output_file': str(output_path) if output_path else None,
                'results_file': str(json_path) if json_path else None,
                'processing_time': result.get('processing_time', 0),
                'total_sentences': result.get('total_sentences', 0),
                'needs_review_count': result.get('needs_review_count', 0),
                'auto_applied': result.get('total_sentences', 0) - result.get('needs_review_count', 0),
                'avg_similarity': result.get('avg_similarity', 0.0),
                'error': None
            }
            
        except Exception as e:
            return {
                'file_path': str(file_path),
                'success': False,
                'output_file': None,
                'results_file': None,
                'processing_time': 0,
                'total_sentences': 0,
                'needs_review_count': 0,
                'auto_applied': 0,
                'avg_similarity': 0.0,
                'error': str(e)
            }
    
    def estimate_processing_time(self, files: List[Path], max_workers: int = 4) -> Dict[str, Any]:
        """Estimate processing time for the batch."""
        if not files:
            return {"estimated_time": 0, "avg_time_per_file": 0}
        
        # Quick size estimation
        total_size = sum(f.stat().st_size for f in files if f.exists())
        
        # Estimate based on file size and count
        # Based on observed performance: ~40-50 seconds per file in sequential mode
        base_time_per_file = 45  # seconds
        size_factor = min(total_size / (1024 * 1024), 10)  # Cap at 10MB
        
        estimated_time_per_file = base_time_per_file * (1 + size_factor * 0.1)
        
        if max_workers > 1:
            # Parallel processing - estimate based on worker count
            estimated_time = estimated_time_per_file * len(files) / max_workers
        else:
            estimated_time = estimated_time_per_file * len(files)
        
        return {
            "estimated_time": estimated_time,
            "avg_time_per_file": estimated_time_per_file,
            "total_files": len(files),
            "total_size_mb": total_size / (1024 * 1024)
        }
    
    def process_batch(self, input_patterns: List[str], output_dir: Optional[Path] = None,
                     max_workers: int = 4, config_override: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """Process multiple files in batch."""
        # Find all files matching patterns
        files = []
        for pattern in input_patterns:
            path = Path(pattern)
            if path.is_file():
                files.append(path)
            elif path.is_dir():
                files.extend(path.rglob("*.txt"))
                files.extend(path.rglob("*.md"))
                files.extend(path.rglob("*.rst"))
            else:
                # Handle glob patterns
                import glob
                matching_files = glob.glob(pattern)
                files.extend(Path(f) for f in matching_files if Path(f).is_file())
        
        if not files:
            print(f"No files found matching patterns: {input_patterns}")
            return []
        
        # Estimate processing time before starting
        estimation = self.estimate_processing_time(files, max_workers)
        
        print(f"Found {len(files)} files to process")
        print(f"Total size: {estimation['total_size_mb']:.1f} MB")
        print(f"Estimated time: {estimation['estimated_time']/60:.1f} minutes ({estimation['estimated_time']:.0f} seconds)")
        print(f"Parallel workers: {max_workers}")
        print("Starting batch processing...")
        print()
        
        # Process files
        results = []
        start_time = time.time()
        
        if max_workers == 1:
            # Sequential processing with file-level progress
            total_files = len(files)
            pbar = tqdm(total=total_files, desc="Processing files", unit="file")
            
            for i, file_path in enumerate(files):
                result = self.process_file(file_path, output_dir, config_override)
                with self.lock:
                    results.append(result)
                pbar.update(1)
                pbar.set_description(f"Processing files ({i+1}/{total_files} - {((i+1)/total_files*100):.1f}%)")
            
            pbar.close()
        else:
            # Parallel processing with file-level progress
            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                # Submit all tasks and track progress by completed futures
                total_files = len(files)
                pbar = tqdm(total=total_files, desc="Processing files", unit="file")
                
                for future in as_completed(executor.submit(self.process_file, file_path, output_dir, config_override) for file_path in files):
                    try:
                        result = future.result()
                        with self.lock:
                            results.append(result)
                    except Exception as e:
                        results.append({
                            'file_path': 'unknown',
                            'success': False,
                            'error': f"Processing failed: {str(e)}"
                        })
                    finally:
                        pbar.update(1)
                        current = pbar.n
                        pbar.set_description(f"Processing files ({current}/{total_files} - {(current/total_files*100):.1f}%)")
                
                pbar.close()
        
        total_time = time.time() - start_time
        
        # Add summary statistics
        self.results = results
        self._print_batch_summary(total_time, estimation)
        
        return results
    
    def _print_batch_summary(self, total_time: float, estimation: Dict[str, Any] = None):
        """Print batch processing summary."""
        total_files = len(self.results)
        successful = sum(1 for r in self.results if r['success'])
        failed = total_files - successful
        
        total_sentences = sum(r['total_sentences'] for r in self.results if r['success'])
        total_review = sum(r['needs_review_count'] for r in self.results if r['success'])
        total_auto = sum(r['auto_applied'] for r in self.results if r['success'])
        total_processing_time = sum(r['processing_time'] for r in self.results if r['success'])
        
        print("\n" + "="*80)
        print("📊 BATCH PROCESSING SUMMARY")
        print("="*80)
        
        # Timing comparison if estimation provided
        if estimation:
            estimated_time = estimation['estimated_time']
            print(f"⏱️  TIME ESTIMATION:")
            print(f"   Estimated: {estimated_time/60:.1f} minutes ({estimated_time:.0f} seconds)")
            print(f"   Actual:    {total_time/60:.1f} minutes ({total_time:.0f} seconds)")
            if estimated_time > 0:
                accuracy = abs(total_time - estimated_time) / estimated_time * 100
                print(f"   Accuracy:  {accuracy:.1f}% difference")
        
        print(f"\n📁 FILES PROCESSED:")
        print(f"   Total files: {total_files}")
        print(f"   Successful: {successful}")
        print(f"   Failed: {failed}")
        print(f"   Success rate: {(successful/total_files*100):.1f}%")
        
        print(f"\n⚡ PERFORMANCE:")
        print(f"   Total sentences processed: {total_sentences}")
        print(f"   Auto-applied corrections: {total_auto}")
        print(f"   Requiring review: {total_review}")
        if total_processing_time > 0:
            print(f"   Average processing rate: {(total_sentences/total_processing_time):.1f} sentences/sec")
        
        if failed > 0:
            print(f"\n❌ FAILED FILES:")
            for result in self.results:
                if not result['success']:
                    print(f"   - {result['file_path']}: {result['error']}")
        
        print("\n" + "="*80)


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


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="AI Book Proofreading System - Batch processing for multiple files"
    )
    
    # Input patterns
    parser.add_argument(
        "files",
        nargs="+",
        help="File patterns, directories, or specific files to process"
    )
    
    # Output options
    parser.add_argument(
        "--output-dir", "-o",
        type=Path,
        help="Directory for output files (one file per input)"
    )
    
    parser.add_argument(
        "--summary-file", "-j",
        type=Path,
        help="Save batch summary to JSON file"
    )
    
    # Processing options
    parser.add_argument(
        "--workers", "-w",
        type=int,
        default=4,
        help="Number of parallel workers (default: 4)"
    )
    
    parser.add_argument(
        "--sequential", "-s",
        action="store_true",
        help="Process files sequentially (no parallelism)"
    )
    
    # GPU and Performance options
    parser.add_argument(
        "--enable-gpu",
        action="store_true",
        default=True,
        help="Enable GPU acceleration (default: enabled)"
    )
    
    parser.add_argument(
        "--disable-gpu",
        action="store_true",
        help="Disable GPU acceleration and use CPU only"
    )
    
    parser.add_argument(
        "--enable-mps",
        action="store_true",
        default=True,
        help="Enable Apple Silicon Metal Performance Shaders (MPS) (default: enabled on Apple Silicon)"
    )
    
    parser.add_argument(
        "--disable-mps",
        action="store_true",
        help="Disable MPS acceleration on Apple Silicon"
    )
    
    # Configuration options
    parser.add_argument(
        "--model-name",
        default="prithivida/grammar_error_correcter_v1",
        help="Grammar correction model name"
    )
    
    parser.add_argument(
        "--similarity-threshold",
        type=float,
        default=0.85,
        help="Semantic similarity threshold (0.0-1.0)"
    )
    
    parser.add_argument(
        "--batch-size",
        type=int,
        default=4,
        help="Batch size for model inference (automatically optimized for GPU)"
    )
    
    parser.add_argument(
        "--no-feedback",
        action="store_true",
        help="Disable logging feedback to database"
    )
    
    # Logging options
    parser.add_argument(
        "--verbose", "-v",
        action="count",
        default=0,
        help="Increase verbosity (can be used multiple times)"
    )
    
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress progress output"
    )
    
    # Performance monitoring
    parser.add_argument(
        "--show-device-info",
        action="store_true",
        help="Show GPU/CPU device information and memory usage"
    )
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging(args.verbose)
    
    if args.quiet:
        logging.getLogger().setLevel(logging.ERROR)
    
    # Determine worker count and GPU settings
    max_workers = 1 if args.sequential else args.workers
    use_gpu = not args.disable_gpu and args.enable_gpu
    use_mps = not args.disable_mps and args.enable_mps
    
    # Show device information if requested
    if args.show_device_info:
        print("🔧 DEVICE INFORMATION")
        print("="*50)
        
        # Check for CUDA
        if torch.cuda.is_available():
            print(f"🚀 NVIDIA GPU: {torch.cuda.get_device_name()}")
            print(f"   CUDA Version: {torch.version.cuda}")
            print(f"   Memory: {torch.cuda.get_device_properties(0).total_memory / 1024**3:.1f} GB")
        else:
            print("💻 NVIDIA GPU: Not available")
        
        # Check for MPS (Apple Silicon)
        if platform.processor() == 'arm' and hasattr(torch.backends, 'mps'):
            try:
                if torch.backends.mps.is_available():
                    print(f"🍎 Apple Silicon GPU (MPS): Available")
                    print(f"   Processor: {platform.processor()}")
                else:
                    print("🍎 Apple Silicon GPU (MPS): Not available")
            except:
                print("🍎 Apple Silicon GPU (MPS): Not available")
        else:
            print("🍎 Apple Silicon GPU (MPS): Not available on this system")
        
        print(f"💻 CPU: {platform.machine()}")
        print(f"🖥️  System: {platform.system()} {platform.release()}")
        print("="*50)
    
    try:
        # Setup configuration
        config = {
            "model": {
                "model_name": args.model_name,
                "batch_size": args.batch_size,
                "max_length": 512,
                "use_gpu": use_gpu,
                "use_mps": use_mps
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
        
        # Initialize batch processor
        batch_processor = BatchProcessor(config=config)
        
        if not args.quiet:
            print(f"Processing {len(args.files)} file patterns with model: {args.model_name}")
            print(f"Similarity threshold: {args.similarity_threshold}")
            print(f"Parallel workers: {max_workers}")
            print(f"GPU acceleration: {'Enabled' if use_gpu else 'Disabled'}")
            if use_mps:
                print(f"MPS acceleration: {'Enabled' if use_mps else 'Disabled'}")
            print()
        
        # Process files
        results = batch_processor.process_batch(
            input_patterns=args.files,
            output_dir=args.output_dir,
            max_workers=max_workers,
            config_override=config
        )
        
        # Save summary if requested
        if args.summary_file:
            args.summary_file.parent.mkdir(parents=True, exist_ok=True)
            
            summary = {
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                "configuration": config,
                "device_info": {
                    "cuda_available": torch.cuda.is_available(),
                    "mps_available": getattr(torch.backends, 'mps', {}).get('is_available', lambda: False)(),
                    "processor": platform.processor()
                },
                "results": results,
                "statistics": {
                    "total_files": len(results),
                    "successful": sum(1 for r in results if r['success']),
                    "failed": sum(1 for r in results if not r['success']),
                    "total_sentences": sum(r['total_sentences'] for r in results if r['success']),
                    "total_auto_applied": sum(r['auto_applied'] for r in results if r['success']),
                    "total_needs_review": sum(r['needs_review_count'] for r in results if r['success'])
                }
            }
            
            with open(args.summary_file, 'w', encoding='utf-8') as f:
                json.dump(summary, f, indent=2, ensure_ascii=False)
            
            if not args.quiet:
                print(f"\nSummary saved to: {args.summary_file}")
        
        # Return success if all files processed successfully
        failed_count = sum(1 for r in results if not r['success'])
        return 0 if failed_count == 0 else 1
        
    except KeyboardInterrupt:
        print("\nBatch processing interrupted by user")
        return 1
    except Exception as e:
        logging.error(f"Batch processing failed: {e}")
        if args.verbose >= 2:
            import traceback
            traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())