from pydantic import BaseModel


class LayerResult(BaseModel):
    layer: str
    passed: bool
    checks: list[dict]  # [{"name": "...", "passed": True/False, "detail": "..."}]
    blocked_reason: str = ""


class GuardrailResult(BaseModel):
    passed: bool
    layers: list[LayerResult]
    blocked_at: str = ""
    blocked_reason: str = ""

    def summary(self) -> list[dict]:
        return [
            {"layer": lr.layer, "passed": lr.passed, "blocked_reason": lr.blocked_reason}
            for lr in self.layers
        ]
