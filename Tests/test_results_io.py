"""Check result storage using temporary files, not real research results."""
import json
import unittest
from dataclasses import asdict, replace
from pathlib import Path
from tempfile import TemporaryDirectory

from Game.models import GameResult
from Experiments.results_io import save_result, load_results, validate_results
from Experiments.batch import summarize_results
from run_game import run_game

FOUR_RANDOM = ['random'] * 4


class ResultsIOChecks(unittest.TestCase):
    def test_impossible_totals_rejected_at_all_boundaries(self):
        base = GameResult(None, 0, 4, 0, 1, 1, 0, True, 0, 0, FOUR_RANDOM)
        cases = [
            replace(base, winner_id=0, truncated=False, turns_played=0),
            replace(base, winner_id=0, truncated=False),
            replace(base, moves_played=4),
            replace(base, moves_played=1, invalid_choices=100),
            replace(base, moves_played=1, invalid_choices=3),
        ]
        for field in ('turns_played', 'moves_played', 'invalid_choices', 'forfeited_turns'):
            for value in (-1, True, 1.5, '2'):
                cases.append(replace(base, **{field: value}))
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'games.jsonl'
            for bad in cases:
                with self.subTest(record=bad):
                    path.write_text('unchanged\n')
                    with self.assertRaises((TypeError, ValueError)):
                        save_result(bad, str(path))
                    self.assertEqual(path.read_text(), 'unchanged\n')
                    path.write_text(json.dumps(asdict(bad)) + '\n')
                    with self.assertRaises((TypeError, ValueError)):
                        load_results(str(path))
                    with self.assertRaises((TypeError, ValueError)):
                        summarize_results([bad])

    def test_counter_boundaries_round_trip(self):
        # These are summary bounds, not proof that a particular game occurred.
        records = [
            GameResult(None, 0, 4, 0, 1, 1, 3, True, 6, 0, FOUR_RANDOM),
            GameResult(None, 1, 4, 0, 1, 1, 2, True, 7, 1, FOUR_RANDOM),
            GameResult(None, 2, 4, 0, 1, 1, 0, True, 0, 0, FOUR_RANDOM),
        ]
        with TemporaryDirectory() as folder:
            path = str(Path(folder) / 'games.jsonl')
            for result in records:
                save_result(result, path)
            self.assertEqual(load_results(path), records)
            self.assertEqual(summarize_results(records)['cutoffs'], 3)

    def test_forfeitures_require_rejections(self):
        result = GameResult(None, 0, 4, 0, 2, 2, 0, True, 6, 2, FOUR_RANDOM)
        validate_results(result)
        with self.assertRaises(ValueError):
            validate_results(replace(result, invalid_choices=5))

    def test_seed_validation(self):
        result = GameResult(None, -7, 4, 0, 1, 1, 0, True, 0, 0, FOUR_RANDOM)
        validate_results(result)
        for value in (True, 1.5, '7'):
            with self.subTest(seed=value), self.assertRaises(TypeError):
                validate_results(replace(result, seed=value))

    def test_outcome_validation(self):
        cutoff = GameResult(None, 0, 4, 0, 10, 10, 0, True, 0, 0, FOUR_RANDOM)
        validate_results(cutoff)
        win = replace(cutoff, winner_id=0, truncated=False, moves_played=20)
        validate_results(win)  # Winning on the last allowed turn is valid.
        for changes in ({'winner_id': 0}, {'turns_played': 9}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                validate_results(replace(cutoff, **changes))
        for value in (None, True, '0', 1.5):
            with self.subTest(winner=value), self.assertRaises(TypeError):
                validate_results(replace(win, winner_id=value))
        for value in (-1, 4):
            with self.subTest(winner=value), self.assertRaises(ValueError):
                validate_results(replace(win, winner_id=value))
        with self.assertRaises(TypeError):
            validate_results(replace(cutoff, truncated=1))

    def test_turn_limits(self):
        result = GameResult(None, 0, 4, 0, 3, 3, 0, True, 9, 3, FOUR_RANDOM)
        validate_results(result)  # Equality at both limits is allowed.
        for value in (True, 1.5, '3'):
            with self.subTest(max_turns=value), self.assertRaises(TypeError):
                validate_results(replace(result, max_turns=value))
        for changes in ({'max_turns': 0}, {'max_turns': -1},
                        {'turns_played': 4}, {'forfeited_turns': 4}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                validate_results(replace(result, **changes))

    def test_append_and_round_trip(self):
        """Preserve both records, including winner 0, None, and boolean values."""
        win = GameResult(0, 7, 4, 2, 10000, 180, 210, False,
                         invalid_choices=4, forfeited_turns=1,
                         agent_types=['random', 'personal', 'random', 'random'])
        cutoff = GameResult(None, 8, 4, 0, 1, 1, 0, True,
                            invalid_choices=0, forfeited_turns=0, agent_types=FOUR_RANDOM)
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'nested' / 'games.jsonl'
            save_result(win, str(path))
            save_result(cutoff, str(path))
            self.assertEqual(load_results(str(path)), [win, cutoff])
            self.assertEqual(len(path.read_text(encoding='utf-8').splitlines()), 2)
            with path.open('a', encoding='utf-8') as file:
                file.write('\n  \n')
            self.assertEqual(load_results(str(path)), [win, cutoff])

    def test_empty_file(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'empty.jsonl'
            path.write_text('', encoding='utf-8')
            self.assertEqual(load_results(str(path)), [])

    def test_errors_are_not_hidden(self):
        """Missing files, invalid JSON, and missing fields must surface as errors."""
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'games.jsonl'
            with self.assertRaises(FileNotFoundError):
                load_results(str(path))
            path.write_text('not JSON\n', encoding='utf-8')
            with self.assertRaises(json.JSONDecodeError):
                load_results(str(path))
            path.write_text('{}\n', encoding='utf-8')
            with self.assertRaises(TypeError):
                load_results(str(path))

    def test_agent_types_validation(self):
        """Each saved result must name the agent in every seat, in seat order."""
        result = GameResult(None, 0, 4, 0, 1, 1, 0, True, 0, 0, FOUR_RANDOM)
        validate_results(result)
        for value in (None, 'random', ('random',) * 4, {'random': 4}):
            with self.subTest(agent_types=value), self.assertRaises(TypeError):
                validate_results(replace(result, agent_types=value))
        for value in ([], ['random'] * 2, ['random'] * 5):
            with self.subTest(agent_types=value), self.assertRaises(ValueError):
                validate_results(replace(result, agent_types=value))
        for value in (['random', 'random', 'random', 1], ['random', None, 'random', 'random']):
            with self.subTest(agent_types=value), self.assertRaises(TypeError):
                validate_results(replace(result, agent_types=value))

    def test_old_records_without_agent_types_are_not_relabeled(self):
        """A line saved before agent_types existed must fail, not load as 'random'."""
        old = asdict(GameResult(0, 0, 4, 0, 10000, 505, 512, False, 0, 0, FOUR_RANDOM))
        del old['agent_types']
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'games.jsonl'
            path.write_text(json.dumps(old) + '\n', encoding='utf-8')
            with self.assertRaises(TypeError):
                load_results(str(path))

    def test_run_game_records_a_copy_of_agent_types(self):
        lineup = ['random', 'personal']
        result = run_game(num_players=2, seed=3, agent_types=lineup)
        self.assertEqual(result.agent_types, ['random', 'personal'])
        lineup[0] = 'personal'
        self.assertEqual(result.agent_types, ['random', 'personal'])
        self.assertEqual(run_game(num_players=2, seed=0).agent_types, ['random'] * 2)
        validate_results(result)
