"""
OpenAI Responses API client.

Wraps AsyncOpenAI.responses.create() with:
  - Exponential backoff + full-jitter retry (RateLimitError, 5xx, timeouts)
  - Circuit breaker — trips after N consecutive failures; auto-recovers
  - OpenTelemetry tracing per call and per function-call round
  - structlog structured logging of every retry, circuit-breaker state change,
    token usage, and latency
  - Full function-call tool loop (stateful via previous_response_id)
"""
from __future__ import annotations

import asyncio
import json
import random
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import openai
import structlog
from opentelemetry import trace as otel_trace
from opentelemetry.trace import StatusCode

from app.config import get_settings

logger = structlog.get_logger(__name__)
_tracer = otel_trace.get_tracer(__name__)
_settings = get_settings()

# ────────────────────────────────────────────────────────────────
# Retry configuration
# ────────────────────────────────────────────────────────────────

_MAX_RETRIES = 3
_BASE_DELAY_S = 1.0
_MAX_DELAY_S = 60.0
_MAX_FUNCTION_CALL_ROUNDS = 8

_RETRYABLE: tuple[type[Exception], ...] = (
    openai.RateLimitError,
    openai.APITimeoutError,
    openai.APIConnectionError,
    openai.InternalServerError,
)


def _jitter_delay(attempt: int) -> float:
    """Full-jitter exponential backoff: uniform(0, base * 2^attempt), capped."""
    ceiling = min(_BASE_DELAY_S * (2**attempt), _MAX_DELAY_S)
    return random.uniform(0, ceiling)


def _is_insufficient_quota(exc: Exception) -> bool:
    """
    True for a 429 caused by exhausted quota / billing (`insufficient_quota`).

    OpenAI raises RateLimitError for both transient rate limits *and* permanent
    quota exhaustion. The latter will never recover on retry, so it must be
    treated as non-retryable rather than burning the full backoff budget.
    """
    if not isinstance(exc, openai.RateLimitError):
        return False
    if getattr(exc, "code", None) == "insufficient_quota":
        return True
    body = getattr(exc, "body", None)
    if isinstance(body, dict):
        error = body.get("error")
        if isinstance(error, dict) and error.get("type") == "insufficient_quota":
            return True
    return False


# ────────────────────────────────────────────────────────────────
# Circuit breaker
# ────────────────────────────────────────────────────────────────

@dataclass
class CircuitBreaker:
    failure_threshold: int = 5
    reset_timeout_s: float = 60.0

    _failures: int = field(default=0, init=False, repr=False)
    _tripped_at: float | None = field(default=None, init=False, repr=False)
    _state: str = field(default="closed", init=False, repr=False)  # closed | open | half-open

    @property
    def state(self) -> str:
        if self._state == "open":
            if time.monotonic() - (self._tripped_at or 0) >= self.reset_timeout_s:
                self._state = "half-open"
        return self._state

    def is_open(self) -> bool:
        return self.state == "open"

    def record_success(self) -> None:
        prev = self._state
        self._failures = 0
        self._state = "closed"
        if prev != "closed":
            logger.info("circuit_breaker.closed")

    def record_failure(self, exc: Exception) -> None:
        self._failures += 1
        if self._failures >= self.failure_threshold and self._state != "open":
            self._state = "open"
            self._tripped_at = time.monotonic()
            logger.warning(
                "circuit_breaker.open",
                failures=self._failures,
                threshold=self.failure_threshold,
                exc_type=type(exc).__name__,
            )


# ────────────────────────────────────────────────────────────────
# Token / latency accounting
# ────────────────────────────────────────────────────────────────

@dataclass
class CallUsage:
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    latency_ms: float = 0.0
    retry_count: int = 0
    function_call_rounds: int = 0

    def add(self, response: Any) -> None:
        if u := getattr(response, "usage", None):
            self.input_tokens += getattr(u, "input_tokens", 0)
            self.output_tokens += getattr(u, "output_tokens", 0)
            self.total_tokens += getattr(u, "total_tokens", 0)


# ────────────────────────────────────────────────────────────────
# Main client
# ────────────────────────────────────────────────────────────────

class ResponsesClient:
    """
    Thin, observable wrapper around openai.AsyncOpenAI.responses.

    Usage:
        client = ResponsesClient()
        result_json, usage = await client.run_with_tools(
            system_prompt=...,
            user_message=...,
            tools=PROMPT_TOOLS,
            tool_executor=my_executor,
            output_schema=PROMPT_SCHEMA,
            output_schema_name="PromptEvaluationResult",
        )
        result = PromptEvaluationResult.model_validate_json(result_json)
    """

    def __init__(
        self,
        *,
        model: str | None = None,
        temperature: float = 0.0,
        max_output_tokens: int | None = None,
        circuit_breaker: CircuitBreaker | None = None,
    ) -> None:
        self._openai = openai.AsyncOpenAI(
            api_key=_settings.openai_api_key,
            # Per-request wall-clock timeout so a stalled call fails fast instead
            # of hanging the scan indefinitely.
            timeout=_settings.openai_timeout_seconds,
            # We own retry/backoff below; disable the SDK's internal retries so
            # they don't stack (otherwise each attempt is silently retried 2x,
            # multiplying total latency on errors like rate limits).
            max_retries=0,
        )
        self._model = model or _settings.openai_model
        self._temperature = temperature
        self._max_output_tokens = max_output_tokens or _settings.openai_max_tokens_per_scan
        self._cb = circuit_breaker or CircuitBreaker()

    # ----------------------------------------------------------------
    # Public interface
    # ----------------------------------------------------------------

    async def run_with_tools(
        self,
        *,
        system_prompt: str,
        user_message: str,
        tools: list[dict[str, Any]],
        tool_executor: Callable[[str, dict[str, Any]], Any],
        output_schema: dict[str, Any],
        output_schema_name: str,
    ) -> tuple[str, CallUsage]:
        """
        Execute the full Responses API function-call loop.

        1. First call: system prompt + user message + tools + structured output format
        2. If model returns function_call items, execute them and submit results
        3. Repeat until the model produces a final message output
        4. Return (raw_json_string, usage_stats)
        """
        usage = CallUsage()
        t0 = time.monotonic()

        with _tracer.start_as_current_span(
            "responses_client.run_with_tools",
            kind=otel_trace.SpanKind.CLIENT,
        ) as root_span:
            root_span.set_attribute("openai.model", self._model)
            root_span.set_attribute("openai.output_schema", output_schema_name)

            input_items: list[dict[str, Any]] = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ]
            previous_response_id: str | None = None

            for round_num in range(_MAX_FUNCTION_CALL_ROUNDS):
                with _tracer.start_as_current_span(f"responses_client.round.{round_num}") as span:
                    span.set_attribute("round", round_num)

                    response = await self._call_with_retry(
                        input=input_items,
                        tools=tools,
                        output_schema=output_schema,
                        output_schema_name=output_schema_name,
                        previous_response_id=previous_response_id,
                        span=span,
                    )
                    usage.add(response)
                    usage.function_call_rounds = round_num + 1

                    function_calls = [
                        item for item in response.output if item.type == "function_call"
                    ]
                    span.set_attribute("function_calls_in_round", len(function_calls))

                    if not function_calls:
                        # Model produced its final structured output
                        final_text = _extract_output_text(response)
                        if final_text:
                            root_span.set_attribute("openai.input_tokens", usage.input_tokens)
                            root_span.set_attribute("openai.output_tokens", usage.output_tokens)
                            root_span.set_attribute("openai.total_tokens", usage.total_tokens)
                            root_span.set_attribute(
                                "openai.function_call_rounds", usage.function_call_rounds
                            )
                            usage.latency_ms = (time.monotonic() - t0) * 1000

                            logger.info(
                                "responses_client.complete",
                                schema=output_schema_name,
                                input_tokens=usage.input_tokens,
                                output_tokens=usage.output_tokens,
                                rounds=usage.function_call_rounds,
                                latency_ms=round(usage.latency_ms, 1),
                            )
                            return final_text, usage

                        raise ResponsesClientError(
                            "Model produced no output text after completing function calls"
                        )

                    # Execute all function calls (may be parallel)
                    call_results = await _execute_function_calls(
                        function_calls, tool_executor, span
                    )

                    # Next round: only send function results + continue state
                    input_items = call_results
                    previous_response_id = response.id

            raise ResponsesClientError(
                f"Function call loop did not terminate within {_MAX_FUNCTION_CALL_ROUNDS} rounds"
            )

    async def call_structured(
        self,
        *,
        system_prompt: str,
        user_message: str,
        output_schema: dict[str, Any],
        output_schema_name: str,
    ) -> tuple[str, CallUsage]:
        """
        Single-turn call with structured output only (no function calling).
        Useful for simpler analysis tasks.
        """
        usage = CallUsage()
        t0 = time.monotonic()

        with _tracer.start_as_current_span(
            "responses_client.call_structured",
            kind=otel_trace.SpanKind.CLIENT,
        ) as span:
            span.set_attribute("openai.model", self._model)
            span.set_attribute("openai.output_schema", output_schema_name)

            response = await self._call_with_retry(
                input=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message},
                ],
                tools=[],
                output_schema=output_schema,
                output_schema_name=output_schema_name,
                previous_response_id=None,
                span=span,
            )
            usage.add(response)
            usage.latency_ms = (time.monotonic() - t0) * 1000

            final_text = _extract_output_text(response)
            if not final_text:
                raise ResponsesClientError("No text output from structured call")

            return final_text, usage

    # ----------------------------------------------------------------
    # Internal: single call with retry + circuit breaker
    # ----------------------------------------------------------------

    async def _call_with_retry(
        self,
        *,
        input: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        output_schema: dict[str, Any],
        output_schema_name: str,
        previous_response_id: str | None,
        span: otel_trace.Span,
    ) -> Any:
        if self._cb.is_open():
            raise CircuitBreakerOpenError(
                f"Circuit breaker is open — refusing call to OpenAI Responses API "
                f"(resets in ~{self._cb.reset_timeout_s:.0f}s)"
            )

        last_exc: Exception | None = None
        for attempt in range(_MAX_RETRIES + 1):
            span.set_attribute("attempt", attempt)
            t_attempt = time.monotonic()

            try:
                kwargs: dict[str, Any] = dict(
                    model=self._model,
                    input=input,
                    temperature=self._temperature,
                    max_output_tokens=self._max_output_tokens,
                    text={
                        "format": {
                            "type": "json_schema",
                            "name": output_schema_name,
                            "schema": output_schema,
                            "strict": True,
                        }
                    },
                )
                if tools:
                    kwargs["tools"] = tools
                if previous_response_id:
                    kwargs["previous_response_id"] = previous_response_id

                response = await self._openai.responses.create(**kwargs)

                latency = (time.monotonic() - t_attempt) * 1000
                span.set_attribute("call.latency_ms", round(latency, 1))
                if u := getattr(response, "usage", None):
                    span.set_attribute("call.input_tokens", getattr(u, "input_tokens", 0))
                    span.set_attribute("call.output_tokens", getattr(u, "output_tokens", 0))

                self._cb.record_success()
                return response

            except _RETRYABLE as exc:
                last_exc = exc
                self._cb.record_failure(exc)
                latency = (time.monotonic() - t_attempt) * 1000

                # Quota exhaustion is permanent — don't waste the retry budget.
                if _is_insufficient_quota(exc):
                    span.record_exception(exc)
                    span.set_status(StatusCode.ERROR, str(exc))
                    logger.error(
                        "responses_client.insufficient_quota",
                        attempt=attempt,
                        latency_ms=round(latency, 1),
                    )
                    raise

                if attempt >= _MAX_RETRIES:
                    span.record_exception(exc)
                    span.set_status(StatusCode.ERROR, str(exc))
                    logger.error(
                        "responses_client.exhausted_retries",
                        attempt=attempt,
                        exc_type=type(exc).__name__,
                        latency_ms=round(latency, 1),
                    )
                    raise

                delay = _jitter_delay(attempt)
                logger.warning(
                    "responses_client.retry",
                    attempt=attempt,
                    exc_type=type(exc).__name__,
                    retry_in_s=round(delay, 2),
                    is_rate_limit=isinstance(exc, openai.RateLimitError),
                )
                span.add_event(
                    "retry",
                    {"attempt": attempt, "exc": type(exc).__name__, "delay_s": round(delay, 2)},
                )
                await asyncio.sleep(delay)

            except openai.APIStatusError as exc:
                # Non-retryable status errors (4xx except 429)
                self._cb.record_failure(exc)
                span.record_exception(exc)
                span.set_status(StatusCode.ERROR, str(exc))
                logger.error(
                    "responses_client.api_error",
                    status_code=exc.status_code,
                    message=exc.message,
                )
                raise

        raise last_exc  # type: ignore[misc]


# ────────────────────────────────────────────────────────────────
# Helpers
# ────────────────────────────────────────────────────────────────

def _extract_output_text(response: Any) -> str | None:
    for item in response.output:
        if item.type == "message":
            for content in item.content:
                if content.type == "output_text":
                    return content.text
    return None


async def _execute_function_calls(
    function_calls: list[Any],
    executor: Callable[[str, dict[str, Any]], Any],
    parent_span: otel_trace.Span,
) -> list[dict[str, Any]]:
    """Execute all function calls (possibly parallel) and return result items."""
    results: list[dict[str, Any]] = []

    async def _run_one(fc: Any) -> dict[str, Any]:
        with _tracer.start_as_current_span(f"tool_call.{fc.name}") as span:
            span.set_attribute("tool.name", fc.name)
            try:
                args = json.loads(fc.arguments)
                span.set_attribute("tool.args_keys", ",".join(args.keys()))
                result = executor(fc.name, args)
                # Sync executors return directly; async executors need await
                if asyncio.iscoroutine(result):
                    result = await result
                span.set_attribute("tool.success", True)
                return {
                    "type": "function_call_output",
                    "call_id": fc.call_id,
                    "output": json.dumps(result, default=str),
                }
            except Exception as exc:
                span.record_exception(exc)
                span.set_status(StatusCode.ERROR, str(exc))
                logger.warning(
                    "tool_call.failed",
                    tool=fc.name,
                    exc=str(exc),
                )
                return {
                    "type": "function_call_output",
                    "call_id": fc.call_id,
                    "output": json.dumps({"error": str(exc), "status": "failed"}),
                }

    # Execute all function calls concurrently
    results = await asyncio.gather(*[_run_one(fc) for fc in function_calls])
    parent_span.set_attribute("tool_calls_executed", len(results))
    return list(results)


# ────────────────────────────────────────────────────────────────
# Exceptions
# ────────────────────────────────────────────────────────────────

class ResponsesClientError(Exception):
    pass


class CircuitBreakerOpenError(ResponsesClientError):
    pass


# ────────────────────────────────────────────────────────────────
# Module-level default client (singleton)
# ────────────────────────────────────────────────────────────────

_default_client: ResponsesClient | None = None


def get_responses_client() -> ResponsesClient:
    global _default_client
    if _default_client is None:
        cb = CircuitBreaker(
            failure_threshold=_settings.responses_cb_failure_threshold,
            reset_timeout_s=_settings.responses_cb_reset_timeout_s,
        )
        _default_client = ResponsesClient(circuit_breaker=cb)
    return _default_client
