"""Guardrail Pipeline — chains all 6 layers sequentially.
If any layer (1-5) blocks, the pipeline stops immediately.
Layer 6 (monitoring) always runs to log the outcome.
"""

import time
from backend.guardrails.models import GuardrailResult
from backend.guardrails.layer1_policy import check_policy
from backend.guardrails.layer2_input import check_input
from backend.guardrails.layer3_instruction import check_instruction
from backend.guardrails.layer4_execution import validate_sql, enforce_limit
from backend.guardrails.layer5_output import check_output, sanitize_output
from backend.guardrails.layer6_monitoring import build_monitoring_layer


class GuardrailPipeline:
    def __init__(self, session_id: str, user_role: str, student_id: int | None = None):
        self.session_id = session_id
        self.user_role = user_role
        self.student_id = student_id

    def run_pre_execution(self, user_input: str) -> GuardrailResult:
        """Run layers 1-3 before the LLM/agent executes."""
        start = time.time()
        layers = []

        # Layer 1: Policy
        policy_result = check_policy(user_input, self.user_role, self.session_id, self.student_id)
        layers.append(policy_result)
        if not policy_result.passed:
            result = GuardrailResult(passed=False, layers=layers, blocked_at="policy", blocked_reason=policy_result.blocked_reason)
            monitoring = build_monitoring_layer(result, self.session_id, self.user_role, user_input, start_time=start)
            result.layers.append(monitoring)
            return result

        # Layer 2: Input
        input_result = check_input(user_input)
        layers.append(input_result)
        if not input_result.passed:
            result = GuardrailResult(passed=False, layers=layers, blocked_at="input", blocked_reason=input_result.blocked_reason)
            monitoring = build_monitoring_layer(result, self.session_id, self.user_role, user_input, start_time=start)
            result.layers.append(monitoring)
            return result

        # Layer 3: Instruction
        instruction_result = check_instruction(user_input)
        layers.append(instruction_result)
        if not instruction_result.passed:
            result = GuardrailResult(passed=False, layers=layers, blocked_at="instruction", blocked_reason=instruction_result.blocked_reason)
            monitoring = build_monitoring_layer(result, self.session_id, self.user_role, user_input, start_time=start)
            result.layers.append(monitoring)
            return result

        result = GuardrailResult(passed=True, layers=layers)
        return result

    def run_execution_check(self, sql: str) -> GuardrailResult:
        """Run layer 4 on generated SQL before database execution."""
        layers = []
        exec_result = validate_sql(sql, self.user_role, self.student_id)
        layers.append(exec_result)

        if not exec_result.passed:
            return GuardrailResult(passed=False, layers=layers, blocked_at="execution", blocked_reason=exec_result.blocked_reason)

        return GuardrailResult(passed=True, layers=layers)

    def run_post_execution(self, user_input: str, llm_response: str, tool_called: str = "", start_time: float | None = None) -> tuple[GuardrailResult, str]:
        """Run layer 5 on LLM output, then layer 6 monitoring."""
        layers = []

        # Layer 5: Output
        output_result = check_output(llm_response, self.user_role)
        layers.append(output_result)

        if not output_result.passed:
            result = GuardrailResult(passed=False, layers=layers, blocked_at="output", blocked_reason=output_result.blocked_reason)
            monitoring = build_monitoring_layer(result, self.session_id, self.user_role, user_input,
                                                llm_response=llm_response, tool_called=tool_called, start_time=start_time)
            result.layers.append(monitoring)
            return result, "I apologize, but I cannot provide this response as it was flagged by our safety system."

        # Sanitize output (mask PII etc.)
        clean_response = sanitize_output(llm_response, self.user_role)

        # Layer 6: Monitoring
        result = GuardrailResult(passed=True, layers=layers)
        monitoring = build_monitoring_layer(result, self.session_id, self.user_role, user_input,
                                            llm_response=clean_response, tool_called=tool_called, start_time=start_time)
        result.layers.append(monitoring)

        return result, clean_response

    @staticmethod
    def enforce_sql_limit(sql: str) -> str:
        return enforce_limit(sql)
