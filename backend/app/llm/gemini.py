"""Google Gemini (free tier) client: Q/A segmentation and per-answer content flags.

Uses JSON mode with a response schema, validates with Pydantic and retries once.
Any failure raises ``LLMUnavailable`` so the caller can switch to the offline heuristics.
"""
from __future__ import annotations

import json
import logging
from typing import Literal, TypeVar

from pydantic import BaseModel, Field, ValidationError

from ..config import HARD_RULES, get_settings

log = logging.getLogger(__name__)

SYSTEM_PROMPT = f"""You support a company's human interview evaluator (HR / recruiter) in reviewing a recorded job interview.
You only organize observable evidence about what was asked and what the candidate said. The final decision is always
made by the human evaluator. Hard rules you must always follow:
{HARD_RULES}
Return strictly valid JSON matching the schema. Keep any quote verbatim from the transcript."""


REQUEST_TIMEOUT_MS = 90_000


class LLMUnavailable(Exception):
    pass


class QAPair(BaseModel):
    question_first_sentence: int
    question_last_sentence: int
    answer_first_sentence: int
    answer_last_sentence: int
    question_summary: str = Field(description="Short neutral title of the question, same language as transcript")


class SegmentationOut(BaseModel):
    pairs: list[QAPair]


class AnswerFlags(BaseModel):
    index: int
    answered: Literal["yes", "partial", "no"]
    off_topic: bool
    has_example: bool
    length_label: Literal["too_short", "ok", "too_long"]
    organization: Literal["organized", "somewhat", "fragmented"]
    question_type: Literal["personal", "technical", "behavioral", "other"]
    evidence_quote: str = Field(description="One short verbatim sentence from the answer")


class AnalysisOut(BaseModel):
    items: list[AnswerFlags]


T = TypeVar("T", bound=BaseModel)


def available() -> bool:
    return bool(get_settings().gemini_api_key.strip())


def _generate(prompt: str, schema: type[T]) -> T:
    s = get_settings()
    if not available():
        raise LLMUnavailable("no GEMINI_API_KEY")
    try:
        from google import genai
        from google.genai import types
    except ImportError as e:
        raise LLMUnavailable("google-genai not installed") from e

    # A request must never hang the pipeline: give up after REQUEST_TIMEOUT_MS and fall back to the offline path.
    client = genai.Client(api_key=s.gemini_api_key, http_options=types.HttpOptions(timeout=REQUEST_TIMEOUT_MS))
    last_err: Exception | None = None
    models = list(dict.fromkeys(m for m in (s.gemini_model, s.gemini_fallback_model) if m))
    # retry once on invalid JSON / transient error, then try the fallback model (e.g. when the main one is overloaded)
    for attempt, model in enumerate([m for m in models for _ in range(2)]):
        try:
            resp = client.models.generate_content(
                model=model,
                contents=prompt if not isinstance(last_err, (ValidationError, json.JSONDecodeError))
                else prompt + "\n\nYour previous output was invalid JSON. Return ONLY valid JSON.",
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    response_mime_type="application/json",
                    response_schema=schema,
                    temperature=0.1,
                ),
            )
            return schema.model_validate(json.loads(resp.text or ""))
        except (ValidationError, json.JSONDecodeError) as e:
            last_err = e
            log.warning("gemini returned invalid JSON (attempt %d): %s", attempt + 1, e)
        except Exception as e:  # network / quota / auth
            last_err = e
            log.warning("gemini call failed (attempt %d): %s", attempt + 1, e)
    raise LLMUnavailable(str(last_err))


def segment_qa(sentences: list[dict]) -> SegmentationOut:
    lines = "\n".join(f"[{s['id']}] ({s['s']:.1f}-{s['e']:.1f}s) {s['text']}" for s in sentences)
    prompt = f"""Below is a job-interview transcript split into numbered sentences with timestamps.
There is no speaker labeling. Identify each interviewer question and the candidate answer that follows it.
- A question block may span several consecutive sentences (greetings/transition + question).
- The answer is the candidate's reply that follows, until the next interviewer question.
- Use sentence numbers only; ranges are inclusive; answers must not overlap questions.
- Ignore small talk at the very start/end if it contains no real interview question.

Transcript:
{lines}"""
    out = _generate(prompt, SegmentationOut)
    n = len(sentences)
    valid = []
    for p in out.pairs:
        if 0 <= p.question_first_sentence <= p.question_last_sentence < p.answer_first_sentence <= p.answer_last_sentence < n:
            valid.append(p)
    if not valid:
        raise LLMUnavailable("no valid Q/A pairs from Gemini")
    out.pairs = sorted(valid, key=lambda p: p.question_first_sentence)
    return out


# ---------------------------------------------------------------- company flow

class EnteredMatch(BaseModel):
    entered_index: int
    found: bool
    first_sentence: int = Field(description="-1 when not found")
    last_sentence: int = Field(description="-1 when not found")


class ExtraQuestion(BaseModel):
    first_sentence: int
    last_sentence: int


class AlignmentOut(BaseModel):
    entered: list[EnteredMatch]
    additional: list[ExtraQuestion]


def repair_alignment(entered: list[dict], sentences: list[dict], blocks: dict, extra: list) -> tuple[dict, list] | None:
    """Ask Gemini to confirm/repair the local alignment. Returns (blocks, extra) or None if the result is invalid."""
    lines = "\n".join(f"[{s['id']}] ({s['s']:.1f}s) {s['text']}" for s in sentences)
    qs = "\n".join(f"{i}. {q['text']}" for i, q in enumerate(entered))
    proposal = "\n".join(
        f"entered {i}: " + (f"sentences {blocks[i][0]}-{blocks[i][1]}" if i in blocks else "not found")
        for i in range(len(entered)))
    proposal += "\nadditional: " + (", ".join(f"{a}-{b}" for a, b in extra) or "none")
    prompt = f"""The company entered these interview questions (in the order they planned to ask them):
{qs}

Transcript sentences of the recording (no speaker labels):
{lines}

An automatic aligner proposed where each entered question was asked:
{proposal}

Confirm or repair it. For every entered question give the inclusive sentence range where the INTERVIEWER asks it
(paraphrases count), or found=false if it was not asked. List additional interviewer questions that are not in the
entered list. Ranges must not overlap, and must only cover interviewer speech, never the candidate's answer."""
    out = _generate(prompt, AlignmentOut)
    n = len(sentences)
    new_blocks: dict[int, tuple[int, int]] = {}
    for e in out.entered:
        if e.found and 0 <= e.entered_index < len(entered) and 0 <= e.first_sentence <= e.last_sentence < n:
            new_blocks[e.entered_index] = (e.first_sentence, e.last_sentence)
    new_extra = [(x.first_sentence, x.last_sentence) for x in out.additional
                 if 0 <= x.first_sentence <= x.last_sentence < n]
    spans = sorted(list(new_blocks.values()) + new_extra)
    if any(b[0] <= a[1] for a, b in zip(spans, spans[1:])):
        log.warning("gemini alignment overlaps; keeping local alignment")
        return None
    order = [new_blocks[i][0] for i in sorted(new_blocks)]
    if order != sorted(order):
        log.info("gemini alignment changes question order (interviewer asked out of order)")
    return new_blocks, new_extra


class PointCoverage(BaseModel):
    point_index: int
    status: Literal["covered", "partial", "not_covered"]
    evidence_sentence: int = Field(description="index of the answer sentence supporting it, -1 if none")
    quote: str = Field(description="short verbatim quote, empty if not covered")


class AnswerEval(BaseModel):
    index: int
    answered: Literal["yes", "partial", "no"]
    off_topic: bool
    has_example: bool
    length_label: Literal["too_short", "ok", "too_long"]
    organization: Literal["organized", "somewhat", "fragmented"]
    summary: str = Field(description="1-2 neutral sentences describing what the candidate said, in the transcript language")
    evidence_quote: str
    points: list[PointCoverage]


class EvalOut(BaseModel):
    items: list[AnswerEval]


def evaluate_answers(items: list[dict], context: dict) -> EvalOut:
    """items: [{index, question, question_type, expected_points, sentences:[{text, s}] , word_count, duration_s}]"""
    blocks = []
    for it in items:
        pts = "\n".join(f"  ({k}) {p}" for k, p in enumerate(it["expected_points"])) or "  (none)"
        sents = "\n".join(f"  [{k}] {s['text']}" for k, s in enumerate(it["sentences"])) or "  (no answer)"
        blocks.append(f"### index {it['index']}\nQUESTION ({it.get('question_type', 'other')}): {it['question']}\n"
                      f"EXPECTED POINTS:\n{pts}\nANSWER ({it['word_count']} words, {it['duration_s']:.0f}s), sentences:\n{sents}")
    prompt = f"""Job: {context.get('job_title', '')}
Evaluation criteria from the company (context only): {context.get('criteria') or '(none)'}

For each question below, compare the candidate's ANSWER with the QUESTION and its EXPECTED POINTS:
- answered (yes / partial / no), off_topic, has_example (a concrete, specific situation), length_label, organization
- points: for EVERY expected point give covered / partial / not_covered, the answer sentence index used as evidence
  (-1 if none) and a short verbatim quote
- summary: 1-2 neutral sentences on what the candidate said (no judgement of the person)
Do not comment on the person, feelings, honesty, confidence or suitability. Do not score or recommend.

{chr(10).join(blocks)}"""
    return _generate(prompt, EvalOut)


def analyze_answers(pairs: list[dict]) -> AnalysisOut:
    blocks = "\n\n".join(
        f"### index {p['index']}\nQUESTION: {p['question']}\nANSWER ({p['word_count']} words, {p['duration_s']:.0f}s): {p['answer']}"
        for p in pairs
    )
    prompt = f"""For each question/answer pair, describe the CONTENT of the answer only:
- answered: did the answer address the question? (yes / partial / no)
- off_topic: did the answer drift to unrelated topics?
- has_example: does it include a concrete, specific example or situation?
- length_label: too_short / ok / too_long for this kind of question
- organization: organized / somewhat / fragmented (structure of the spoken answer, not the person)
- question_type: personal / technical / behavioral / other
- evidence_quote: one short verbatim sentence from the answer supporting your labels
Do not comment on the person, their feelings, honesty or suitability.

{blocks}"""
    return _generate(prompt, AnalysisOut)
