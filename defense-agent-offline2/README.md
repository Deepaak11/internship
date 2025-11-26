# Defense Agent — AI Safety Chatbot

A secure AI chatbot with multiple response generation strategies and safety mechanisms.

## Features
- **Multiple Backend Options**:
  - Local Hugging Face LLM (offline, no API keys required)
  - Google Gemini API (for higher quality responses)
  - Sample data fallback
- **Safety Features**:
  - Harmful content detection
  - Response validation
  - Multiple defense strategies
- **Web Interface**:
  - Clean, responsive chat UI
  - Real-time interaction
  - Conversation history

## Quick Start

### Prerequisites
- Python 3.10+
- Git

### Installation

1. **Clone the repository**
   ```bash
   git clone [your-repo-url]
   cd defense-agent-offline1
   ```

2. **Create and activate virtual environment**
   ```bash
   # Windows
   python -m venv .venv
   .venv\Scripts\activate
   
   # Linux/Mac
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r backend/requirements.txt
   ```

4. **Configure environment**
   Copy the example environment file and update it with your configuration:
   ```bash
   copy .env.example .env
   ```
   
   For Groq API, add your API key to `.env`:
   ```
   GROQ_API_KEY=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
   ```

### Running the Application

#### Option 1: Local LLM (Offline)
```bash
# Start the backend
python run.py
```

#### Option 2: Using Groq API
1. Set your Groq API key in `.env`
2. Start the application:
   ```bash
   python run.py
   ```

#### Access the Web Interface
Open your browser and navigate to:
```
http://localhost:8000
```

### Troubleshooting
- **Port already in use**: If you see a port conflict, you can change the port in `run.py`
- **Groq API errors**: Verify your API key and ensure you have internet connectivity
- **Missing dependencies**: Run `pip install -r backend/requirements.txt`

## Advanced Configuration

### Environment Variables
- `GROQ_API_KEY`: Your Groq API key
- `GROQ_MODEL`: Model to use (default: gemma2-9b-it)
- `GROQ_TEMPERATURE`: Controls randomness (0.0 to 1.0)
- `GROQ_MAX_TOKENS`: Maximum tokens in response
- `USE_SAMPLE_DATA`: Fallback to sample data (true/false)
- `SIMILARITY_THRESHOLD`: Threshold for sample data matching (0.0 to 1.0)

### Development
- To modify the frontend, edit files in the `frontend` directory
- Backend API routes are in `backend/app/api.py`
- LLM integration is in `backend/app/llm_local.py` and `backend/app/external_api.py`

## Notes
- For production use, replace the reward_models stubs with actual implementations
- SFT and RL scripts require GPU resources for training
- This is a research prototype - not for production medical or emergency use

## License
[Your License Here]
