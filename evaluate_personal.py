from Experiments.batch import run_experiment, summarize_results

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
    print("Playing...")

    results = run_experiment(
        target_games=400,
        run_dir="Results/personal_v1_vs_3random_400g_seed20000",
        base_seed=20000,
        max_turns=10000,
        max_new_games=None,
        lineup=["personal", "random", "random", "random"]
    )

    summary = summarize_results(results)
    print_summary(summary)
