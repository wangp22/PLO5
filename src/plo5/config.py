import os
import json
from typing import Dict, Optional
from .categories import CATEGORY_FUNCS

# ======================================================================
# STRATEGY RANGE + CONFIG
# ======================================================================


class StrategyRange:
    """
    A range is just a bag of boolean toggles named after CATEGORY_FUNCS keys.
    It determines whether to play a hand category or not.

    Different playing styles (nit, maniac, etc.) have different range.
    Example:
        StrategyRange({'big_9plus_headed_SA': True, 'all_other': True})
    """

    def __init__(self, defaults: Optional[Dict[str, bool]] = None):
        if defaults:
            for k, v in defaults.items():
                setattr(self, k, bool(v))

    @staticmethod
    def from_dict(d: Dict) -> "StrategyRange":
        base = StrategyRange()
        for k, v in d.items():
            setattr(base, k, bool(v))
        return base


class SimulationConfig:
    """
    Container for all tunables. Uses sane defaults but can be fully overridden
    via a config.json.
    """

    def __init__(self):
        # Money / goal
        self.buyin: int = 100
        self.topup_threshold: int = 80
        self.hero_starting_bankroll: int = 10000
        self.session_goal: int = 500

        # Session churn toggles
        self.new_sessions: bool = True
        self.busts_in_row_for_resample: int = 3

        # Table
        self.num_seats: int = 8
        self.small_blind: int = 1
        self.big_blind: int = 2

        # Sim
        self.num_hands: int = 5000

        # Villain style mix
        self.style_probs: Dict[str, float] = {
            "nit": 0.1,
            "tight": 0.2,
            "normal": 0.5,
            "maniac": 0.2,
        }

        # Normalize style probabilities to sum to 1.0
        tot = sum(self.style_probs.values())
        if tot > 0:
            self.style_probs = {k: v / tot for k, v in self.style_probs.items()}

        # ----------------Default Ranges (defaults can be modified in config.json)------------------
        HERO_KEYS = {
            # 1) AA
            "AA_DS_3BW",
            "AA_DS_2BW",
            "AA_DS_conn3",
            "AA_DS_conn2",
            "AA_DS_pair",
            "AA_DS_other",
            "AA_SS_3BW",
            "AA_SS_2BW",
            "AA_SS_conn3",
            "AA_SS_conn2",
            "AA_SS_pair",
            "AA_SS_other",
            "AA_NSU_3BW",
            "AA_NSU_2BW",
            "AA_NSU_conn3",
            "AA_NSU_conn2",
            "AA_NSU_pair",
            "AA_NSU_other",
            # 2) Big cards
            "big_9plus_headed_SA",
            "big_9plus_DS",
            "big_9plus_SS",
            # 3) Two high pairs
            "two_pair_both_high",
        }

        # Nit plays a couple of more categories than Hero...
        NIT_KEYS = SimulationConfig._extend(
            HERO_KEYS,
            "run_no_gap_DS",
            "run_no_gap_SS",
            "SA_all_connected_DS",
            "SA_all_connected_SS",
            "pair_plus_3conn_DS",
            "pair_plus_3conn_SS",
        )

        # Tight adds more playable hand categories than Nit...
        TIGHT_KEYS = SimulationConfig._extend(
            NIT_KEYS,
            "run_single_gap_bottom_DS",
            "run_single_gap_bottom_SS",
            "run_single_gap_middle_DS",
            "run_single_gap_middle_SS",
            "SA_three_connected_DS",
            "SA_three_connected_SS",
            "SA_three_broadway_DS",
            "SA_three_broadway_SS",
            "SA_pair_DS",
            "SA_pair_SS",
            "two_pair_mixed",
            "pair_plus_2conn_DS",
            "pair_plus_2conn_SS",
        )

        # Normal adds more playable hand categories than Tight...
        NORMAL_KEYS = SimulationConfig._extend(
            TIGHT_KEYS,
            "run_double_consec_gaps_bottom_DS",
            "run_double_consec_gaps_bottom_SS",
            "run_double_consec_gaps_middle_DS",
            "run_double_consec_gaps_middle_SS",
            "run_two_single_gaps_bottom_plus_other_DS",
            "run_two_single_gaps_bottom_plus_other_SS",
            "run_two_single_gaps_no_top_DS",
            "run_two_single_gaps_no_top_SS",
            "SA_two_broadway_DS",
            "SA_two_broadway_SS",
            "two_pair_both_low",
            "marginal_dry_bigpair_danglers_DS",
            "marginal_dry_bigpair_danglers_SS",
            "marginal_bigpair_one_connected_DS",
            "marginal_bigpair_one_connected_SS",
            "marginal_dry_suited_ace",
            "marginal_3BW_plus_2_danglers_DS",
            "marginal_3BW_plus_2_danglers_SS",
        )

        # Maniac = play everything by default (except hands subject to veto)
        MANIAC_KEYS = set(CATEGORY_FUNCS.keys())

        # Build ranges (StrategyRange objects) with default vetoes ON (can be overridden in config.json per style)
        self.hero_range = SimulationConfig._sr_from(HERO_KEYS, veto_quads=True, veto_trips=True)
        self.opp_nit_range = SimulationConfig._sr_from(NIT_KEYS, veto_quads=True, veto_trips=True)
        self.opp_tight_range = SimulationConfig._sr_from(TIGHT_KEYS, veto_quads=True, veto_trips=True)
        self.opp_normal_range = SimulationConfig._sr_from(NORMAL_KEYS, veto_quads=True, veto_trips=True)
        self.opp_maniac_range = SimulationConfig._sr_from(MANIAC_KEYS, veto_quads=True, veto_trips=True)


    # ---- helpers  ----------------------------------

    @staticmethod
    def _keys_dict(keys):
        """Turn an iterable of category names into {'cat': True, ...}."""
        return {k: True for k in keys}

    @staticmethod
    def _sr_from(keys, *, veto_quads: bool, veto_trips: bool):
        """Build a StrategyRange from category names plus style-level veto toggles."""
        d = SimulationConfig._keys_dict(keys)
        # Per-style veto toggles live in the StrategyRange itself
        d["_veto_quads_in_hole"] = bool(veto_quads)
        d["_veto_trips_in_hole"]  = bool(veto_trips)
        return StrategyRange(d)

    @staticmethod
    def _extend(base_keys, *more_keys):
        """Return a NEW set = base_keys ∪ {more_keys...} (no mutation)."""
        return set(base_keys) | set(more_keys)

    @staticmethod
    def from_json(path: str) -> "SimulationConfig":
        """Loads configuration parameters from JSON file. Overrides defaults."""
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        cfg = SimulationConfig()

        # Basic scalars & toggles
        for key in [
            "buyin",
            "hero_starting_bankroll",
            "session_goal",
            "num_seats",
            "small_blind",
            "big_blind",
            "num_hands",
            "topup_threshold",
            "new_sessions",
            "busts_in_row_for_resample",
            "rundown_lowest_rank",
            "sa_connected_min_low",
        ]:
            if key in raw:
                setattr(cfg, key, raw[key])

        # Style probabilities
        if "style_probs" in raw:
            cfg.style_probs = {k: float(v) for k, v in raw["style_probs"].items()}
            tot = sum(cfg.style_probs.values())
            if tot > 0:
                cfg.style_probs = {
                    k: v / tot for k, v in cfg.style_probs.items()
                }  # normalize probabilities to sum to 1.0

        # Ranges
        if "hero_range" in raw:
            cfg.hero_range = StrategyRange.from_dict(raw["hero_range"])
        if "opp_nit_range" in raw:
            cfg.opp_nit_range = StrategyRange.from_dict(raw["opp_nit_range"])
        if "opp_tight_range" in raw:
            cfg.opp_tight_range = StrategyRange.from_dict(raw["opp_tight_range"])
        if "opp_normal_range" in raw:
            cfg.opp_normal_range = StrategyRange.from_dict(raw["opp_normal_range"])
        if "opp_maniac_range" in raw:
            cfg.opp_maniac_range = StrategyRange.from_dict(raw["opp_maniac_range"])
        return cfg


# ======================================================================
# CONFIG LOADER
# ======================================================================


def load_config(path: str = "config.json") -> SimulationConfig:
    """
    Load SimulationConfig from JSON if present, else use defaults.

    - If the file is missing → return a config with all default values.
    - If the file exists but cannot be parsed (invalid JSON syntax) → print an
      error and fall back to all defaults.
    - If the file parses successfully → only the recognized keys override
      defaults; unrecognized or missing keys keep their default values.
    """
    if os.path.exists(path):
        try:
            cfg = SimulationConfig.from_json(path)
            print(f"[Config] Using values from {path}")
            return cfg
        except Exception as e:
            print(f"[Config] Failed to load/parse {path}: {e} — using defaults.")
            return SimulationConfig()
    else:
        print(f"[Config] {path} not found — using hard-coded defaults.")
        return SimulationConfig()