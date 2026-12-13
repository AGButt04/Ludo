"""Resuming must preserve saved games and reproduce uninterrupted runs."""
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from Experiments.batch import game_setup, run_experiment, summarize_results
from Game.models import GameResult
from Experiments.results_io import save_result


class ExperimentChecks(unittest.TestCase):
    def test_stop_resume_and_repeat(self):
        with TemporaryDirectory() as root:
            folder = str(Path(root) / 'resumed')
            first = run_experiment(5, folder, max_new_games=2)
            self.assertEqual(len(first), 2)
            path = Path(folder) / 'games.jsonl'
            original = path.read_bytes()
            resumed = run_experiment(5, folder)
            self.assertEqual([r.seed for r in resumed], list(range(5)))
            self.assertEqual([r.starting_player_index for r in resumed], [0, 0, 0, 0, 1])
            self.assertTrue(path.read_bytes().startswith(original))
            self.assertEqual(len(path.read_text().splitlines()), 5)
            before = path.read_bytes()
            with patch('Experiments.batch.run_game') as play:
                self.assertEqual(run_experiment(5, folder), resumed)
                play.assert_not_called()
            self.assertEqual(path.read_bytes(), before)
            full = run_experiment(5, str(Path(root) / 'full'))
            self.assertEqual(resumed, full)

    def test_fill_gap_sort_and_extend(self):
        """Missing IDs are filled even if saved records are out of order."""
        with TemporaryDirectory() as root:
            source = run_experiment(3, str(Path(root) / 'source'), max_turns=1)
            folder = str(Path(root) / 'gaps')
            from Experiments.run_config import prepare_run
            path = prepare_run(folder, 0, 4, 1, ['random'] * 4)
            save_result(source[2], str(path))
            save_result(source[0], str(path))
            self.assertEqual(run_experiment(3, folder, max_turns=1), source)
            extended = run_experiment(4, folder, max_turns=1)
            self.assertEqual(extended[:3], source)
            self.assertEqual(len(extended), 4)

    def test_invalid_saved_data_does_not_append(self):
        """Reject mismatches, duplicates, bad outcomes and incomplete JSON."""
        with TemporaryDirectory() as root:
            folder = str(Path(root) / 'run')
            run_experiment(1, folder, max_turns=1)
            path = Path(folder) / 'games.jsonl'
            original = path.read_text()
            record = json.loads(original)
            invalid = [original + original, original + '{']
            for field, value in [('seed', 99), ('num_players', 2),
                                 ('starting_player_index', 1), ('max_turns', 2),
                                 ('winner_id', 0), ('truncated', False),
                                 ('agent_types', ['personal', 'random', 'random', 'random'])]:
                changed = dict(record)
                changed[field] = value
                invalid.append(json.dumps(changed) + '\n')
            for text in invalid:
                path.write_text(text)
                with patch('Experiments.batch.run_game') as play:
                    with self.assertRaises((TypeError, ValueError)):
                        run_experiment(2, folder, max_turns=1)
                    play.assert_not_called()
                self.assertEqual(path.read_text(), text)
            path.write_text(original)
            with self.assertRaises(ValueError):
                run_experiment(2, folder, max_turns=2)
            self.assertEqual(path.read_text(), original)

    def test_invalid_limits_create_nothing(self):
        with TemporaryDirectory() as root:
            folder = Path(root) / 'run'
            for value in (True, 1.5, 0, -1):
                with self.assertRaises((TypeError, ValueError)):
                    run_experiment(value, str(folder))
                with self.assertRaises((TypeError, ValueError)):
                    run_experiment(5, str(folder), max_new_games=value)
                self.assertFalse(folder.exists())

    def test_game_setup_rotates_agents_and_starts(self):
        lineup = ['personal', 'random', 'random', 'random']
        original = list(lineup)
        self.assertEqual(game_setup(0, lineup), (['personal', 'random', 'random', 'random'], 0))
        self.assertEqual(game_setup(1, lineup), (['random', 'personal', 'random', 'random'], 0))
        self.assertEqual(game_setup(4, lineup), (['personal', 'random', 'random', 'random'], 1))
        self.assertEqual(game_setup(15, lineup), (['random', 'random', 'random', 'personal'], 3))
        self.assertEqual(game_setup(16, lineup), game_setup(0, lineup))
        # Every agent seat meets every starting seat exactly once in 16 games.
        combos = set()
        for game_id in range(16):
            agents, start = game_setup(game_id, lineup)
            combos.add((agents.index('personal'), start))
        self.assertEqual(len(combos), 16)
        self.assertEqual([game_setup(g, ['personal', 'random']) for g in range(4)],
                         [(['personal', 'random'], 0), (['random', 'personal'], 0),
                          (['personal', 'random'], 1), (['random', 'personal'], 1)])
        self.assertEqual(lineup, original)

    def test_lineup_rotates_saves_and_resumes(self):
        """The experiment uses game_setup, records it, and checks it on resume."""
        lineup = ['personal', 'random', 'random', 'random']
        with TemporaryDirectory() as root:
            folder = str(Path(root) / 'eval')
            run_experiment(6, folder, max_turns=1, max_new_games=3, lineup=lineup)
            results = run_experiment(6, folder, max_turns=1, lineup=lineup)
            for game_id, result in enumerate(results):
                with self.subTest(game_id=game_id):
                    self.assertEqual((result.agent_types, result.starting_player_index),
                                     game_setup(game_id, lineup))
            for other in (['random'] * 4, ['random', 'personal', 'random', 'random']):
                with self.subTest(other=other), patch('Experiments.batch.run_game') as play:
                    with self.assertRaises(ValueError):
                        run_experiment(6, folder, max_turns=1, lineup=other)
                    play.assert_not_called()

    def test_summary_counts_wins_by_agent_per_seat(self):
        """Win rate per agent is wins / seats held in completed games."""
        a = GameResult(0, 0, 4, 0, 100, 50, 60, False, 0, 0,
                       ['personal', 'random', 'random', 'random'])
        b = GameResult(2, 1, 4, 0, 100, 50, 60, False, 0, 0,
                       ['random', 'personal', 'random', 'random'])
        cutoff = GameResult(None, 2, 4, 0, 100, 100, 60, True, 0, 0,
                            ['random', 'random', 'personal', 'random'])
        summary = summarize_results([a, b, cutoff])
        self.assertEqual(summary['wins_by_agent'], {'personal': 1, 'random': 1})
        self.assertEqual(summary['win_rates_by_agent_seat'], {'personal': 0.5, 'random': 1 / 6})
        self.assertEqual((summary['total_games'], summary['cutoffs']), (3, 1))
        self.assertEqual(summary['wins_by_player'], {0: 1, 1: 0, 2: 1, 3: 0})
        never_won = summarize_results([b])
        self.assertEqual(never_won['wins_by_agent'], {'random': 1})
        self.assertEqual(never_won['win_rates_by_agent_seat'], {'personal': 0.0, 'random': 1 / 3})
        for results in ([], [cutoff]):
            with self.subTest(results=results):
                summary = summarize_results(results)
                self.assertEqual(summary['wins_by_agent'], {})
                self.assertEqual(summary['win_rates_by_agent_seat'], {})

    def test_all_random_seat_rates_sum_to_one(self):
        """With every seat random, one game's single win is shared over all seats."""
        with TemporaryDirectory() as root:
            results = run_experiment(8, str(Path(root) / 'run'), max_turns=10000)
            summary = summarize_results(results)
            seats = 4 * summary['completed_games']
            self.assertEqual(summary['win_rates_by_agent_seat'],
                             {'random': summary['completed_games'] / seats})
