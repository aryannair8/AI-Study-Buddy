# AI Study Buddy

A Streamlit web app that acts as a 24/7 programming tutor for students. Ask a coding question, pick a language and difficulty level, and get a structured answer: **Approach**, **Code**, and a **Step-by-step Walkthrough** with time and space complexity.

## Features
- Live answers from Llama 3.3 70B through the [Groq API](https://console.groq.com) (free key).
- Built-in **demo mode** (no key needed) covering Fibonacci, sorting (merge, bubble, quick), binary search, linked lists, BFS/DFS, cycle detection, LCS, two-sum, stacks, primes and palindromes.
- Questions outside the demo topics get a clear message instead of a wrong answer.
- If a key is set and the API fails, you see the error rather than a silent fallback.
- The system prompt keeps the tutor on programming topics and asks for clarification on vague questions.

## Run it
```bash
pip install -r requirements.txt
streamlit run app.py
```
On Windows you can double-click `run.bat`. The app opens at http://localhost:8501.

### API key
Paste a Groq key (`gsk_...`) into the app, or set it beforehand:
```bash
set GROQ_API_KEY=gsk_your_key      # Windows cmd
export GROQ_API_KEY=gsk_your_key   # macOS / Linux
```
Never commit your key. `.env` and `.streamlit/secrets.toml` are git-ignored.

## Tests
```bash
python test_app.py
```
Headless smoke tests for demo-mode routing.

## Tech
Python, Streamlit, Requests, Groq (Llama 3.3 70B).
