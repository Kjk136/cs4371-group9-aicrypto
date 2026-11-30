"""Run question records through Ollama, OpenAI, or Gemini."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from getpass import GetPassWarning, getpass
import hashlib
import json
import os
from pathlib import Path
import sys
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
RUNNER_VERSION = "0.4.0"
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
    """Minimal OpenAI Responses API client using the standard library."""

    provider_name = "openai"

    def __init__(
        self,
        model: str,
        api_key: str | None = None,
        api_key_env: str = "OPENAI_API_KEY",
        base_url: str = "https://api.openai.com/v1",
        timeout: float = 120,
        opener=urlopen,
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
        self._opener = opener

    def generate(self, prompt: str, settings: dict[str, Any]) -> str:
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

    def generate(self, prompt: str, settings: dict[str, Any]) -> str:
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
            with self._opener(request, timeout=self.timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            raise RuntimeError(f"Gemini API returned HTTP {exc.code}") from exc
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
    total_attempts = len(selected) * trials_per_question
    with output.open("x", encoding="utf-8", newline="\n") as sink:
        for question in selected:
            prompt = prompt_template.format(question=question["question"])
            for trial_number in range(1, trials_per_question + 1):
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
                        attempted,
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
    args = parser.parse_args(argv)
    if args.hosted_shortcut:
        args.provider = args.hosted_shortcut
        if args.model is None:
            args.model = HOSTED_MODELS[args.provider]
    if args.model is None:
        parser.error("--model is required unless you use --openai or --gemini")
    if args.api_key is not None and args.provider == "ollama":
        parser.error("--api-key is only for OpenAI and Gemini")
    if args.max_output_tokens is None:
        args.max_output_tokens = 4096 if args.hosted_shortcut else 512
    if args.api_key_env is None:
        args.api_key_env = "GEMINI_API_KEY" if args.provider == "gemini" else "OPENAI_API_KEY"
    if args.question_ids and args.smoke_test:
        parser.error("Use --smoke-test or --question-id, not both")
    return args


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    run_id = args.run_id or f"{args.provider}-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:6]}"
    output_dir = Path(args.output_dir) if args.output_dir else ROOT / "results" / "runs" / run_id
    input_paths = args.input_paths or [str(path) for path in DEFAULT_INPUT_PATHS]
    question_ids = list(SMOKE_TEST_QUESTION_IDS) if args.smoke_test else args.question_ids
    try:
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
            )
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
        )
    except (EOFError, GetPassWarning):
        print(f"Runner failed: Use a terminal or set {args.api_key_env}", file=sys.stderr)
        return 2
    except (ValueError, FileExistsError, OSError, RuntimeError) as exc:
        print(f"Runner failed: {exc}", file=sys.stderr)
        return 2
    print(f"Run {run_id}: {metadata['attempted_trials']} trials, {metadata['failure_count']} failures")
    print(f"Responses: {output_dir / 'responses.jsonl'}")
    print(f"Metadata: {output_dir / 'metadata.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
