"""LLM back-ends.

Adapted from aeroproof-ai @ 4e4e560 (aeroproof/llm.py); see
docs/decisions/0001-engine-reuse.md. Changes: Quality-Unit system prompt,
source kind shown in the context block, prototype banner in the
extractive answer.

* ``ExtractiveLLM`` — no model at all. Returns the top retrieved passages
  verbatim with citations. Lets the whole pipeline (ingest → retrieve →
  answer → trace) run and be tested with no credentials, and gives later
  evaluation a grounded baseline.
* ``AnthropicLLM`` — calls the Claude Messages API with a system prompt
  that restricts the answer to the supplied context and requires
  citations. Requires ANTHROPIC_API_KEY and the ``anthropic`` package.
  This path is wired but has NOT been executed in CI.
"""

from __future__ import annotations

import os
from abc import ABC, abstractmethod
from dataclasses import dataclass

from .store import Hit

NOT_COVERED = "Not covered by the indexed SOPs, batch records or deviation register."

SYSTEM_PROMPT = f"""You are GxProof AI, a drafting assistant for the Quality Assurance team of a
fictional tablet manufacturer. This is a public prototype on synthetic data; it is
not validated and not for GMP use. You answer ONLY from the context passages
provided (SOP clauses, batch manufacturing record extracts, past deviation records).

Rules:
1. Every factual sentence must cite its passage as [S<n>] using the labels given.
   A sentence without a citation must not state a fact.
2. If the context does not contain the answer, say exactly:
   "{NOT_COVERED}" and stop. Do not guess.
3. Never invent SOP numbers, limits, results, dates, batch numbers, names or
   classifications. Quote numbers exactly as they appear in the passages.
4. You draft; the Quality Unit decides. Never state or imply a decision on
   deviation classification, root cause, CAPA approval or batch disposition —
   phrase these as options or hypotheses for Quality Unit review.
5. Be concise. Short paragraphs or a short list. No preamble.
"""


@dataclass(frozen=True)
class LLMResponse:
    text: str
    model: str
    input_tokens: int | None = None
    output_tokens: int | None = None


def format_context(hits: list[Hit]) -> str:
    blocks = []
    for i, hit in enumerate(hits, start=1):
        c = hit.chunk
        blocks.append(f"[S{i}] ({c.kind}) {c.title} › {c.heading} (source: {c.source}, id: {c.chunk_id})\n{c.text}")
    return "\n\n".join(blocks)


class LLM(ABC):
    name: str = "base"

    @abstractmethod
    def answer(self, question: str, hits: list[Hit]) -> LLMResponse: ...


class ExtractiveLLM(LLM):
    name = "none"

    def answer(self, question: str, hits: list[Hit]) -> LLMResponse:
        if not hits:
            return LLMResponse(NOT_COVERED, model="extractive")
        lines = ["(No LLM configured — returning the most relevant source passages verbatim.)", ""]
        for i, hit in enumerate(hits, start=1):
            c = hit.chunk
            lines.append(f"[S{i}] {c.title} › {c.heading}")
            lines.append(c.text.strip())
            lines.append("")
        return LLMResponse("\n".join(lines).strip(), model="extractive")


class AnthropicLLM(LLM):
    name = "anthropic"

    def __init__(self, model: str, max_tokens: int = 900) -> None:
        if not os.getenv("ANTHROPIC_API_KEY"):
            raise RuntimeError("ANTHROPIC_API_KEY is not set; cannot use the anthropic LLM.")
        try:
            import anthropic  # type: ignore
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError("Install the 'anthropic' package to use the anthropic LLM.") from exc
        self._client = anthropic.Anthropic()
        self._model = model
        self._max_tokens = max_tokens

    def answer(self, question: str, hits: list[Hit]) -> LLMResponse:  # pragma: no cover — needs network
        if not hits:
            return LLMResponse(NOT_COVERED, model=self._model)
        user = f"Context passages:\n\n{format_context(hits)}\n\nQuestion: {question}"
        msg = self._client.messages.create(
            model=self._model,
            max_tokens=self._max_tokens,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user}],
        )
        text = "".join(block.text for block in msg.content if getattr(block, "type", "") == "text")
        return LLMResponse(
            text.strip(),
            model=self._model,
            input_tokens=getattr(msg.usage, "input_tokens", None),
            output_tokens=getattr(msg.usage, "output_tokens", None),
        )


def build_llm(kind: str, model: str, max_tokens: int) -> LLM:
    if kind == "none":
        return ExtractiveLLM()
    if kind == "anthropic":
        return AnthropicLLM(model=model, max_tokens=max_tokens)
    raise ValueError(f"Unknown LLM '{kind}'. Use 'none' or 'anthropic'.")
