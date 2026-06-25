"""
Tests for council-of-claude deliberation engine.
Uses respx to mock OpenRouter API calls.
"""

import asyncio
import json
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest
import respx
import httpx

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))


MOCK_STAGE1_RESPONSE = {
    "choices": [{"message": {"content": "This is my independent perspective on the question."}}],
    "usage": {"prompt_tokens": 100, "completion_tokens": 200, "total_tokens": 300},
}

MOCK_STAGE2_RESPONSE = {
    "choices": [
        {
            "message": {
                "content": (
                    "Response A: ADOPT — Strong framing of the core tradeoff.\n"
                    "Response B: CHALLENGE — Ignores scalability concerns.\n"
                    "Response C: MERGE — Good point about cost, combining with my view.\n\n"
                    "UPDATED POSITION: After reviewing all perspectives, I maintain that..."
                )
            }
        }
    ],
    "usage": {"prompt_tokens": 500, "completion_tokens": 300, "total_tokens": 800},
}

MOCK_STAGE3_RESPONSE = {
    "choices": [
        {
            "message": {
                "content": (
                    "## Recommendation\nUse PostgreSQL for the event store.\n\n"
                    "## Consensus\nAll models agreed on ACID compliance as non-negotiable.\n\n"
                    "## Dissent\nResponse B argued for DynamoDB's scaling model.\n\n"
                    "## Preserved Gems\nThe suggestion to use CDC for read projections.\n\n"
                    "## Confidence\n0.85"
                )
            }
        }
    ],
    "usage": {"prompt_tokens": 1000, "completion_tokens": 400, "total_tokens": 1400},
}


@pytest.fixture
def mock_env(tmp_path):
    chronicle_path = tmp_path / "chronicle.md"
    env = {
        "OPENROUTER_API_KEY": "sk-test-fake-key",
        "COUNCIL_CHRONICLE_PATH": str(chronicle_path),
    }
    with patch.dict(os.environ, env):
        yield {"chronicle_path": chronicle_path}


@pytest.fixture
def mock_openrouter():
    with respx.mock(base_url="https://openrouter.ai/api/v1") as router:
        yield router


class TestStage1:
    """Stage 1: Independent perspectives — parallel, no crosstalk."""

    @pytest.mark.asyncio
    async def test_queries_n_models_in_parallel(self, mock_env, mock_openrouter):
        mock_openrouter.post("/chat/completions").respond(
            200, json=MOCK_STAGE1_RESPONSE
        )

        from council import run_stage1

        results = await run_stage1(
            question="Should we use Postgres or DynamoDB?",
            context="Event sourcing system, 10k events/sec",
            models=["model-a", "model-b", "model-c"],
            mode="council",
        )

        assert len(results) == 3
        assert mock_openrouter.calls.call_count == 3

    @pytest.mark.asyncio
    async def test_each_model_gets_persona_prompt(self, mock_env, mock_openrouter):
        calls_received = []

        def capture_request(request):
            body = json.loads(request.content)
            calls_received.append(body)
            return httpx.Response(200, json=MOCK_STAGE1_RESPONSE)

        mock_openrouter.post("/chat/completions").mock(side_effect=capture_request)

        from council import run_stage1

        await run_stage1(
            question="Test question",
            context="",
            models=["model-a", "model-b", "model-c", "model-d"],
            mode="council",
        )

        system_prompts = [c["messages"][0]["content"] for c in calls_received]
        assert len(set(system_prompts)) == 4, "Each model must get a unique persona prompt"

    @pytest.mark.asyncio
    async def test_handles_model_timeout_gracefully(self, mock_env, mock_openrouter):
        call_count = [0]

        def sometimes_timeout(request):
            call_count[0] += 1
            if call_count[0] == 2:
                raise httpx.ReadTimeout("Timed out")
            return httpx.Response(200, json=MOCK_STAGE1_RESPONSE)

        mock_openrouter.post("/chat/completions").mock(side_effect=sometimes_timeout)

        from council import run_stage1

        results = await run_stage1(
            question="Test",
            context="",
            models=["model-a", "model-b", "model-c"],
            mode="council",
        )

        non_none = [r for r in results if r is not None]
        assert len(non_none) == 2, "Should continue with remaining models on timeout"


class TestStage2:
    """Stage 2: Cross-pollination with convergence tags."""

    @pytest.mark.asyncio
    async def test_anonymizes_stage1_outputs(self, mock_env, mock_openrouter):
        calls_received = []

        def capture_request(request):
            body = json.loads(request.content)
            calls_received.append(body)
            return httpx.Response(200, json=MOCK_STAGE2_RESPONSE)

        mock_openrouter.post("/chat/completions").mock(side_effect=capture_request)

        from council import run_stage2

        stage1_results = [
            {"model": "anthropic/claude-sonnet-4.6", "content": "Use Postgres."},
            {"model": "openai/gpt-5.4", "content": "Use DynamoDB."},
            {"model": "google/gemini-3.1-pro-preview", "content": "Hybrid approach."},
        ]

        await run_stage2(
            stage1_results=stage1_results,
            models=["model-a", "model-b", "model-c"],
            mode="council",
        )

        for call in calls_received:
            user_msg = call["messages"][-1]["content"]
            assert "anthropic" not in user_msg.lower()
            assert "openai" not in user_msg.lower()
            assert "gemini" not in user_msg.lower()
            assert "Response A" in user_msg or "Response B" in user_msg

    @pytest.mark.asyncio
    async def test_parses_convergence_tags(self, mock_env, mock_openrouter):
        mock_openrouter.post("/chat/completions").respond(
            200, json=MOCK_STAGE2_RESPONSE
        )

        from council import run_stage2, parse_convergence_tags

        stage1_results = [
            {"model": "model-a", "content": "Position A"},
            {"model": "model-b", "content": "Position B"},
            {"model": "model-c", "content": "Position C"},
        ]

        results = await run_stage2(
            stage1_results=stage1_results,
            models=["model-a", "model-b", "model-c"],
            mode="council",
        )

        for result in results:
            if result is not None:
                tags = parse_convergence_tags(result["content"])
                assert any(
                    tag in tags for tag in ["ADOPT", "MERGE", "DEFEND", "CHALLENGE"]
                ), "Stage 2 response must contain at least one convergence tag"


class TestStage3:
    """Stage 3: Chairman synthesis."""

    @pytest.mark.asyncio
    async def test_chairman_receives_all_stages(self, mock_env, mock_openrouter):
        calls_received = []

        def capture_request(request):
            body = json.loads(request.content)
            calls_received.append(body)
            return httpx.Response(200, json=MOCK_STAGE3_RESPONSE)

        mock_openrouter.post("/chat/completions").mock(side_effect=capture_request)

        from council import run_stage3

        stage1_results = [{"model": "m1", "content": "Stage 1 output"}]
        stage2_results = [{"model": "m1", "content": "Stage 2 output with ADOPT tags"}]

        await run_stage3(
            stage1_results=stage1_results,
            stage2_results=stage2_results,
            question="Test question",
        )

        chairman_prompt = calls_received[0]["messages"][-1]["content"]
        assert "Stage 1" in chairman_prompt or "stage 1" in chairman_prompt.lower()
        assert "Stage 2" in chairman_prompt or "stage 2" in chairman_prompt.lower()

    @pytest.mark.asyncio
    async def test_synthesis_contains_required_sections(self, mock_env, mock_openrouter):
        mock_openrouter.post("/chat/completions").respond(
            200, json=MOCK_STAGE3_RESPONSE
        )

        from council import run_stage3

        result = await run_stage3(
            stage1_results=[{"model": "m1", "content": "Output"}],
            stage2_results=[{"model": "m1", "content": "ADOPT — good"}],
            question="Test",
        )

        content = result["content"]
        assert "Recommendation" in content
        assert "Consensus" in content
        assert "Dissent" in content
        assert "Confidence" in content


class TestEndToEnd:
    """Full pipeline: question → Illuminated Minutes."""

    @pytest.mark.asyncio
    async def test_full_deliberation_produces_valid_output(self, mock_env, mock_openrouter):
        call_count = [0]

        def route_by_stage(request):
            call_count[0] += 1
            body = json.loads(request.content)
            user_msg = body["messages"][-1]["content"]

            if "Response A" in user_msg or "Response B" in user_msg:
                return httpx.Response(200, json=MOCK_STAGE2_RESPONSE)
            elif "Stage 1" in user_msg or "Stage 2" in user_msg:
                return httpx.Response(200, json=MOCK_STAGE3_RESPONSE)
            else:
                return httpx.Response(200, json=MOCK_STAGE1_RESPONSE)

        mock_openrouter.post("/chat/completions").mock(side_effect=route_by_stage)

        from council import run_deliberation

        output = await run_deliberation(
            question="Should we use Postgres or DynamoDB?",
            context="Event sourcing, 10k events/sec",
            mode="council",
            models=["model-a", "model-b", "model-c"],
            complexity="full",
        )

        assert "# Council Deliberation" in output
        assert "Stage 1" in output
        assert "Stage 2" in output
        assert "Synthesis" in output
        assert "Confidence" in output

    @pytest.mark.asyncio
    async def test_appends_to_chronicle(self, mock_env, mock_openrouter):
        mock_openrouter.post("/chat/completions").respond(
            200, json=MOCK_STAGE1_RESPONSE
        )
        mock_openrouter.post("/chat/completions").respond(
            200, json=MOCK_STAGE2_RESPONSE
        )
        mock_openrouter.post("/chat/completions").respond(
            200, json=MOCK_STAGE3_RESPONSE
        )

        def route_by_stage(request):
            body = json.loads(request.content)
            user_msg = body["messages"][-1]["content"]
            if "Response A" in user_msg or "Response B" in user_msg:
                return httpx.Response(200, json=MOCK_STAGE2_RESPONSE)
            elif "Stage 1" in user_msg or "Stage 2" in user_msg:
                return httpx.Response(200, json=MOCK_STAGE3_RESPONSE)
            else:
                return httpx.Response(200, json=MOCK_STAGE1_RESPONSE)

        mock_openrouter.post("/chat/completions").mock(side_effect=route_by_stage)

        from council import run_deliberation

        await run_deliberation(
            question="Chronicle test",
            context="",
            mode="council",
            models=["model-a", "model-b"],
            complexity="full",
        )

        chronicle = Path(mock_env["chronicle_path"])
        assert chronicle.exists(), "Chronicle file must be created"
        content = chronicle.read_text()
        assert "Chronicle test" in content


class TestConfig:
    """Configuration and CLI behavior."""

    def test_reads_models_from_env(self, mock_env):
        with patch.dict(os.environ, {"COUNCIL_MODELS": "model-x,model-y,model-z"}):
            from council import get_models

            models = get_models(complexity="full")
            assert models == ["model-x", "model-y", "model-z"]

    def test_default_models_when_no_env(self, mock_env):
        env = os.environ.copy()
        env.pop("COUNCIL_MODELS", None)
        with patch.dict(os.environ, env, clear=True):
            with patch.dict(os.environ, {"OPENROUTER_API_KEY": "test"}):
                from council import get_models, FRONTIER_MODELS

                models = get_models(complexity="full")
                assert models == FRONTIER_MODELS

    def test_check_flag_validates_api_key(self, mock_env, mock_openrouter):
        mock_openrouter.get("/models").respond(200, json={"data": [{"id": "model-a"}]})

        from council import check_setup

        result = asyncio.run(check_setup())
        assert result is True


class TestModes:
    """Persona mode selection."""

    def test_council_mode_assigns_correct_personas(self):
        from council import get_personas

        personas = get_personas("council")
        names = [p["name"] for p in personas]
        assert "Reframer" in names
        assert "Devil's Advocate" in names
        assert "Dreamer" in names
        assert "Operator" in names

    def test_braintrust_mode_assigns_correct_personas(self):
        from council import get_personas

        personas = get_personas("braintrust")
        names = [p["name"] for p in personas]
        assert "Builder" in names
        assert "Skeptic" in names

    def test_researcher_mode_assigns_correct_personas(self):
        from council import get_personas

        personas = get_personas("researcher")
        names = [p["name"] for p in personas]
        assert "Methodologist" in names
        assert "Domain Expert" in names

    def test_general_mode_assigns_correct_personas(self):
        from council import get_personas

        personas = get_personas("general")
        names = [p["name"] for p in personas]
        assert "Pragmatist" in names
        assert "Architect" in names


class TestConvergenceParsing:
    """ADOPT/MERGE/DEFEND/CHALLENGE tag parsing."""

    def test_parses_all_tag_types(self):
        from council import parse_convergence_tags

        text = (
            "Response A: ADOPT — Great insight on caching.\n"
            "Response B: DEFEND — My position is stronger here.\n"
            "Response C: MERGE — Combining their cost analysis with my approach.\n"
            "Response D: CHALLENGE — Fundamentally flawed assumption about scale.\n"
        )

        tags = parse_convergence_tags(text)
        assert "ADOPT" in tags
        assert "DEFEND" in tags
        assert "MERGE" in tags
        assert "CHALLENGE" in tags

    def test_handles_missing_tags_gracefully(self):
        from council import parse_convergence_tags

        text = "I think all responses make valid points. No strong disagreements."
        tags = parse_convergence_tags(text)
        assert isinstance(tags, dict)


class TestOutputFormat:
    """Illuminated Minutes Markdown structure."""

    @pytest.mark.asyncio
    async def test_output_is_valid_markdown(self, mock_env, mock_openrouter):
        def route_by_stage(request):
            body = json.loads(request.content)
            user_msg = body["messages"][-1]["content"]
            if "Response A" in user_msg or "Response B" in user_msg:
                return httpx.Response(200, json=MOCK_STAGE2_RESPONSE)
            elif "Stage 1" in user_msg or "Stage 2" in user_msg:
                return httpx.Response(200, json=MOCK_STAGE3_RESPONSE)
            else:
                return httpx.Response(200, json=MOCK_STAGE1_RESPONSE)

        mock_openrouter.post("/chat/completions").mock(side_effect=route_by_stage)

        from council import run_deliberation

        output = await run_deliberation(
            question="Format test",
            context="",
            mode="council",
            models=["model-a", "model-b"],
            complexity="full",
        )

        assert output.startswith("#")
        assert "---" in output
        lines = output.split("\n")
        headers = [l for l in lines if l.startswith("#")]
        assert len(headers) >= 3, "Must have multiple Markdown headers"
