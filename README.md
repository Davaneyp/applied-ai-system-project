# PawPal AI

An applied AI system that extends PawPal+. A pet owner describes their pets and their day in plain language, and the system builds a prioritized daily care plan that fits the time they have, flags conflicts and risks, and explains its reasoning.

## Architecture

The architecture diagram's source is [diagrams/architecture.mmd](diagrams/architecture.mmd). The rendered image goes in [assets/](assets/).

## Project structure

```
applied-ai-system-project/
├── app.py                 # Streamlit entry point (UI)
├── assets/                # Architecture images and screenshots
├── data/
│   └── knowledge_base/    # Pet care reference documents for retrieval
├── diagrams/
│   └── architecture.mmd   # Mermaid source for the system architecture
├── docs/                  # Reflection, model card, and other write-ups
├── src/
│   ├── pawpal_system.py   # Owner, Pet, Task, Scheduler (from PawPal+)
│   ├── ai_parser.py       # LLM request parsing and plan explanation
│   ├── retriever.py       # Knowledge base retrieval
│   └── guardrails.py      # Input and output validation
├── tests/                 # pytest suite
├── .env.example           # Environment variables template
├── pytest.ini
└── requirements.txt
```

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt
copy .env.example .env          # then add your API key
```

## Run

```bash
streamlit run app.py
```

## Test

```bash
pytest
```
