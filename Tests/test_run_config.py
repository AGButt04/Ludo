"""Run settings must be reusable without relabelling existing results."""
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from Experiments.run_config import prepare_run

FOUR = ['random'] * 4
PERSONAL_FIRST = ['personal', 'random', 'random', 'random']


class RunConfigChecks(unittest.TestCase):
    def test_create_and_reuse(self):
        with TemporaryDirectory() as root:
            folder = Path(root) / 'nested' / 'run'
            path = prepare_run(str(folder), 0, 4, 10000, ['random'] * 4)
            self.assertEqual(path, folder / 'games.jsonl')
            self.assertFalse(path.exists())
            config = folder / 'config.json'
            before = config.read_bytes()
            self.assertEqual(json.loads(before)['num_players'], 4)
            self.assertEqual(prepare_run(str(folder), 0, 4, 10000, ['random'] * 4), path)
            self.assertEqual(config.read_bytes(), before)
            for settings in ((1, 4, 10000, FOUR), (0, 2, 10000, ['random'] * 2),
                             (0, 4, 50, FOUR), (0, 4, 10000, PERSONAL_FIRST)):
                with self.assertRaises(ValueError):
                    prepare_run(str(folder), *settings)
                self.assertEqual(config.read_bytes(), before)

    def test_unlabelled_results(self):
        with TemporaryDirectory() as root:
            results = Path(root) / 'games.jsonl'
            results.write_text('existing data\n', encoding='utf-8')
            with self.assertRaises(ValueError):
                prepare_run(root, 0, 4, 10000, ['random'] * 4)
            self.assertFalse((Path(root) / 'config.json').exists())
            self.assertEqual(results.read_text(), 'existing data\n')

    def test_invalid_inputs_create_nothing(self):
        with TemporaryDirectory() as root:
            folder = Path(root) / 'run'
            for settings, error in (((True, 4, 10, FOUR), TypeError),
                                    (('0', 4, 10, FOUR), TypeError),
                                    ((0, 3, 10, FOUR), ValueError),
                                    ((0, 4, 0, FOUR), ValueError),
                                    ((0, 4, True, FOUR), TypeError),
                                    ((0, 4, 10, None), TypeError),
                                    ((0, 4, 10, ('random',) * 4), TypeError),
                                    ((0, 4, 10, ['random'] * 2), ValueError),
                                    ((0, 4, 10, ['random', 'random', 'random', 3]), TypeError)):
                with self.assertRaises(error):
                    prepare_run(str(folder), *settings)
                self.assertFalse(folder.exists())

    def test_bad_saved_config_is_preserved(self):
        with TemporaryDirectory() as root:
            prepare_run(root, 0, 4, 10, FOUR)
            path = Path(root) / 'config.json'
            config = json.loads(path.read_text())
            config['schema_version'] = True
            path.write_text(json.dumps(config), encoding='utf-8')
            before = path.read_bytes()
            with self.assertRaises(ValueError):
                prepare_run(root, 0, 4, 10, FOUR)
            self.assertEqual(path.read_bytes(), before)
            path.write_text('invalid JSON', encoding='utf-8')
            with self.assertRaises(json.JSONDecodeError):
                prepare_run(root, 0, 4, 10, FOUR)
            self.assertEqual(path.read_text(), 'invalid JSON')

    def test_config_records_lineup_and_new_rotation(self):
        with TemporaryDirectory() as root:
            lineup = list(PERSONAL_FIRST)
            prepare_run(root, 0, 4, 10, lineup)
            lineup[0] = 'random'  # Editing the caller's list later must not matter.
            config = json.loads((Path(root) / 'config.json').read_text())
            self.assertEqual(config['agent_lineup'], PERSONAL_FIRST)
            self.assertEqual(config['schema_version'], 3)
            self.assertEqual(config['starting_seat_policy'], 'rotate_after_agent_cycle')
            self.assertNotIn('agent_type', config)

    def test_old_schema_run_is_not_resumed(self):
        """A run saved under the old g % n seat rule must not continue under the new one."""
        with TemporaryDirectory() as root:
            old = {"base_seed": 0, "num_players": 4, "max_turns": 10, "schema_version": 2,
                   "rules_version": 1, "agent_type": "random", "starting_seat_policy": "rotate",
                   "max_invalid_attempts": 3, "invalid_action_policy": "forfeit_remaining_turn"}
            path = Path(root) / 'config.json'
            path.write_text(json.dumps(old), encoding='utf-8')
            before = path.read_bytes()
            with self.assertRaises(ValueError):
                prepare_run(root, 0, 4, 10, FOUR)
            self.assertEqual(path.read_bytes(), before)
