from .config import load_config
from .sim import PLO5Simulator
from .categories import set_tunables


def main():
    # random.seed(7)  

    cfg = load_config("config.json")

    # Apply tunables once at startup (default fallback values of "3") 
    set_tunables(
        rundown_lowest_rank=str(getattr(cfg, "rundown_lowest_rank", "3")).upper(),
        sa_connected_min_low=str(getattr(cfg, "sa_connected_min_low", "3")).upper(),
    )

    print("[SIM] Starting PLO5 simulation with config:")
    print(
        f"buyin={cfg.buyin}, hero_bankroll_start={cfg.hero_starting_bankroll}, session_goal={cfg.session_goal}, topup_threshold={cfg.topup_threshold}"
    )
    print(
        f"new_sessions={cfg.new_sessions}, busts_in_row_for_resample={cfg.busts_in_row_for_resample}"
    )
    print(
        f"seats={cfg.num_seats}, blinds={cfg.small_blind}/{cfg.big_blind}, hands={cfg.num_hands}"
    )
    print(f"style_probs={cfg.style_probs}")
    print(
        f"rundown_lowest_rank={getattr(cfg,'rundown_lowest_rank','3')}, "
        f"sa_connected_min_low={getattr(cfg,'sa_connected_min_low','3')}"
    )

    sim = PLO5Simulator(cfg)
    sim.simulate()

    sim.print_summary()
    sim.save_logs_csv("hand_logs.csv")
    sim.save_category_stats_csv("category_stats.csv")
    sim.plot_bankroll("bankroll.png")


if __name__ == "__main__":
    main()
