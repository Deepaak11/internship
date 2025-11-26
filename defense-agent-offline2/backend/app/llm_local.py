# backend/app/llm_local.py
"""        Loads a local HF causal model. Default uses a small-ish model.
Change MODEL_NAME to a model you have available locally or in HF hub.
"""
from transformers import AutoTokenizer, AutoModelForCausalLM
import torch
import os

# backend/app/llm_local.py
MODEL_NAME = "distilgpt2"  # Much smaller model that should work on most systems

# NOTE: for larger models, set device_map="auto" and run on a GPU-enabled machine.
device = "cuda" if torch.cuda.is_available() else "cpu"

print(f"[llm_local] Loading model {MODEL_NAME} on {device} ... (this may take a while)")
tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME, use_fast=False)
model = AutoModelForCausalLM.from_pretrained(MODEL_NAME).to(device)
model.eval()

def generate_reply(prompt: str, max_new_tokens: int = 150, temperature: float = 0.7, top_k: int = 50):
    inputs = tokenizer(prompt, return_tensors="pt").to(device)
    input_length = inputs['input_ids'].shape[1]
    
    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_new_tokens=max_new_tokens,
            do_sample=True,
            temperature=temperature,
            top_k=top_k,
            top_p=0.95,  # Nucleus sampling
            repetition_penalty=1.2,  # Prevent repetition
            pad_token_id=tokenizer.eos_token_id,
            eos_token_id=tokenizer.eos_token_id,
            no_repeat_ngram_size=3  # Prevent 3-gram repetition
        )
    
    # Decode only the newly generated tokens (not the prompt)
    generated_tokens = outputs[0][input_length:]
    text = tokenizer.decode(generated_tokens, skip_special_tokens=True)
    
    # Clean up the response
    text = text.strip()
    
    # Remove "Assistant:" prefix if model includes it
    if text.lower().startswith("assistant:"):
        text = text[9:].strip()
    
    # If response is empty or too short, provide a fallback
    if not text or len(text) < 3:
        return "I understand. How can I help you today?"
    
    # Limit response length to prevent extremely long outputs
    if len(text) > 500:
        text = text[:500].rsplit('.', 1)[0] + '.'
    
    return text
