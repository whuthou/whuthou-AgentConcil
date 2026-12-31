from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from council.persona_compiler import compile_session  # noqa: E402
from council.persona_registry import (  # noqa: E402
    PersonaRegistry,
    ProceduralRoleRegistry,
    load_session_brief,
)
from council.persona_render import render_persona_md, render_session_roster  # noqa: E402
from council.persona_research import (  # noqa: E402
    build_research_spec,
    merge_dossier,
    validate_persona_card,
)
from council.persona_schema import (  # noqa: E402
    DossierQuote,
    PersonaDossier,
    PersonaRequest,
    PersonaResearchSpec,
)


class PersonaLibraryTests(unittest.TestCase):
    def test_library_loads_and_validates(self) -> None:
        registry = PersonaRegistry()
        self.assertEqual(registry.errors, [])
        self.assertEqual(set(registry.keys()), {"hamilton", "lincoln", "mandela"})
        for card in registry.list():
            report = validate_persona_card(card)
            self.assertTrue(report.ok, f"{card.id}: {report.render()}")
            self.assertGreaterEqual(len(card.source_canon), 5)
            self.assertTrue(card.disclaimer)
            self.assertTrue(card.decision_heuristics.questions)

    def test_lincoln_has_sources_and_fidelity(self) -> None:
        card = PersonaRegistry().get("lincoln")
        self.assertIn("s1", card.source_ids())
        self.assertIn("s6", card.source_ids())
        self.assertTrue(card.quotes)
        self.assertTrue(card.fidelity.contested)
        self.assertTrue(card.era_horizon)

    def test_persona_markdown_contains_sections(self) -> None:
        card = PersonaRegistry().get("mandela")
        text = render_persona_md(card)
        self.assertIn("## 来源正典", text)
        self.assertIn("## 决策启发式", text)
        self.assertIn("## 保真度", text)


class SessionCompilerTests(unittest.TestCase):
    def test_compile_parliament_reform(self) -> None:
        brief = load_session_brief(ROOT / "configs" / "session_parliament_reform.yaml")
        prompts, report = compile_session(brief)
        self.assertTrue(report.ok, report.render())
        self.assertEqual(len(prompts), 5)
        self.assertEqual(sum(1 for prompt in prompts if prompt.voting), 3)
        lincoln = next(prompt for prompt in prompts if prompt.persona_id == "lincoln")
        self.assertIn("议会改革", lincoln.system_prompt)
        self.assertIn("PositionBrief", lincoln.system_prompt)
        self.assertIn("不是背诵", lincoln.system_prompt)
        self.assertIn("元议程特别说明", lincoln.system_prompt)
        self.assertIn("用户批准", lincoln.system_prompt)
        self.assertIn("s1", lincoln.system_prompt)
        self.assertIn("担任议员", lincoln.system_prompt)

        speaker = next(prompt for prompt in prompts if prompt.procedural_role == "speaker")
        self.assertTrue(speaker.neutrality)
        self.assertFalse(speaker.voting)
        self.assertIn("不表达政策偏好", speaker.system_prompt)

        roster = render_session_roster(brief, prompts)
        self.assertIn("亚伯拉罕·林肯", roster)
        self.assertIn("议长", roster)
        self.assertIn("有表决权", roster)

    def test_compile_unknown_persona_reports_error(self) -> None:
        brief = load_session_brief(ROOT / "configs" / "session_parliament_reform.yaml")
        brief.assignments[1].persona = "not_a_person"
        prompts, report = compile_session(brief)
        self.assertTrue(report.errors)
        self.assertFalse(any(prompt.persona_id == "not_a_person" for prompt in prompts))


class ResearchWorkflowTests(unittest.TestCase):
    def _spec(self) -> PersonaResearchSpec:
        raw = yaml.safe_load((ROOT / "research" / "specs" / "lincoln.yaml").read_text(encoding="utf-8"))
        return PersonaResearchSpec.model_validate(raw[0] if isinstance(raw, list) else raw)

    def _dossier(self) -> PersonaDossier:
        card = PersonaRegistry().get("lincoln")
        return PersonaDossier(
            spec_id=self._spec().spec_id,
            persona_id=card.id,
            status="complete",
            identity=card.identity,
            source_canon=card.source_canon,
            quotes=[
                DossierQuote(
                    quote="A house divided against itself cannot stand.",
                    source_id="s1",
                    context="1858 House Divided Speech",
                    fidelity="documented",
                )
            ],
            worldview=card.worldview,
            decision_heuristics=card.decision_heuristics,
            rhetoric=card.rhetoric,
            tensions=card.tensions,
            blind_spots=card.blind_spots,
            red_lines=card.red_lines,
            era_horizon=card.era_horizon,
            fidelity=card.fidelity,
            curator_notes=card.source_notes,
        )

    def test_build_research_spec(self) -> None:
        request = PersonaRequest(
            persona_id="test_person",
            name="测试人物",
            period="1900-1950",
            priority="deep",
        )
        spec = build_research_spec(request)
        self.assertEqual(spec.persona_id, "test_person")
        self.assertEqual(spec.priority, "deep")
        self.assertGreaterEqual(len(spec.research_questions), 4)
        self.assertTrue(any("3 个一手来源" in item for item in spec.required_sources))

    def test_merge_dossier(self) -> None:
        card, report = merge_dossier(self._spec(), self._dossier())
        self.assertIsNotNone(card)
        self.assertTrue(report.ok, report.render())
        assert card is not None
        self.assertEqual(card.mode, "research")
        self.assertEqual(card.id, "lincoln")
        self.assertIn("风格化思想模拟", card.disclaimer)
        self.assertEqual(card.research_spec_id, self._spec().spec_id)

    def test_merge_rejects_unknown_source(self) -> None:
        dossier = self._dossier().model_copy(deep=True)
        dossier.worldview.beliefs[0].source_ids = ["does_not_exist"]
        card, report = merge_dossier(self._spec(), dossier)
        self.assertIsNone(card)
        self.assertTrue(any(issue.code == "unknown-source" for issue in report.errors))

    def test_merge_rejects_empty_sources(self) -> None:
        dossier = self._dossier().model_copy(deep=True)
        dossier.source_canon = []
        card, report = merge_dossier(self._spec(), dossier)
        self.assertIsNone(card)
        self.assertTrue(any(issue.code == "no-sources" for issue in report.errors))


class PersonaCliTests(unittest.TestCase):
    def test_persona_list_and_session_compile(self) -> None:
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        result = subprocess.run(
            [sys.executable, "-m", "council", "persona", "list", "--json"],
            cwd=ROOT,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(len(payload), 3)

        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "council",
                    "session",
                    "compile",
                    "--brief",
                    "configs/session_parliament_reform.yaml",
                    "--out",
                    tmp,
                ],
                cwd=ROOT,
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            out = Path(tmp)
            self.assertTrue((out / "roster.md").exists())
            self.assertEqual(len(list((out / "prompts").glob("*.txt"))), 5)
            self.assertTrue((out / "position_brief.schema.json").exists())


if __name__ == "__main__":
    unittest.main()
