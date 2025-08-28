# run_demo.py
import yaml
from agent import build_agent_from_config
from rich import print_json

def run_once(cfg, title, extra=None):
    print("\n" + "="*60)
    print(f" DEMO: {title}")
    print("="*60)
    agent = build_agent_from_config(cfg)

    sample_input = {
        "customer_name": "Priya Sharma",
        "email": "priya.sharma@example.com",
        "query": "My order ORD-999 hasn't arrived and tracking shows delayed. Please resolve ASAP. Account A-123.",
        "priority": "high",
        "ticket_id": "TICK-20250827-001"
    }
    if extra:
        sample_input.update(extra)

    outcome = agent.run(sample_input)

    print("\n[bold green]--- FINAL PAYLOAD ---[/bold green]")
    print_json(data=outcome["final_payload"])
    print("\n[bold blue]--- EXECUTION LOGS ---[/bold blue]")
    for log in outcome["logs"]:
        print(log)

if __name__ == "__main__":
    with open("config.yaml", "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    # Normal run (seeded for reproducibility)
    run_once(cfg, "Normal Run (seeded)", extra={"_demo_seed": 42})

    # Forced escalation run (guarantees chosen solution < threshold)
    run_once(cfg, "Forced Escalation Run", extra={"_demo_seed": 42, "_force_low_score": True})
