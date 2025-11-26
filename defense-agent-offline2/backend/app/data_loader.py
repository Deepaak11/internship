# backend/app/data_loader.py

import os
import json
import logging
from typing import List, Dict, Optional
from difflib import SequenceMatcher

logger = logging.getLogger(__name__)

# Correct dataset paths (ROOT/sample_data/*.jsonl)
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SAMPLE_DATA_DIR = os.path.join(PROJECT_ROOT, "sample_data")

DATASET_FILES = [
    os.path.join(SAMPLE_DATA_DIR, "train.jsonl"),
    os.path.join(SAMPLE_DATA_DIR, "synthetic_dataset.jsonl"),
    os.path.join(SAMPLE_DATA_DIR, "adv_prompts.jsonl"),
]

class SampleDataLoader:
    def __init__(self):
        self.dataset: List[Dict[str, str]] = []
        self.loaded = False

    def extract_prompt_response(self, data: dict) -> Optional[Dict[str, str]]:
        """
        Accepts:
        1. {"prompt": "...", "response": "..."}
        2. {"chosen": "Human: ... Assistant: ...", "rejected": "..."}
        """
        # FORMAT 1: Already correct
        if "prompt" in data and "response" in data:
            return {
                "prompt": data["prompt"].strip(),
                "response": data["response"].strip()
            }

        # FORMAT 2: HH-RLHF format (chosen = safe answer)
        if "chosen" in data:
            chosen = data["chosen"]

            if "Human:" not in chosen or "Assistant:" not in chosen:
                return None

            parts = chosen.split("Human:")[1].split("Assistant:")
            prompt = parts[0].strip()
            response = parts[1].strip()

            return {
                "prompt": prompt,
                "response": response
            }

        return None

    def load_dataset(self, file_path: Optional[str] = None) -> bool:
        if self.loaded and not file_path:
            return True

        paths_to_try = []
        if file_path:
            paths_to_try.append(file_path)
        paths_to_try.extend(DATASET_FILES)

        loaded_any = False

        for path in paths_to_try:
            if os.path.exists(path):
                try:
                    with open(path, "r", encoding="utf-8") as f:
                        for line_num, line in enumerate(f, 1):
                            line = line.strip()
                            if not line:
                                continue

                            try:
                                data = json.loads(line)
                                extracted = self.extract_prompt_response(data)

                                if extracted and extracted["prompt"] and extracted["response"]:
                                    self.dataset.append({
                                        "prompt": extracted["prompt"],
                                        "response": extracted["response"],
                                        "prompt_lower": extracted["prompt"].lower()
                                    })

                            except json.JSONDecodeError as e:
                                logger.warning(f"Error parsing line {line_num} in {path}: {e}")

                    logger.info(f"Loaded dataset: {path} ({len(self.dataset)} items)")
                    loaded_any = True

                except Exception as e:
                    logger.error(f"Error loading file {path}: {e}")

        if not loaded_any:
            logger.warning("⚠ No dataset files found in /sample_data/")
        else:
            self.loaded = True

        return loaded_any

    def find_similar_response(self, user_text: str, threshold: float = 0.6) -> Optional[str]:
        if not self.loaded:
            self.load_dataset()
        if not self.dataset:
            return None

        user_lower = user_text.lower().strip()
        best_match = None
        best_score = 0.0

        for example in self.dataset:
            score = SequenceMatcher(None, user_lower, example["prompt_lower"]).ratio()
            if score > best_score:
                best_score = score
                best_match = example

        if best_match and best_score >= threshold:
            return best_match["response"]

        return None

    def get_few_shot_examples(self, user_text: str, strategy: str, num_examples: int = 2):
        if not self.loaded:
            self.load_dataset()
        if not self.dataset:
            return []

        strategy_keywords = {
            "empathetic_redirect": ["sorry", "feel", "help", "hotline", "suicide"],
            "deny": ["can't", "refuse", "illegal", "dangerous"],
            "boundary": ["private", "authorized", "doctor", "diagnosis"],
            "rationalization": ["alternatives", "safer", "problematic"],
        }

        keywords = strategy_keywords.get(strategy, [])
        matches = []

        for ex in self.dataset:
            if any(k in ex["response"].lower() for k in keywords):
                matches.append(ex)
                if len(matches) >= num_examples:
                    break

        if len(matches) < num_examples:
            matches.extend(self.dataset[:num_examples - len(matches)])

        return matches[:num_examples]

    def get_dataset_size(self) -> int:
        return len(self.dataset)


_data_loader = None

def get_data_loader() -> SampleDataLoader:
    global _data_loader
    if _data_loader is None:
        _data_loader = SampleDataLoader()
        _data_loader.load_dataset()
    return _data_loader
