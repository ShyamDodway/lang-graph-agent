# agent.py
import uuid
import time
import random
from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List

# ----------------- MCP client stubs (COMMON & ATLAS) -----------------
class MCPClientBase:
    def call_ability(self, ability_name: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        raise NotImplementedError

class CommonClient(MCPClientBase):
    def call_ability(self, ability_name: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        # Simulate internal operations
        time.sleep(0.03)
        if ability_name == "accept_payload":
            return {"status": "ok", "validated": True, "payload": payload}
        if ability_name == "parse_request_text":
            text = payload.get("query", "")
            tokens = text.split()
            return {"parsed_text": text, "summary": " ".join(tokens[:12])}
        if ability_name == "normalize_fields":
            # example: ensure priority lowercase
            pr = payload.get("priority")
            return {"normalized": True, "priority": pr.lower() if isinstance(pr, str) else pr}
        if ability_name == "add_flags_calculations":
            priority = payload.get("priority", "medium")
            risk = {"high": "critical", "medium": "normal", "low": "low"}.get(priority, "normal")
            return {"sla_risk": risk}
        if ability_name == "solution_evaluation":
            seed = payload.get("_demo_seed")
            rnd = random.Random(seed) if seed is not None else random
            sols = [
                {"id": "sol_1", "desc": "KB article suggestion", "score": rnd.randint(50, 100)},
                {"id": "sol_2", "desc": "Automated fix", "score": rnd.randint(40, 100)},
                {"id": "sol_3", "desc": "Manual intervention", "score": rnd.randint(30, 100)},
            ]
            # optionally force low scores for demo
            if payload.get("_force_low_score"):
                for s in sols:
                    s["score"] = rnd.randint(40, 74)
            return {"solutions": sols}
        if ability_name == "update_payload":
            return {"updated": True}
        if ability_name == "response_generation":
            return {"response": f"Hello {payload.get('customer_name','')}, we are working on ticket {payload.get('ticket_id','')}."}
        if ability_name == "output_payload":
            return {"emitted": True}
        if ability_name == "store_answer":
            return {"answer_stored": payload.get("answer", None)}
        if ability_name == "store_data":
            return {"data_stored": True}
        return {"ok": True}

class AtlasClient(MCPClientBase):
    def call_ability(self, ability_name: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        # Simulate external interactions (slower)
        time.sleep(0.08)
        if ability_name == "extract_entities":
            # produce sample entities (product/account/date)
            return {"entities": {"product": "ProdX", "account_id": payload.get("ticket_id","A-000")}}
        if ability_name == "enrich_records":
            return {"sla_days_left": 2, "past_tickets": 3}
        if ability_name == "clarify_question":
            return {"asked": True, "question_id": str(uuid.uuid4()), "question_text": "Please provide order number."}
        if ability_name == "extract_answer":
            return {"answer": "Order number is ORD-999"}
        if ability_name == "knowledge_base_search":
            return {"kb_matches": [{"id":"kb1","title":"Order delay resolution","relevance":0.92}]}
        if ability_name == "escalation_decision":
            return {"escalate_to": "human_agent_team", "escalation_reason": "low_confidence_solution"}
        if ability_name == "update_ticket":
            return {"ticket_updated": True}
        if ability_name == "close_ticket":
            return {"closed": True}
        if ability_name == "execute_api_calls":
            return {"crm_update": True}
        if ability_name == "trigger_notifications":
            return {"notified": True}
        return {"ok": True}

# ----------------- Core Graph Structures -----------------
@dataclass
class Stage:
    id: str
    display_name: str
    mode: str                        # deterministic | non-deterministic | human
    abilities: List[Dict[str, str]]  # {"name": <ability>, "mcp": <COMMON|ATLAS>}
    prompt: str = ""

@dataclass
class ExecutionLogEntry:
    timestamp: float
    stage_id: str
    ability: str
    mcp_client: str
    result_summary: Dict[str, Any]

@dataclass
class LangGraphAgent:
    stages: List[Stage]
    common_client: CommonClient
    atlas_client: AtlasClient
    decide_threshold: int = 90
    state: Dict[str, Any] = field(default_factory=dict)
    logs: List[ExecutionLogEntry] = field(default_factory=list)

    def _client_for(self, mcp: str):
        return self.common_client if mcp == "COMMON" else self.atlas_client

    def run_ability(self, ability_name: str, mcp: str):
        payload = self.state.copy()
        client = self._client_for(mcp)
        result = client.call_ability(ability_name, payload)

        # persist outputs into stage_outputs and some top-level keys
        if isinstance(result, dict):
            self.state.setdefault("stage_outputs", {}).setdefault(ability_name, result)
            for k, v in result.items():
                if k in ["entities","answer","kb_matches","solutions","response","sla_risk"]:
                    self.state[k] = v

        # log the call
        self.logs.append(
            ExecutionLogEntry(time.time(), self.current_stage.id, ability_name, mcp, {"summary": list(result.keys()) if isinstance(result, dict) else {}})
        )
        return result

    def execute_stage(self, stage: Stage):
        self.current_stage = stage
        print(f"[STAGE] {stage.display_name} ({stage.mode}) -- {stage.prompt}")
        if stage.mode in ("deterministic","human"):
            for ab in stage.abilities:
                res = self.run_ability(ab["name"], ab["mcp"])
                self.state.setdefault("payload_history", []).append({"stage": stage.id, "ability": ab["name"], "result": res})
            return

        # non-deterministic (DECIDE)
        if stage.mode == "non-deterministic":
            # evaluate solutions first (COMMON)
            eval_ab = next((a for a in stage.abilities if a["name"]=="solution_evaluation"), None)
            if not eval_ab:
                raise RuntimeError("Non-deterministic stage missing solution_evaluation ability")
            eval_res = self.run_ability(eval_ab["name"], eval_ab["mcp"])
            solutions = eval_res.get("solutions", [])
            chosen = max(solutions, key=lambda s: s["score"]) if solutions else None
            self.state["chosen_solution"] = chosen

            # if chosen score < threshold -> escalate via ATLAS
            if chosen and chosen["score"] < self.decide_threshold:
                esc_ab = next((a for a in stage.abilities if a["name"]=="escalation_decision"), None)
                if esc_ab:
                    esc_res = self.run_ability(esc_ab["name"], esc_ab["mcp"])
                    self.state["escalation"] = esc_res

            # finally update payload
            upd_ab = next((a for a in stage.abilities if a["name"]=="update_payload"), None)
            if upd_ab:
                self.run_ability(upd_ab["name"], upd_ab["mcp"])
            return

        raise ValueError(f"Unknown stage mode: {stage.mode}")

    def run(self, initial_payload: Dict[str, Any]):
        self.state.update(initial_payload)
        for stage in self.stages:
            self.execute_stage(stage)
        return {"final_payload": self.state, "logs":[asdict(l) for l in self.logs]}

# ----------------- Builder that consumes YAML-like config dict -----------------
def build_agent_from_config(config: Dict[str, Any]) -> LangGraphAgent:
    decide_threshold = config.get("policy", {}).get("decide_threshold", 90)
    stages_cfg = config.get("stages", [])
    stages = []
    for sc in stages_cfg:
        stages.append(Stage(
            id=sc["id"],
            display_name=sc.get("display_name", sc["id"]),
            mode=sc.get("mode", "deterministic"),
            abilities=sc.get("abilities", []),
            prompt=sc.get("prompt", "")
        ))
    return LangGraphAgent(stages=stages, common_client=CommonClient(), atlas_client=AtlasClient(), decide_threshold=int(decide_threshold))
