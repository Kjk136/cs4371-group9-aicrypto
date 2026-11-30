"""Software-only tests for the Role 2 runner; provider calls are faked."""

from io import BytesIO
import json
import os
import ssl
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

from experiment.run import (
    GeminiProvider,
    GeminiRateLimitError,
    OllamaProvider,
    OpenAIProvider,
    SMOKE_TEST_QUESTION_IDS,
    _parse_args,
    main,
    run_experiment,
)


ROOT = Path(__file__).resolve().parents[1]
DATA_FILES = [
    ROOT / "data" / "prepared" / "crypto_development.jsonl",
    ROOT / "data" / "prepared" / "gsm8k_development.jsonl",
]


class FakeProvider:
    """Records exactly what the runner sends without contacting a model."""

    provider_name = "fake"
    model_identifier = "fake/test-model"

    def __init__(self, responses=None, fail_on_call=None):
        self.responses = responses or []
        self.fail_on_call = fail_on_call
        self.prompts = []

    def generate(self, prompt, settings):
        self.prompts.append(prompt)
        call_number = len(self.prompts)
        if call_number == self.fail_on_call:
            raise RuntimeError("simulated provider failure")
        return self.responses[call_number - 1] if self.responses else "Final answer: 0"


class ExperimentRunnerTests(unittest.TestCase):
    def run_in_temp(self, provider, **overrides):
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        root = Path(temp_dir.name)
        output_path = root / "responses.jsonl"
        metadata_path = root / "metadata.json"
        options = {
            "input_paths": DATA_FILES,
            "output_path": output_path,
            "metadata_path": metadata_path,
            "provider": provider,
            "run_id": "test-run-001",
            "question_ids": list(SMOKE_TEST_QUESTION_IDS),
            "trials_per_question": 1,
            "prompt_template": "Solve the problem. Return a final answer.\n\n{question}",
            "settings": {"temperature": 0, "max_output_tokens": 128},
        }
        options.update(overrides)
        run_experiment(**options)
        return output_path, metadata_path

    def test_selects_explicit_six_question_ids_across_both_datasets(self):
        provider = FakeProvider()
        output_path, _ = self.run_in_temp(provider)

        records = [json.loads(line) for line in output_path.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(records), 6)
        self.assertEqual(
            {record["question_id"] for record in records},
            set(SMOKE_TEST_QUESTION_IDS),
        )
        self.assertEqual(len(provider.prompts), 6)

    def test_prompts_contain_question_but_no_answer_or_study_metadata(self):
        provider = FakeProvider()
        self.run_in_temp(provider)
        source_rows = {}
        for path in DATA_FILES:
            for line in path.read_text(encoding="utf-8").splitlines():
                row = json.loads(line)
                if row["question_id"] in SMOKE_TEST_QUESTION_IDS:
                    source_rows[row["question_id"]] = row

        self.assertEqual(len(provider.prompts), 6)
        for question_id, row in source_rows.items():
            matching = [prompt for prompt in provider.prompts if row["question"] in prompt]
            self.assertEqual(len(matching), 1, question_id)
            prompt = matching[0]
            self.assertEqual(
                prompt,
                "Solve the problem. Return a final answer.\n\n" + row["question"],
                question_id,
            )

    def test_success_records_follow_runner_contract(self):
        provider = FakeProvider()
        output_path, _ = self.run_in_temp(provider)

        records = [json.loads(line) for line in output_path.read_text(encoding="utf-8").splitlines()]
        required_fields = {
            "question_id", "model_identifier", "model_response",
            "run_id", "trial_number", "execution_status",
        }
        self.assertEqual(len(records), 6)
        for record in records:
            self.assertTrue(required_fields <= record.keys())
            self.assertEqual(record["model_identifier"], "fake/test-model")
            self.assertEqual(record["run_id"], "test-run-001")
            self.assertEqual(record["trial_number"], 1)
            self.assertEqual(record["execution_status"], "success")
            self.assertEqual(record["model_response"], "Final answer: 0")

    def test_provider_failure_is_recorded_as_error_and_other_trials_continue(self):
        provider = FakeProvider(fail_on_call=2)
        output_path, _ = self.run_in_temp(provider)

        records = [json.loads(line) for line in output_path.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(records), 6)
        failed = [record for record in records if record["execution_status"] == "error"]
        self.assertEqual(len(failed), 1)
        self.assertIsNone(failed[0]["model_response"])
        self.assertEqual(failed[0]["trial_number"], 1)
        self.assertTrue(all(record["execution_status"] in {"success", "error"} for record in records))

    def test_empty_provider_response_is_recorded_as_error(self):
        provider = FakeProvider(responses=["answer", "", "answer", "answer", "answer", "answer"])
        output_path, metadata_path = self.run_in_temp(provider)

        records = [json.loads(line) for line in output_path.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(records[1]["execution_status"], "error")
        self.assertIsNone(records[1]["model_response"])
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        self.assertEqual(metadata["failure_count"], 1)
        self.assertEqual(metadata["failures"][0]["error_message"], "Provider returned an empty response")

    def test_run_metadata_records_configuration_and_question_selection(self):
        provider = FakeProvider()
        _, metadata_path = self.run_in_temp(provider)

        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        self.assertEqual(metadata["run_id"], "test-run-001")
        self.assertEqual(metadata["provider"], "fake")
        self.assertEqual(metadata["model_identifier"], "fake/test-model")
        self.assertEqual(metadata["question_ids"], list(SMOKE_TEST_QUESTION_IDS))
        self.assertEqual(metadata["trials_per_question"], 1)
        self.assertEqual(metadata["prompt_template"], "Solve the problem. Return a final answer.\n\n{question}")
        self.assertEqual(metadata["settings"], {"temperature": 0, "max_output_tokens": 128})
        self.assertTrue(metadata["started_at"])
        self.assertTrue(metadata["finished_at"])

    def test_multiple_trials_have_unique_question_trial_identities(self):
        provider = FakeProvider()
        output_path, _ = self.run_in_temp(provider, trials_per_question=2)

        records = [json.loads(line) for line in output_path.read_text(encoding="utf-8").splitlines()]
        identities = [
            (r["run_id"], r["question_id"], r["model_identifier"], r["trial_number"])
            for r in records
        ]
        self.assertEqual(len(records), 12)
        self.assertEqual(len(set(identities)), 12)
        self.assertEqual({r["trial_number"] for r in records}, {1, 2})


class OpenAIProviderTests(unittest.TestCase):
    def test_default_opener_uses_verified_ca_context_without_global_changes(self):
        environment = dict(os.environ)
        default_https_context = ssl._create_default_https_context
        with patch("experiment.run.urlopen", return_value=BytesIO(
            b'{"output_text":"Final answer: 42"}'
        )) as opener:
            provider = OpenAIProvider("test-model", api_key="test-secret")
            self.assertEqual(provider.generate("Question", {}), "Final answer: 42")
        context = opener.call_args.kwargs["context"]
        self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(context.check_hostname)
        self.assertGreater(context.cert_store_stats()["x509_ca"], 0)
        self.assertEqual(dict(os.environ), environment)
        self.assertIs(ssl._create_default_https_context, default_https_context)

    def test_cli_accepts_openai_provider_configuration(self):
        args = _parse_args([
            "--provider", "openai", "--model", "test-model",
            "--smoke-test", "--run-id", "api-smoke-test",
        ])
        self.assertEqual(args.provider, "openai")
        self.assertEqual(args.model, "test-model")
        self.assertEqual(args.api_key_env, "OPENAI_API_KEY")

    def test_sends_responses_request_and_parses_text_without_real_api_call(self):
        captured = {}

        class FakeHTTPResponse:
            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def read(self):
                return json.dumps({
                    "output": [{
                        "type": "message",
                        "content": [{"type": "output_text", "text": "Final answer: 42"}],
                    }]
                }).encode("utf-8")

        def fake_opener(request, timeout):
            captured["url"] = request.full_url
            captured["headers"] = request.headers
            captured["body"] = json.loads(request.data.decode("utf-8"))
            captured["timeout"] = timeout
            return FakeHTTPResponse()

        provider = OpenAIProvider("test-model", api_key="test-secret", opener=fake_opener)
        result = provider.generate("Question prompt", {"temperature": 0, "max_output_tokens": 128})

        self.assertEqual(result, "Final answer: 42")
        self.assertEqual(captured["url"], "https://api.openai.com/v1/responses")
        self.assertEqual(captured["headers"]["Authorization"], "Bearer test-secret")
        self.assertEqual(captured["body"], {
            "model": "test-model",
            "input": "Question prompt",
            "temperature": 0,
            "max_output_tokens": 128,
        })
        self.assertEqual(provider.model_identifier, "openai/test-model")


class GeminiProviderTests(unittest.TestCase):
    def test_spaces_requests_and_retries_429_after_retry_after_delay(self):
        now = 100.0
        starts = []

        def fake_sleep(delay):
            nonlocal now
            now += delay

        def fake_opener(request, timeout):
            starts.append(now)
            if len(starts) == 2:
                raise HTTPError(request.full_url, 429, "rate limited", {"Retry-After": "75"}, None)
            return BytesIO(b'{"candidates":[{"content":{"parts":[{"text":"Final answer: 4"}]}}]}')

        provider = GeminiProvider("test-model", api_key="test-secret", opener=fake_opener)
        with patch("experiment.run.monotonic", side_effect=lambda: now), patch("experiment.run.sleep", fake_sleep):
            self.assertEqual(provider.generate("A", {}), "Final answer: 4")
            self.assertEqual(provider.generate("B", {}), "Final answer: 4")
        self.assertEqual(starts, [100.0, 105.0, 180.0])

    def test_resume_reuses_successes_and_preserves_them_if_quota_stops_retry(self):
        provider = GeminiProvider("test-model", api_key="test-secret")
        with tempfile.TemporaryDirectory() as directory:
            source, result = (Path(directory) / name for name in ("source", "result"))
            options = {
                "input_paths": DATA_FILES,
                "provider": provider,
                "question_ids": list(SMOKE_TEST_QUESTION_IDS),
            }
            with patch.object(provider, "generate", side_effect=[
                "Final answer: 1", RuntimeError("old failure"), "Final answer: 3",
                "Final answer: 4", "Final answer: 5", "Final answer: 6",
            ]):
                run_experiment(
                    **options, run_id="source", output_path=source / "responses.jsonl",
                    metadata_path=source / "metadata.json",
                )
            with patch.object(provider, "generate", side_effect=GeminiRateLimitError("quota blocked")) as generate:
                metadata = run_experiment(
                    **options, run_id="result", output_path=result / "responses.jsonl",
                    metadata_path=result / "metadata.json", resume_from=source,
                )
            rows = [json.loads(line) for line in (result / "responses.jsonl").read_text().splitlines()]
        generate.assert_called_once()
        self.assertEqual(len(rows), 6)
        self.assertEqual(rows[1]["execution_status"], "error")
        self.assertEqual(rows[-1]["reused_from_run_id"], "source")
        self.assertEqual({row["run_id"] for row in rows}, {"result"})
        self.assertEqual(metadata["reused_trials"], 5)
        self.assertTrue(metadata["stopped_for_rate_limit"])

    def test_cli_writes_shared_response_format_using_gemini_key(self):
        provider = GeminiProvider("test-model", api_key="test-secret")
        with tempfile.TemporaryDirectory() as directory:
            with (
                patch("experiment.run.GeminiProvider", return_value=provider) as factory,
                patch.object(provider, "generate", return_value="Final answer: 4"),
            ):
                result = main([
                    "--provider", "gemini", "--model", "test-model", "--smoke-test",
                    "--run-id", "gemini-test", "--output-dir", directory,
                ])
            records = [
                json.loads(line)
                for line in (Path(directory) / "responses.jsonl").read_text().splitlines()
            ]
        self.assertEqual(result, 0)
        factory.assert_called_once_with(
            "test-model", api_key=None, api_key_env="GEMINI_API_KEY", timeout=600, requests_per_minute=12,
        )
        self.assertEqual([row["question_id"] for row in records], list(SMOKE_TEST_QUESTION_IDS))
        self.assertEqual({row["model_identifier"] for row in records}, {"gemini/test-model"})

    def test_sends_only_prompt_and_generation_config_and_reads_visible_text(self):
        def fake_opener(request, timeout):
            self.assertEqual(
                request.full_url,
                "https://generativelanguage.googleapis.com/v1beta/models/test-model:generateContent",
            )
            self.assertEqual(request.get_header("X-goog-api-key"), "test-secret")
            self.assertEqual(json.loads(request.data), {
                "contents": [{"parts": [{"text": "Question prompt"}]}],
                "generationConfig": {"maxOutputTokens": 128, "temperature": 0},
            })
            return BytesIO(json.dumps({"candidates": [{"content": {"parts": [
                {"text": "hidden", "thought": True},
                {"text": "Final answer: "},
                {"text": "42"},
            ]}}]}).encode("utf-8"))

        with patch.dict("os.environ", {"GEMINI_API_KEY": "test-secret"}):
            provider = GeminiProvider("models/test-model", opener=fake_opener)
        answer = provider.generate("Question prompt", {"max_output_tokens": 128, "temperature": 0})
        self.assertEqual(answer, "Final answer: 42")


class HostedShortcutTests(unittest.TestCase):
    def test_openai_prompts_for_key_and_uses_suggested_defaults(self):
        provider = OpenAIProvider("gpt-6.1-terra", api_key="test-secret")
        with tempfile.TemporaryDirectory() as directory:
            with (
                patch("experiment.run.getpass", return_value="test-secret") as prompt,
                patch("experiment.run.OpenAIProvider", return_value=provider) as factory,
                patch.object(provider, "generate", return_value="Final answer: 4"),
            ):
                result = main(["--openai", "--api-key", "--smoke-test", "--output-dir", directory])
            metadata_text = (Path(directory) / "metadata.json").read_text()
            responses_text = (Path(directory) / "responses.jsonl").read_text()
        self.assertEqual(result, 0)
        prompt.assert_called_once_with("Enter OPENAI_API_KEY: ")
        self.assertEqual(factory.call_args.args, ("gpt-6.1-terra",))
        self.assertEqual(factory.call_args.kwargs["api_key"], "test-secret")
        self.assertEqual(json.loads(metadata_text)["settings"], {"max_output_tokens": 4096})
        self.assertNotIn("test-secret", metadata_text + responses_text)

    def test_gemini_accepts_inline_key_and_optional_model_override(self):
        args = _parse_args(["--gemini", "--api", "test-secret"])
        self.assertEqual(args.provider, "gemini")
        self.assertEqual(args.model, "gemini-3.5-flash-lite")
        self.assertEqual(args.api_key, "test-secret")
        self.assertEqual(args.api_key_env, "GEMINI_API_KEY")
        override = _parse_args(["--gemini", "--model", "another-model", "--max-output-tokens", "2048"])
        self.assertEqual(override.model, "another-model")
        self.assertEqual(override.max_output_tokens, 2048)


class OllamaProviderTests(unittest.TestCase):
    def test_existing_ollama_cli_preserves_settings_without_key_prompt(self):
        provider = OllamaProvider("qwen3.5:9b")
        with tempfile.TemporaryDirectory() as directory:
            with (
                patch("experiment.run.OllamaProvider", return_value=provider),
                patch("experiment.run.getpass") as prompt,
                patch.object(provider, "generate", return_value="Final answer: 4") as generate,
            ):
                result = main([
                    "--provider", "ollama", "--model", "qwen3.5:9b", "--no-think",
                    "--smoke-test", "--output-dir", directory,
                ])
            metadata = json.loads((Path(directory) / "metadata.json").read_text())
        self.assertEqual(result, 0)
        prompt.assert_not_called()
        self.assertEqual(generate.call_count, 6)
        self.assertEqual(metadata["settings"], {"temperature": 0, "max_output_tokens": 512, "think": False})
        self.assertEqual(metadata["runner_version"], "0.2.0")

    def test_can_disable_thinking_for_supported_models(self):
        captured = {}

        class FakeHTTPResponse:
            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def read(self):
                return b'{"response":"Final answer: 4"}'

        def fake_opener(request, timeout):
            captured["body"] = json.loads(request.data.decode("utf-8"))
            return FakeHTTPResponse()

        provider = OllamaProvider("qwen3.5:9b", opener=fake_opener)
        result = provider.generate("What is 2+2?", {"temperature": 0, "think": False})

        self.assertEqual(result, "Final answer: 4")
        self.assertIs(captured["body"]["think"], False)

    def test_cli_supports_explicit_thinking_setting(self):
        args = _parse_args(["--provider", "ollama", "--model", "qwen3.5:9b", "--no-think"])
        self.assertIs(args.think, False)

    def test_reads_key_from_configured_environment_variable(self):
        with patch.dict("os.environ", {"TEST_OPENAI_KEY": "environment-secret"}):
            provider = OpenAIProvider("test-model", api_key_env="TEST_OPENAI_KEY")
        self.assertEqual(provider.api_key, "environment-secret")

    def test_missing_key_fails_before_any_request(self):
        with patch.dict("os.environ", {}, clear=True):
            with self.assertRaisesRegex(ValueError, "OPENAI_API_KEY"):
                OpenAIProvider("test-model")


if __name__ == "__main__":
    unittest.main()
