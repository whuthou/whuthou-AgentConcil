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

from council.composer import ComposeError, build_card, card_similarity, compose  # noqa: E402
from council.expander import suggest_expansions  # noqa: E402
from council.registry import Registry  # noqa: E402
from council.render import render_card_md, render_roster_md  # noqa: E402
from council.schema import CouncilConfig, MemberSpec, Session  # noqa: E402


def load_config(relative: str) -> tuple[CouncilConfig, Registry]:
    data = yaml.safe_load((ROOT / relative).read_text(encoding="utf-8"))
    return CouncilConfig.model_validate(data), Registry()


class RegistryTests(unittest.TestCase):
    def test_registry_has_all_kinds(self) -> None:
        registry = Registry()
        keys = set(registry.keys())
        self.assertIn("hamilton", keys)
        self.assertIn("us_democrat", keys)
        self.assertIn("speaker", keys)
        self.assertIn("labor_union", keys)

    def test_party_variant_merges(self) -> None:
        registry = Registry()
        base = registry.resolve("us_democrat")
        progressive = registry.resolve("us_democrat", "progressive")
        self.assertEqual(base["issue_stances"]["economy"], -5)
        self.assertEqual(progressive["issue_stances"]["economy"], -8)
        self.assertEqual(progressive["faction"], "民主党（进步派）")
        self.assertEqual(progressive["name"], "民主党进步派议员")

    def test_unknown_archetype_raises(self) -> None:
        registry = Registry()
        with self.assertRaises(Exception):
            registry.resolve("not_a_real_archetype")


class ComposerTests(unittest.TestCase):
    def test_build_historical_council(self) -> None:
        config, registry = load_config("configs/historical_council.yaml")
        cards, report = compose(config, registry=registry)
        self.assertEqual(len(cards), 9)
        self.assertEqual(sum(1 for card in cards if card.voting), 7)
        self.assertTrue(report.ok, report.render())
        hamilton = next(card for card in cards if card.id == "hamilton")
        self.assertEqual(hamilton.issue_stances["economy"], 4)
        self.assertEqual(len(hamilton.fingerprint), 12)
        self.assertIn("国家工业银行", hamilton.system_prompt)

    def test_custom_brief_inference(self) -> None:
        config = CouncilConfig(
            session=Session(topic="外卖骑手是否应被认定为独立承包商？"),
            members=[
                MemberSpec(
                    id="rider",
                    archetype="custom",
                    name="骑手代表",
                    brief="一名全职外卖骑手，关注单价、保险、算法派单和封号申诉。",
                )
            ],
        )
        cards, report = compose(config, registry=Registry())
        card = cards[0]
        self.assertEqual(card.name, "骑手代表")
        self.assertLessEqual(card.issue_stances["labor"], -6)
        self.assertIn("骑手", card.bio)
        self.assertIn("劳工", card.inferred_traits)
        self.assertIn("骑手", card.system_prompt)

    def test_explicit_override_wins_over_brief_inference(self) -> None:
        config = CouncilConfig(
            session=Session(topic="测试议题"),
            members=[
                MemberSpec(
                    id="rider",
                    archetype="custom",
                    brief="关注劳工权益、最低工资和工会。",
                    overrides={
                        "issue_stances": {"labor": 5},
                        "core_values": ["市场灵活"],
                    },
                )
            ],
        )
        cards, _ = compose(config, registry=Registry())
        self.assertEqual(cards[0].issue_stances["labor"], 5)
        self.assertEqual(cards[0].core_values, ["市场灵活"])

    def test_neutral_role_defaults(self) -> None:
        config, registry = load_config("configs/historical_council.yaml")
        cards, _ = compose(config, registry=registry)
        speaker = next(card for card in cards if card.id == "speaker")
        self.assertTrue(speaker.neutrality)
        self.assertFalse(speaker.voting)
        self.assertEqual(max(abs(v) for v in speaker.stances().values()), 0)

    def test_historical_cards_are_distinct(self) -> None:
        config, registry = load_config("configs/historical_council.yaml")
        cards, _ = compose(config, registry=registry)
        voting = [card for card in cards if card.voting]
        fingerprints = {card.fingerprint for card in voting}
        self.assertEqual(len(fingerprints), len(voting))
        for index, left in enumerate(voting):
            for right in voting[index + 1 :]:
                self.assertLess(card_similarity(left, right), 0.82, f"{left.name}/{right.name}")

    def test_invalid_archetype_raises_compose_error(self) -> None:
        spec = MemberSpec(id="x", archetype="not_a_real_archetype")
        with self.assertRaises(ComposeError):
            build_card(spec, 0, Registry(), Session(topic="测试"))


class ExpanderTests(unittest.TestCase):
    def test_energy_topic_suggests_energy_stakeholders(self) -> None:
        proposals = suggest_expansions("是否应建设海上风电并逐步关闭煤电？", [], max_new=3)
        self.assertEqual(len(proposals), 3)
        archetypes = [proposal.archetype for proposal in proposals]
        self.assertIn("environmental_ngo", archetypes)
        self.assertIn("energy_industry", archetypes)

    def test_existing_archetype_not_repeated(self) -> None:
        config = CouncilConfig(
            session=Session(topic="能源与电价"),
            members=[
                MemberSpec(id="env", archetype="environmental_ngo", name="环保"),
                MemberSpec(id="fiscal", archetype="fiscal_hawk", name="财政"),
            ],
        )
        cards, _ = compose(config, registry=Registry())
        proposals = suggest_expansions("能源与电价", cards, max_new=5)
        proposed = {proposal.archetype for proposal in proposals}
        self.assertNotIn("environmental_ngo", proposed)
        self.assertNotIn("fiscal_hawk", proposed)


class RenderTests(unittest.TestCase):
    def test_render_card_and_roster(self) -> None:
        config, registry = load_config("configs/historical_council.yaml")
        cards, _ = compose(config, registry=registry)
        card_md = render_card_md(cards[1])
        self.assertIn("# ", card_md)
        self.assertIn("## 系统提示词", card_md)
        self.assertIn("```text", card_md)
        roster = render_roster_md(config.session, cards)
        self.assertIn("# ", roster)
        self.assertIn("国家工业银行", roster)
        self.assertIn("有表决权议员：7 名", roster)


class CliTests(unittest.TestCase):
    def test_cli_build_writes_bundle(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ, PYTHONIOENCODING="utf-8")
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "council",
                    "build",
                    "--config",
                    "configs/historical_council.yaml",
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
            self.assertTrue((out / "cards.json").exists())
            self.assertEqual(len(list((out / "role_cards").glob("*.md"))), 9)
            payload = json.loads((out / "cards.json").read_text(encoding="utf-8"))
            self.assertEqual(len(payload), 9)


if __name__ == "__main__":
    unittest.main()
