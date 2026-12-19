from Experiments.batch import run_experiment, summarize_results

# Official experiments. Finished ones are not replayed; their summary is just printed again.
# Never change a finished experiment's settings. Give a new experiment a new seed and folder.
EXPERIMENTS = [
    {
        "name": "Personal Agent v1 vs three random agents",
        "lineup": ["personal", "random", "random", "random"],
        "base_seed": 20000,
        "run_dir": "Results/personal_v1_vs_3random_400g_seed20000",
    },
    {
        "name": "Personal Agent v1 vs three simple agents",
        "lineup": ["personal", "simple", "simple", "simple"],
        "base_seed": 30000,
        "run_dir": "Results/personal_v1_vs_3simple_400g_seed30000",
    },
    {
        "name": "Simple agent vs three random agents",
        "lineup": ["simple", "random", "random", "random"],
        "base_seed": 40000,
        "run_dir": "Results/simple_vs_3random_400g_seed40000",
    },
    {
        "name": "Hunter vs three random agents",
        "lineup": ["hunter", "random", "random", "random"],
        "base_seed": 110000,
        "run_dir": "Results/hunter_vs_3random_400g_seed110000",
    },
    {
        "name": "Guardian vs three random agents",
        "lineup": ["guardian", "random", "random", "random"],
        "base_seed": 120000,
        "run_dir": "Results/guardian_vs_3random_400g_seed120000",
    },
    {
        "name": "Personal Agent v2 vs three random agents",
        "lineup": ["personal_v2", "random", "random", "random"],
        "base_seed": 130000,
        "run_dir": "Results/personal_v2_vs_3random_400g_seed130000",
    },
    {
        "name": "Personal Agent v2 vs three simple agents",
        "lineup": ["personal_v2", "simple", "simple", "simple"],
        "base_seed": 140000,
        "run_dir": "Results/personal_v2_vs_3simple_400g_seed140000",
    },
    {
        "name": "Personal Agent v2 vs three Hunters",
        "lineup": ["personal_v2", "hunter", "hunter", "hunter"],
        "base_seed": 150000,
        "run_dir": "Results/personal_v2_vs_3hunter_400g_seed150000",
    },
    {
        "name": "Personal Agent v2 vs three Guardians",
        "lineup": ["personal_v2", "guardian", "guardian", "guardian"],
        "base_seed": 160000,
        "run_dir": "Results/personal_v2_vs_3guardian_400g_seed160000",
    },
    {
        "name": "Personal Agent v2, Hunter, Guardian and Simple together",
        "lineup": ["personal_v2", "hunter", "guardian", "simple"],
        "base_seed": 170000,
        "run_dir": "Results/v2_hunter_guardian_simple_400g_seed170000",
    },
]


def print_summary(summary):
    equal_strength = 1 / len(summary["wins_by_player"])

    print()
    print(f"Games completed:  {summary['completed_games']} of {summary['total_games']} (cutoffs: {summary['cutoffs']})")
    print(f"Average turns:    {summary['average_turns_all_games']:.0f}")
    print(f"Average moves:    {summary['average_moves_all_games']:.0f}")

    print()
    print(f"{'Agent':<12}{'Wins':>6}{'Win rate per seat':>20}")
    for agent_type, rate in summary["win_rates_by_agent_seat"].items():
        wins = summary["wins_by_agent"].get(agent_type, 0)
        print(f"{agent_type:<12}{wins:>6}{rate:>20.1%}")
    print(f"Equal strength would be {equal_strength:.0%} per seat.")

    print()
    print("Wins by seat (all agents, rotation check only):")
    for seat, wins in summary["wins_by_player"].items():
        print(f"  Seat {seat}: {wins}")


if __name__ == "__main__":
    for experiment in EXPERIMENTS:
        print()
        print(f"=== {experiment['name']} ===")
        print("Playing...", flush=True)

        results = run_experiment(
            target_games=400,
            run_dir=experiment["run_dir"],
            base_seed=experiment["base_seed"],
            num_players=4,
            max_turns=10000,
            lineup=experiment["lineup"],
        )

        print_summary(summarize_results(results))
