"""Run question records through Ollama, OpenAI, or Gemini."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from functools import partial
from getpass import GetPassWarning, getpass
import hashlib
import json
import os
import ssl
from pathlib import Path
import sys
from time import monotonic, sleep
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen
import uuid
import warnings


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT_PATHS = (
    ROOT / "data" / "prepared" / "crypto_development.jsonl",
    ROOT / "data" / "prepared" / "gsm8k_development.jsonl",
)
SMOKE_TEST_QUESTION_IDS = (
    "crypto-cbc-1-001",
    "crypto-cbc-2-001",
    "crypto-cbc-3-001",
    "gsm8k-test-0950",
    "gsm8k-test-0686",
    "gsm8k-test-0643",
)
DEFAULT_PROMPT_TEMPLATE = (
    "Solve the problem. Show your reasoning briefly and put the final answer "
    "on a line beginning with `Final answer:`.\n\n{question}"
)
HOSTED_MODELS = {
    "openai": "gpt-6.1-terra",
    "gemini": "gemini-3.5-flash-lite",
}
GEMINI_REQUESTS_PER_MINUTE = 12
GEMINI_RATE_LIMIT_RETRIES = 2
RUNNER_VERSION = "0.5.0"
# Hosted CLI additions do not change Ollama's execution or output contract.
OLLAMA_RUNNER_VERSION = "0.2.0"


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_questions(input_paths: list[str | Path]) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """Load JSONL questions and return records plus input-file provenance."""
    records: list[dict[str, Any]] = []
    provenance: list[dict[str, str]] = []
    seen_ids: set[str] = set()

    for raw_path in input_paths:
        path = Path(raw_path)
        if not path.is_file():
            raise ValueError(f"Input file does not exist: {path}")
        provenance.append({"path": str(path), "sha256": _sha256(path)})
        with path.open("r", encoding="utf-8-sig") as source:
            for line_number, raw_line in enumerate(source, start=1):
                if not raw_line.strip():
                    continue
                try:
                    record = json.loads(raw_line)
                except json.JSONDecodeError as exc:
                    raise ValueError(f"Invalid JSON in {path} line {line_number}: {exc.msg}") from exc
                if not isinstance(record, dict):
                    raise ValueError(f"Expected a JSON object in {path} line {line_number}")
                question_id = record.get("question_id")
                question = record.get("question")
                if not isinstance(question_id, str) or not question_id.strip():
                    raise ValueError(f"Missing non-empty question_id in {path} line {line_number}")
                if not isinstance(question, str) or not question.strip():
                    raise ValueError(f"Missing non-empty question in {path} line {line_number}")
                if question_id in seen_ids:
                    raise ValueError(f"Duplicate question_id across inputs: {question_id}")
                seen_ids.add(question_id)
                records.append(record)

    return records, provenance


class OllamaProvider:
    """Minimal client for Ollama's local ``/api/generate`` endpoint."""

    provider_name = "ollama"

    def __init__(
        self,
        model: str,
        base_url: str = "http://localhost:11434",
        timeout: float = 600,
        opener=urlopen,
    ):
        if not model.strip():
            raise ValueError("Ollama model name cannot be empty")
        self.model = model
        self.model_identifier = f"ollama/{model}"
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._opener = opener

    def generate(self, prompt: str, settings: dict[str, Any]) -> str:
        """Send a prompt to Ollama and return its generated text."""
        options: dict[str, Any] = {}
        if "temperature" in settings:
            options["temperature"] = settings["temperature"]
        if "max_output_tokens" in settings:
            options["num_predict"] = settings["max_output_tokens"]
        if "seed" in settings:
            options["seed"] = settings["seed"]

        body: dict[str, Any] = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": options,
        }
        if "think" in settings:
            body["think"] = settings["think"]
        body = json.dumps(body).encode("utf-8")
        request = Request(
            f"{self.base_url}/api/generate",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with self._opener(request, timeout=self.timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            raise RuntimeError(f"Ollama returned HTTP {exc.code}") from exc
        except (URLError, TimeoutError) as exc:
            raise RuntimeError(f"Could not reach Ollama: {exc.reason if isinstance(exc, URLError) else 'request timed out'}") from exc
        except json.JSONDecodeError as exc:
            raise RuntimeError("Ollama returned invalid JSON") from exc

        text = payload.get("response") if isinstance(payload, dict) else None
        if not isinstance(text, str):
            raise RuntimeError("Ollama response did not contain text")
        return text


class OpenAIProvider:
    """OpenAI Responses API client with a provider-local trusted CA bundle."""

    provider_name = "openai"

    def __init__(
        self,
        model: str,
        api_key: str | None = None,
        api_key_env: str = "OPENAI_API_KEY",
        base_url: str = "https://api.openai.com/v1",
        timeout: float = 120,
        opener=None,
    ):
        if not model.strip():
            raise ValueError("OpenAI model name cannot be empty")
        self.model = model
        self.model_identifier = f"openai/{model}"
        self.api_key = api_key or os.environ.get(api_key_env)
        if not self.api_key:
            raise ValueError(f"Set the {api_key_env} environment variable to use the OpenAI API")
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        if opener is None:
            import certifi

            # Keep system/custom trust roots and supplement missing Python CAs.
            # This context applies only to OpenAI, never to other providers.
            context = ssl.create_default_context()
            context.load_verify_locations(cafile=certifi.where())
            opener = partial(urlopen, context=context)
        self._opener = opener

    def generate(self, prompt: str, settings: dict[str, Any]) -> str:
        """Send a prompt to the OpenAI Responses API and extract its text."""
        body: dict[str, Any] = {
            "model": self.model,
            "input": prompt,
        }
        if "max_output_tokens" in settings:
            body["max_output_tokens"] = settings["max_output_tokens"]
        if "temperature" in settings:
            body["temperature"] = settings["temperature"]

        request = Request(
            f"{self.base_url}/responses",
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with self._opener(request, timeout=self.timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            # Do not include request headers/body in errors; they may contain secrets.
            raise RuntimeError(f"OpenAI API returned HTTP {exc.code}") from exc
        except (URLError, TimeoutError) as exc:
            reason = exc.reason if isinstance(exc, URLError) else "request timed out"
            raise RuntimeError(f"Could not reach OpenAI API: {reason}") from exc
        except json.JSONDecodeError as exc:
            raise RuntimeError("OpenAI API returned invalid JSON") from exc

        if not isinstance(payload, dict):
            raise RuntimeError("OpenAI API response was not a JSON object")
        # The Responses API returns output items; only include generated text and
        # ignore non-message items such as tool calls or reasoning metadata.
        output_text = payload.get("output_text")
        if isinstance(output_text, str):
            return output_text
        chunks: list[str] = []
        for item in payload.get("output", []):
            if not isinstance(item, dict) or item.get("type") != "message":
                continue
            for content in item.get("content", []):
                if isinstance(content, dict) and content.get("type") == "output_text":
                    text = content.get("text")
                    if isinstance(text, str):
                        chunks.append(text)
        if chunks:
            return "\n".join(chunks)
        raise RuntimeError("OpenAI API response contained no output text")


class GeminiRateLimitError(RuntimeError):
    """Gemini continued to return HTTP 429 after waiting and retrying."""


class GeminiProvider:
    """Text generation through the Gemini Developer API."""

    provider_name = "gemini"

    def __init__(
        self,
        model: str,
        api_key: str | None = None,
        api_key_env: str = "GEMINI_API_KEY",
        timeout: float = 120,
        opener=urlopen,
        requests_per_minute: int = GEMINI_REQUESTS_PER_MINUTE,
    ):
        self.model = model.strip().removeprefix("models/")
        if not self.model:
            raise ValueError("Gemini model name cannot be empty")
        self.model_identifier = f"gemini/{self.model}"
        self.api_key = api_key or os.environ.get(api_key_env)
        if not self.api_key:
            raise ValueError(f"Set the {api_key_env} environment variable to use the Gemini API")
        self.timeout = timeout
        self._opener = opener
        if requests_per_minute < 1:
            raise ValueError("Gemini requests per minute must be positive")
        self.requests_per_minute = requests_per_minute
        self._next_request_at = 0.0

    def _send(self, request: Request) -> Any:
        """Pace Gemini requests and retry rate limits using the server's delay."""
        for attempt in range(GEMINI_RATE_LIMIT_RETRIES + 1):
            delay = self._next_request_at - monotonic()
            if delay > 0:
                sleep(delay)
            self._next_request_at = monotonic() + 60 / self.requests_per_minute
            try:
                with self._opener(request, timeout=self.timeout) as response:
                    return json.loads(response.read().decode("utf-8"))
            except HTTPError as exc:
                exc.close()
                if exc.code != 429:
                    raise RuntimeError(f"Gemini API returned HTTP {exc.code}") from exc
                if attempt == GEMINI_RATE_LIMIT_RETRIES:
                    raise GeminiRateLimitError("Gemini still returned HTTP 429 after waiting and retrying") from exc
                retry_after = exc.headers.get("Retry-After", "") if exc.headers else ""
                # Honor either form of Retry-After, but wait at least the backoff.
                wait = 65 * (attempt + 1)
                if retry_after.isdecimal():
                    wait = max(wait, int(retry_after))
                elif retry_after:
                    try:
                        retry_at = parsedate_to_datetime(retry_after)
                        if retry_at.tzinfo is not None:
                            wait = max(wait, (retry_at - datetime.now(timezone.utc)).total_seconds())
                    except ValueError:
                        pass
                self._next_request_at = max(self._next_request_at, monotonic() + wait)
                print(f"Gemini returned HTTP 429. Waiting {wait:.0f}s before retrying.", file=sys.stderr, flush=True)

    def generate(self, prompt: str, settings: dict[str, Any]) -> str:
        """Send a rate-limited Gemini request and extract its text."""
        config = {}
        if "max_output_tokens" in settings:
            config["maxOutputTokens"] = settings["max_output_tokens"]
        if "temperature" in settings:
            config["temperature"] = settings["temperature"]
        body = {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": config}
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{quote(self.model, safe='')}:generateContent"
        )
        request = Request(
            url,
            data=json.dumps(body).encode("utf-8"),
            headers={"x-goog-api-key": self.api_key, "Content-Type": "application/json"},
            method="POST",
        )
        try:
            payload = self._send(request)
        except (URLError, TimeoutError) as exc:
            raise RuntimeError("Could not reach the Gemini API") from exc
        except json.JSONDecodeError as exc:
            raise RuntimeError("Gemini API returned invalid JSON") from exc

        candidates = payload.get("candidates") if isinstance(payload, dict) else None
        if not isinstance(candidates, list) or not candidates or not isinstance(candidates[0], dict):
            raise RuntimeError("Gemini API response contained no candidate")
        candidate = candidates[0]
        content = candidate.get("content") or {}
        parts = content.get("parts") if isinstance(content, dict) else None
        chunks = [
            part["text"] for part in (parts if isinstance(parts, list) else [])
            if isinstance(part, dict) and not part.get("thought") and isinstance(part.get("text"), str)
        ]
        answer = "".join(chunks)
        if not answer.strip():
            finish_reason = candidate.get("finishReason") or "unknown"
            raise RuntimeError(f"Gemini API response contained no answer text (finish reason: {finish_reason})")
        return answer


def load_resume_responses(
    source: Path, input_provenance, model_identifier, prompt_template, settings, trials_per_question,
):
    """Read successful trials from a completed or rate-limited Gemini run."""
    metadata = json.loads((source / "metadata.json").read_text(encoding="utf-8"))
    if not isinstance(metadata, dict) or not {"run_id", "input_files", "question_ids"} <= metadata.keys():
        raise ValueError("Resume run metadata is incomplete")
    expected = {
        "provider": "gemini",
        "model_identifier": model_identifier,
        "prompt_template": prompt_template,
        "settings": settings,
        "trials_per_question": trials_per_question,
    }
    for field, value in expected.items():
        if metadata.get(field) != value:
            raise ValueError(f"Resume run {field} differs from the current run")
    # Reuse answers only when the run used the same dataset contents and settings.
    if sorted(item["sha256"] for item in metadata["input_files"]) != sorted(
        item["sha256"] for item in input_provenance
    ):
        raise ValueError("Resume run input datasets differ from the current run")

    run_id = metadata["run_id"]
    rows = {}
    seen = set()
    known_ids = set(metadata["question_ids"])
    with (source / "responses.jsonl").open(encoding="utf-8") as responses:
        for line in responses:
            row = json.loads(line)
            if not isinstance(row, dict):
                raise ValueError("Resume run contains an invalid response record")
            question_id, trial = row.get("question_id"), row.get("trial_number")
            key = (question_id, trial)
            if (
                row.get("run_id") != run_id or row.get("model_identifier") != model_identifier
                or question_id not in known_ids or type(trial) is not int
                or not 1 <= trial <= trials_per_question or key in seen
            ):
                raise ValueError("Resume run contains an invalid or duplicate trial")
            seen.add(key)
            response = row.get("model_response")
            if row.get("execution_status") == "success" and isinstance(response, str) and response.strip():
                rows[key] = row
    return run_id, rows


def run_experiment(
    *,
    input_paths: list[str | Path],
    output_path: str | Path,
    metadata_path: str | Path,
    provider: Any,
    run_id: str,
    question_ids: list[str] | None = None,
    trials_per_question: int = 1,
    prompt_template: str = DEFAULT_PROMPT_TEMPLATE,
    settings: dict[str, Any] | None = None,
    retry_policy: str = "no automatic retries",
    progress_callback: Callable[[int, int, str, str], None] | None = None,
    resume_from: Path | None = None,
) -> dict[str, Any]:
    """Run selected questions, saving one response record per attempted trial."""
    if not isinstance(run_id, str) or not run_id.strip():
        raise ValueError("run_id must be a non-empty string")
    if not isinstance(trials_per_question, int) or isinstance(trials_per_question, bool) or trials_per_question < 1:
        raise ValueError("trials_per_question must be a positive integer")
    if prompt_template.count("{question}") != 1:
        raise ValueError("prompt_template must contain {question} exactly once")
    if not getattr(provider, "model_identifier", None):
        raise ValueError("provider must define model_identifier")

    settings = dict(settings or {})
    started_at = _utc_now()
    all_questions, input_provenance = load_questions(input_paths)
    reused = {}
    resumed_run_id = None
    if resume_from is not None:
        resumed_run_id, reused = load_resume_responses(
            resume_from, input_provenance, provider.model_identifier, prompt_template, settings, trials_per_question,
        )
    if question_ids is None:
        selected = all_questions
    else:
        requested_ids = list(question_ids)
        if len(requested_ids) != len(set(requested_ids)):
            raise ValueError("question_ids contains duplicates")
        by_id = {record["question_id"]: record for record in all_questions}
        missing = [question_id for question_id in requested_ids if question_id not in by_id]
        if missing:
            raise ValueError(f"Requested question IDs were not found: {', '.join(missing)}")
        selected = [by_id[question_id] for question_id in requested_ids]

    output = Path(output_path)
    metadata_file = Path(metadata_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    metadata_file.parent.mkdir(parents=True, exist_ok=True)
    if output.exists() or metadata_file.exists():
        raise FileExistsError("Refusing to overwrite existing runner output or metadata")

    failures: list[dict[str, Any]] = []
    attempted = 0
    reused_count = 0
    stopped_for_rate_limit = False
    total_attempts = len(selected) * trials_per_question
    with output.open("x", encoding="utf-8", newline="\n") as sink:
        for question in selected:
            # Only question text enters the prompt; answer keys stay in the dataset.
            prompt = prompt_template.format(question=question["question"])
            for trial_number in range(1, trials_per_question + 1):
                prior = reused.get((question["question_id"], trial_number))
                if prior is not None:
                    # Copy successful prior trials into the new run with provenance.
                    record = {
                        **prior, "run_id": run_id,
                        "reused_from_run_id": prior.get("reused_from_run_id", prior["run_id"]),
                    }
                    sink.write(json.dumps(record, ensure_ascii=False) + "\n")
                    sink.flush()
                    reused_count += 1
                    if progress_callback is not None:
                        progress_callback(attempted + reused_count, total_attempts, question["question_id"], "reused")
                    continue
                if stopped_for_rate_limit:
                    # Do not issue further Gemini requests once retries are exhausted.
                    continue
                attempted += 1
                try:
                    response = provider.generate(prompt, settings)
                    if not isinstance(response, str):
                        raise TypeError("Provider response must be a string")
                    if not response.strip():
                        raise ValueError("Provider returned an empty response")
                    record = {
                        "question_id": question["question_id"],
                        "model_identifier": provider.model_identifier,
                        "model_response": response,
                        "run_id": run_id,
                        "trial_number": trial_number,
                        "execution_status": "success",
                    }
                except Exception as exc:  # Record per-trial provider failures and continue.
                    stopped_for_rate_limit = isinstance(exc, GeminiRateLimitError)
                    record = {
                        "question_id": question["question_id"],
                        "model_identifier": provider.model_identifier,
                        "model_response": None,
                        "run_id": run_id,
                        "trial_number": trial_number,
                        "execution_status": "error",
                    }
                    failures.append({
                        "question_id": question["question_id"],
                        "trial_number": trial_number,
                        "error_type": type(exc).__name__,
                        "error_message": str(exc),
                    })
                sink.write(json.dumps(record, ensure_ascii=False) + "\n")
                sink.flush()
                if progress_callback is not None:
                    progress_callback(
                        attempted + reused_count,
                        total_attempts,
                        question["question_id"],
                        record["execution_status"],
                    )

    provider_name = getattr(provider, "provider_name", "unknown")
    metadata = {
        "run_id": run_id,
        "provider": provider_name,
        "model_identifier": provider.model_identifier,
        "input_files": input_provenance,
        "question_ids": [record["question_id"] for record in selected],
        "trials_per_question": trials_per_question,
        "prompt_template": prompt_template,
        "settings": settings,
        "started_at": started_at,
        "finished_at": _utc_now(),
        "retry_policy": retry_policy,
        "runner_version": OLLAMA_RUNNER_VERSION if provider_name == "ollama" else RUNNER_VERSION,
        "attempted_trials": attempted,
        "failure_count": len(failures),
        "failures": failures,
    }
    if resume_from is not None:
        metadata.update(resumed_from_run_id=resumed_run_id, reused_trials=reused_count)
    if provider_name == "gemini":
        metadata.update(
            requests_per_minute=provider.requests_per_minute,
            retry_policy=f"Up to {GEMINI_RATE_LIMIT_RETRIES} retries on HTTP 429 with backoff",
            stopped_for_rate_limit=stopped_for_rate_limit,
        )
    metadata_file.write_text(json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return metadata


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run prepared questions through an LLM provider.")
    parser.add_argument("--input", action="append", dest="input_paths", help="Input JSONL; repeat for multiple datasets.")
    provider_group = parser.add_mutually_exclusive_group()
    provider_group.add_argument("--provider", choices=("ollama", "openai", "gemini"), default="ollama")
    for provider_name, model_id in HOSTED_MODELS.items():
        provider_group.add_argument(
            f"--{provider_name}", dest="hosted_shortcut", action="store_const", const=provider_name,
            help=f"Use {model_id} by default",
        )
    parser.add_argument("--model", help="Exact model ID; overrides the shortcut's default")
    parser.add_argument("--ollama-url", default="http://localhost:11434")
    parser.add_argument(
        "--api-key", "--api", nargs="?", const="", metavar="KEY",
        help="Hosted API key. Omit the value to enter it at a hidden prompt.",
    )
    parser.add_argument(
        "--api-key-env",
        help="Override the hosted provider's key variable (OPENAI_API_KEY or GEMINI_API_KEY)",
    )
    parser.add_argument("--openai-base-url", default="https://api.openai.com/v1")
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--question-id", action="append", dest="question_ids", help="Limit to an ID; repeat this option.")
    parser.add_argument("--smoke-test", action="store_true", help="Run the six predefined smoke-test questions.")
    parser.add_argument("--trials", type=int, default=1)
    parser.add_argument(
        "--temperature", type=float, default=None,
        help="Sampling temperature when supported (Ollama defaults to 0 if omitted)",
    )
    parser.add_argument(
        "--think", action=argparse.BooleanOptionalAction, default=None,
        help="Enable/disable Ollama model thinking when supported (e.g. Qwen)",
    )
    parser.add_argument("--max-output-tokens", type=int, help="Output limit (4096 for hosted shortcuts, otherwise 512)")
    parser.add_argument("--output-dir", default=None, help="Defaults to results/runs/<run-id>/")
    parser.add_argument("--timeout", type=float, default=600)
    parser.add_argument(
        "--requests-per-minute", type=int,
        help=f"Gemini request rate per process (default {GEMINI_REQUESTS_PER_MINUTE})",
    )
    parser.add_argument(
        "--resume-from", type=Path, metavar="RUN_DIRECTORY",
        help="Reuse successful responses from a prior Gemini run in the new run",
    )
    args = parser.parse_args(argv)
    if args.hosted_shortcut:
        args.provider = args.hosted_shortcut
        if args.model is None:
            args.model = HOSTED_MODELS[args.provider]
    if args.model is None:
        parser.error("--model is required unless you use --openai or --gemini")
    if args.api_key is not None and args.provider == "ollama":
        parser.error("--api-key is only for OpenAI and Gemini")
    if args.provider != "gemini" and (args.resume_from is not None or args.requests_per_minute is not None):
        parser.error("--resume-from and --requests-per-minute are only for Gemini")
    if args.requests_per_minute is not None and args.requests_per_minute < 1:
        parser.error("--requests-per-minute must be positive")
    if args.max_output_tokens is None:
        args.max_output_tokens = 4096 if args.hosted_shortcut else 512
    if args.api_key_env is None:
        args.api_key_env = "GEMINI_API_KEY" if args.provider == "gemini" else "OPENAI_API_KEY"
    if args.question_ids and args.smoke_test:
        parser.error("Use --smoke-test or --question-id, not both")
    return args


def print_gemini_progress(done: int, total: int, question_id: str, status: str) -> None:
    if done == 1 or done % 10 == 0 or done == total or status == "error":
        print(f"Gemini [{done}/{total}] {question_id}: {status}", flush=True)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    run_id = args.run_id or f"{args.provider}-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:6]}"
    output_dir = Path(args.output_dir) if args.output_dir else ROOT / "results" / "runs" / run_id
    input_paths = args.input_paths or [str(path) for path in DEFAULT_INPUT_PATHS]
    question_ids = list(SMOKE_TEST_QUESTION_IDS) if args.smoke_test else args.question_ids
    try:
        progress_callback = None
        api_key = args.api_key
        if api_key == "":
            with warnings.catch_warnings():
                warnings.simplefilter("error", GetPassWarning)
                api_key = getpass(f"Enter {args.api_key_env}: ").strip()
            if not api_key:
                raise ValueError("API key cannot be empty")
        if args.provider == "ollama":
            provider = OllamaProvider(args.model, base_url=args.ollama_url, timeout=args.timeout)
        elif args.provider == "openai":
            provider = OpenAIProvider(
                args.model,
                api_key=api_key,
                api_key_env=args.api_key_env,
                base_url=args.openai_base_url,
                timeout=args.timeout,
            )
        else:
            provider = GeminiProvider(
                args.model, api_key=api_key, api_key_env=args.api_key_env, timeout=args.timeout,
                requests_per_minute=args.requests_per_minute or GEMINI_REQUESTS_PER_MINUTE,
            )
            print(f"Gemini request rate: up to {provider.requests_per_minute} per minute.", flush=True)
            progress_callback = print_gemini_progress
        settings = {"max_output_tokens": args.max_output_tokens}
        if args.temperature is not None:
            settings["temperature"] = args.temperature
        elif args.provider == "ollama":
            settings["temperature"] = 0
        if args.provider == "ollama" and args.think is not None:
            settings["think"] = args.think

        metadata = run_experiment(
            input_paths=input_paths,
            output_path=output_dir / "responses.jsonl",
            metadata_path=output_dir / "metadata.json",
            provider=provider,
            run_id=run_id,
            question_ids=question_ids,
            trials_per_question=args.trials,
            settings=settings,
            progress_callback=progress_callback,
            resume_from=args.resume_from,
        )
    except (EOFError, GetPassWarning):
        print(f"Runner failed: Use a terminal or set {args.api_key_env}", file=sys.stderr)
        return 2
    except (ValueError, FileExistsError, OSError, RuntimeError) as exc:
        print(f"Runner failed: {exc}", file=sys.stderr)
        return 2
    reused_trials = metadata.get("reused_trials", 0)
    reused_summary = f", {reused_trials} prior successes reused" if reused_trials else ""
    print(f"Run {run_id}: {metadata['attempted_trials']} trials, {metadata['failure_count']} failures{reused_summary}")
    print(f"Responses: {output_dir / 'responses.jsonl'}")
    print(f"Metadata: {output_dir / 'metadata.json'}")
    if metadata.get("stopped_for_rate_limit"):
        print("Gemini quota still blocked requests. Use --resume-from with this run after quota is available.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
