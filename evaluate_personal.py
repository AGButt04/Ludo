from Experiments.batch import run_experiment, summarize_results

if __name__ == "__main__":
    results = run_experiment(
        target_games=400,
        run_dir="Results/personal_v1_vs_3random_400g_seed20000",
        base_seed=20000,
        max_turns=10000,
        max_new_games=16,
        lineup=["personal", "random", "random", "random"]
    )

    summary = summarize_results(results)
    print(summary)