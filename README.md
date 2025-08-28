# Lang Graph Agent — Customer Support Workflow (Submission Ready)

## What this project is
A YAML-driven Lang Graph Agent that models a customer support workflow as 11 stages (INTAKE → COMPLETE).
- Deterministic stages (sequential abilities)
- Non-deterministic DECIDE stage (solution evaluation + conditional escalation)
- Two MCP clients (COMMON, ATLAS) are stubbed to simulate internal vs external abilities
- Full state persistence, stage outputs, payload history, and execution logs

## Files
- `agent.py` — Agent implementation + MCP stubs + YAML builder
- `config.yaml` — Stage definitions, prompts, and policy (decide_threshold)
- `run_demo.py` — Demo runner (normal + forced escalation)
- `requirements.txt`
- `README.md`

## Run
```bash
python -m venv .venv
# Windows
.venv\Scripts\activate

pip install -r requirements.txt
python run_demo.py
