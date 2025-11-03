"""
Grammar model inference wrapper for the AI Book Proofreading System.
Handles batched inference using T5/GECToR models with GPU acceleration.
"""
import logging
import platform
from typing import List, Dict, Any
import torch
from transformers import T5ForConditionalGeneration, T5Tokenizer

logger = logging.getLogger(__name__)


class GrammarModel:
    """Wrapper for grammar correction models with GPU acceleration."""
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        Initialize the grammar model.
        
        Args:
            config: Configuration dict with model parameters
        """
        self.config = config or {}
        self.model_name = self.config.get("model_name", "prithivida/grammar_error_correcter_v1")
        self.batch_size = self.config.get("batch_size", 4)
        self.max_length = self.config.get("max_length", 512)
        self.use_gpu = self.config.get("use_gpu", True)
        self.use_mps = self.config.get("use_mps", True)  # Apple Silicon MPS support
        
        # Model state
        self.tokenizer = None
        self.model = None
        self.device = self._detect_best_device()
        
        logger.info(f"Initializing GrammarModel with {self.model_name} on {self.device}")
        
    def load_model(self) -> None:
        """Load the model and tokenizer."""
        if self.tokenizer is None:
            logger.info(f"Loading tokenizer for {self.model_name}")
            self.tokenizer = T5Tokenizer.from_pretrained(self.model_name)
            
        if self.model is None:
            logger.info(f"Loading model for {self.model_name}")
            self.model = T5ForConditionalGeneration.from_pretrained(self.model_name)
            self.model.to(self.device)
            self.model.eval()
            
        logger.info(f"Model loaded successfully on {self.device}")
    
    def _detect_best_device(self) -> str:
        """Detect the best available device (GPU/MPS/CPU)."""
        if not self.use_gpu:
            return "cpu"
        
        # Check for CUDA first (NVIDIA GPUs)
        if torch.cuda.is_available():
            logger.info(f"CUDA available: {torch.cuda.get_device_name()}")
            return "cuda"
        
        # Check for Apple Silicon MPS (Mac M1/M2)
        if self.use_mps and platform.processor() == 'arm' and hasattr(torch.backends, 'mps'):
            try:
                if torch.backends.mps.is_available():
                    logger.info("Apple Silicon MPS (Metal Performance Shaders) available")
                    return "mps"
            except Exception as e:
                logger.warning(f"MPS not available: {e}")
        
        logger.info("Using CPU")
        return "cpu"
    
    def get_memory_info(self) -> Dict[str, Any]:
        """Get memory usage information for the current device."""
        if self.device == "cuda":
            return {
                "allocated": torch.cuda.memory_allocated() / 1024**3,  # GB
                "reserved": torch.cuda.memory_reserved() / 1024**3,   # GB
                "max_allocated": torch.cuda.max_memory_allocated() / 1024**3  # GB
            }
        elif self.device == "mps":
            # MPS doesn't have detailed memory info like CUDA
            return {"device": "mps", "status": "Apple Silicon GPU (MPS)"}
        else:
            return {"device": "cpu", "status": "CPU processing"}
    
    def optimize_batch_size(self) -> int:
        """Optimize batch size based on available memory and device."""
        memory_info = self.get_memory_info()
        
        if self.device == "cuda":
            # For NVIDIA GPUs, optimize based on memory
            allocated = memory_info.get("allocated", 0)
            if allocated > 8:  # 8GB+ available
                return min(self.batch_size * 2, 16)
            elif allocated > 4:  # 4GB+ available
                return self.batch_size
            else:  # Limited memory
                return max(1, self.batch_size // 2)
        elif self.device == "mps":
            # For Apple Silicon MPS, use moderate batch sizes
            return min(self.batch_size * 2, 12)
        else:
            # For CPU, use smaller batches
            return max(1, self.batch_size // 2)
    
    def correct(self, text: str) -> str:
        """
        Correct grammar for a single sentence.
        
        Args:
            text: Input text to correct
            
        Returns:
            Corrected text
        """
        if not text.strip():
            return text
            
        try:
            if self.tokenizer is None or self.model is None:
                self.load_model()
            
            # Prepare input text
            input_text = "gec: " + text.strip()
            
            # Tokenize
            inputs = self.tokenizer.encode(
                input_text,
                return_tensors="pt",
                max_length=self.max_length,
                truncation=True
            )
            inputs = inputs.to(self.device)
            
            # Generate correction
            with torch.no_grad():
                outputs = self.model.generate(
                    inputs,
                    max_length=self.max_length,
                    num_beams=4,
                    early_stopping=True,
                    do_sample=False
                )
            
            # Decode result
            corrected = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
            
            # Remove the "gec: " prefix if present
            if corrected.startswith("gec: "):
                corrected = corrected[5:]
                
            logger.debug(f"Corrected: '{text}' -> '{corrected}'")
            return corrected.strip()
            
        except Exception as e:
            logger.error(f"Error correcting text '{text[:50]}...': {e}")
            # Return original text on error
            return text
    
    def correct_batch(self, texts: List[str]) -> List[str]:
        """
        Correct grammar for a batch of texts.
        
        Args:
            texts: List of input texts to correct
            
        Returns:
            List of corrected texts
        """
        if not texts:
            return []
            
        try:
            if self.tokenizer is None or self.model is None:
                self.load_model()
            
            results = []
            
            # Process in batches
            for i in range(0, len(texts), self.batch_size):
                batch = texts[i:i + self.batch_size]
                
                # Prepare batch inputs
                batch_inputs = []
                for text in batch:
                    if text.strip():
                        input_text = "gec: " + text.strip()
                        batch_inputs.append(input_text)
                    else:
                        batch_inputs.append("")
                
                # Tokenize batch
                inputs = self.tokenizer.batch_encode_plus(
                    batch_inputs,
                    return_tensors="pt",
                    max_length=self.max_length,
                    truncation=True,
                    padding=True
                )
                inputs = inputs.to(self.device)
                
                # Generate corrections
                with torch.no_grad():
                    outputs = self.model.generate(
                        inputs,
                        max_length=self.max_length,
                        num_beams=4,
                        early_stopping=True,
                        do_sample=False
                    )
                
                # Decode results
                for j, output in enumerate(outputs):
                    corrected = self.tokenizer.decode(output, skip_special_tokens=True)
                    
                    # Remove "gec: " prefix if present
                    if corrected.startswith("gec: "):
                        corrected = corrected[5:]
                        
                    results.append(corrected.strip())
            
            logger.debug(f"Batch corrected {len(texts)} texts")
            return results
            
        except Exception as e:
            logger.error(f"Error in batch correction: {e}")
            # Return original texts on error
            return texts
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the loaded model."""
        return {
            "model_name": self.model_name,
            "device": self.device,
            "batch_size": self.batch_size,
            "max_length": self.max_length,
            "vocab_size": self.tokenizer.vocab_size if self.tokenizer else None,
            "model_loaded": self.model is not None,
            "memory_info": self.get_memory_info(),
            "optimized_batch_size": self.optimize_batch_size()
        }
    
    def cleanup(self):
        """Clean up model resources."""
        if self.model is not None:
            del self.model
        if self.tokenizer is not None:
            del self.tokenizer
        
        # Clear GPU cache based on device
        if self.device == "cuda" and torch.cuda.is_available():
            torch.cuda.empty_cache()
        elif self.device == "mps":
            torch.mps.empty_cache()
        
        logger.info("Model resources cleaned up")