# backend/app/sft_train.py
"""
SFT training script using Hugging Face Trainer.
This script fine-tunes a causal LM on JSONL dataset of "prompt" and "response".
Be careful: training large models requires GPU + disk space.
"""
import os
from datasets import load_dataset
from transformers import AutoTokenizer, AutoModelForCausalLM, DataCollatorForLanguageModeling, TrainingArguments, Trainer
import torch

MODEL_NAME = os.getenv("HF_MODEL", "gpt2")  # use a small model for local experiments
DATA_PATH = os.getenv("SFT_DATA", os.path.join(os.path.dirname(__file__), "..", "sample_data", "synthetic_dataset.jsonl"))
OUT_DIR = os.getenv("SFT_OUT", "./sft_model")

def load_and_prepare():
    ds = load_dataset("json", data_files=DATA_PATH)
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    if tokenizer.pad_token is None:
        tokenizer.add_special_tokens({'pad_token': '[PAD]'})
    def preprocess(examples):
        texts = [p + "\n" + r for p, r in zip(examples['prompt'], examples['response'])]
        return tokenizer(texts, truncation=True, padding="max_length", max_length=512)
    tokenized = ds["train"].map(preprocess, batched=True, remove_columns=ds["train"].column_names)
    return tokenized, tokenizer

def main():
    tokenized, tokenizer = load_and_prepare()
    model = AutoModelForCausalLM.from_pretrained(MODEL_NAME)
    model.resize_token_embeddings(len(tokenizer))
    data_collator = DataCollatorForLanguageModeling(tokenizer=tokenizer, mlm=False)
    args = TrainingArguments(
        output_dir=OUT_DIR,
        per_device_train_batch_size=2,
        num_train_epochs=1,
        logging_steps=10,
        save_total_limit=2,
        fp16=torch.cuda.is_available()
    )
    trainer = Trainer(model=model, args=args, train_dataset=tokenized, data_collator=data_collator)
    trainer.train()
    trainer.save_model(OUT_DIR)
    print("SFT training complete. Model saved to", OUT_DIR)

if __name__ == "__main__":
    main()
