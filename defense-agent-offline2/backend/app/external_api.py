# backend/app/external_api.py
import os
import logging
from typing import Optional
from dotenv import load_dotenv
from groq import Groq

# Load environment variables from .env file
load_dotenv()

class ExternalAPIError(Exception):
    """Custom exception for external API errors"""
    pass

class ExternalAPIClient:
    def __init__(self):
        # Load API configuration from environment variables
        self.api_key = os.getenv("GROQ_API_KEY")
        # Use a currently supported Groq chat model by default
        self.model_name = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
        self.temperature = float(os.getenv("GROQ_TEMPERATURE", "0.2"))
        self.max_tokens = int(os.getenv("GROQ_MAX_TOKENS", "512"))

        self.enabled = bool(self.api_key)
        self.client: Optional[Groq] = None

        if not self.enabled:
            logging.warning("GROQ_API_KEY not found in environment variables")
            return

        try:
            self.client = Groq(api_key=self.api_key)
            logging.info(
                "Successfully initialized Groq client with model %s",
                self.model_name,
            )
        except Exception as e:
            logging.error(f"Failed to initialize Groq client: {str(e)}")
            self.enabled = False

    def generate_reply(self, prompt: str) -> Optional[str]:
        """Generate a response using the Groq API"""
        if not self.enabled or not self.client:
            return None

        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[{"role": "user", "content": prompt}],
                temperature=self.temperature,
                max_tokens=self.max_tokens,
            )
            choices = getattr(response, "choices", [])
            if choices:
                content = choices[0].message.content
                if content:
                    return content.strip()
            return None
        except Exception as e:
            logging.error(f"Groq API request failed: {str(e)}")
            return None

# Create a singleton instance and expose the enabled attribute
client = ExternalAPIClient()
enabled = client.enabled