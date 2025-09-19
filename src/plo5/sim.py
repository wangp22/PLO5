import random
import csv
from typing import List, Dict, Optional
import matplotlib.pyplot as plt

from .cards import Deck, hand_str
from .eval5 import evaluate_plo5_with_best, category_name_from_value
from .policy import Action, FacingAllInCallPolicy, HeroAllInPolicy
from .player import Player
from .config import SimulationConfig
from .categories import first_matching_category

# ======================================================================
# HAND LOG STRUCT
# ======================================================================


class HandLog:
    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)


# ======================================================================
# SIMULATOR
# ======================================================================


class PLO5Simulator:
    """
    Orchestrates the game:
      - Build hero + villains with policies/styles
      - For each hand:
          * Reload/tops-off hero as needed (make sure hero has enough money to play)
          * Post blinds (hero only)
          * Deal hole cards + board (flop/turn/river)
          * Hero decides (ALL_IN or FOLD) based on hero range
          * Villains decide to CALL based on style ranges
          * Pot = (hero_posted + hero_allin) * (1 + num_callers)
          * Showdown (evaluate exactly 2 from hole + 3 from board)
          * Hero books profits at end if stack >= session_goal
          * Optional resample villain styles on booking or n busts in a row (equivalent to new session)
      - Track bankroll trajectory + per-category hero shove performance
    """

    def __init__(self, cfg: SimulationConfig):
        self.cfg = cfg

        if int(self.cfg.num_seats) < 3:
            raise ValueError(
                "num_seats must be >= 3 (heads-up/1-seat tables are not supported)."
            )

        # Dealer button (rotates through seats)
        self.button = 0

        # Build players
        self.players = self._build_players()

        # Logs 
        self.logs: List[HandLog] = []
        self.bankroll_history: List[int] = []
        self.playable_flags: List[int] = []

        # “Session” churn bookkeeping
        self._busts_in_a_row = 0

        # Hero shove-category stats: {cat: {'attempts':int,'wins':int,'net':int}}
        self.category_stats: Dict[str, Dict[str, int]] = {}

    def _build_players(self) -> List[Player]:
        players = []
        hero_policy = HeroAllInPolicy(self.cfg.hero_range)
        hero = Player(
            seat=0,
            name="Hero",
            policy=hero_policy,
            is_hero=True,
            buyin=self.cfg.buyin,
            session_goal=self.cfg.session_goal,
            starting_bankroll=self.cfg.hero_starting_bankroll,
            style="hero",
        )
        players.append(hero)

        # Sample villain styles from style_probs
        for s in range(1, self.cfg.num_seats):
            style = random.choices(
                list(self.cfg.style_probs.keys()),
                weights=list(self.cfg.style_probs.values()),
                k=1,
            )[0]  # k=1 returns a one-element list (the single chosen style), so take [0]
            policy = FacingAllInCallPolicy(style, self.cfg)
            players.append(
                Player(seat=s, name=f"Villain{s}", policy=policy, style=style)
            )
        return players

    @property
    def hero(self) -> Player:
        # Seat 0 is always hero
        return self.players[0]

    def _resample_villain_styles(self) -> None:
        """Pick new styles for all villains; simulates a new session/table change."""
        for i in range(1, len(self.players)):
            style = random.choices(
                list(self.cfg.style_probs.keys()),
                weights=list(self.cfg.style_probs.values()),
                k=1,
            )[0]
            self.players[i].style = style
            self.players[i].policy = FacingAllInCallPolicy(style, self.cfg)

    def _maybe_resample_after_hand(
        self, booked: int, hero_all_in_called: bool, hero_busted: bool
    ) -> bool:
        """
        Resample villain styles after either:
        - A profit booking event (booked > 0), OR
        - The hero has busted in N consecutive *all-in & called* events.

        IMPORTANT:
        - We only touch `self._busts_in_a_row` when `hero_all_in_called` is True.
        Folding, or shoving with no callers, does NOT change the streak.
        """
        if not self.cfg.new_sessions:
            return False

        resampled = False

        # Booking always resets the streak and triggers a resample of villian playing style (akin to new session)
        if booked > 0:
            self._busts_in_a_row = 0
            self._resample_villain_styles()
            return True

        # Only update the streak counter if this hand was an "all-in & called" event
        if hero_all_in_called:
            if hero_busted:
                self._busts_in_a_row += 1
            else:
                # All-in & called but NOT a bust → break the streak
                self._busts_in_a_row = 0

            # Check threshold for resampling
            if self._busts_in_a_row >= max(1, int(self.cfg.busts_in_row_for_resample)):
                self._resample_villain_styles()
                self._busts_in_a_row = 0
                resampled = True

        # If it wasn't an all-in & called hand, leave the streak unchanged.
        return resampled

    # -------- stats helpers (per-category) --------
    def _record_category_attempt(self, cat_key: Optional[str]) -> None:
        if not cat_key:
            return
        st = self.category_stats.setdefault(
            cat_key, {"attempts": 0, "wins": 0, "net": 0}
        )
        st["attempts"] += 1

    def _record_category_result(
        self, cat_key: Optional[str], hero_won: bool, hero_net: int
    ) -> None:
        if not cat_key:
            return
        st = self.category_stats.setdefault(
            cat_key, {"attempts": 0, "wins": 0, "net": 0}
        )
        if hero_won:
            st["wins"] += 1
        st["net"] += hero_net

    # -------- main simulation loop --------
    def simulate(self) -> None:
        for hand_index in range(self.cfg.num_hands):
            # Ensure hero has chips (reload if possible)
            if not self.hero.reload_if_needed():
                print("[SIM] Hero bankroll exhausted - stopping early.")
                break

            # Top-off if under threshold (configurable)
            self.hero.top_off_to_buyin_if_below(self.cfg.topup_threshold)
            hero_stack_before = self.hero.stack

            # Post blinds before dealing (hero only)
            sb = (self.button + 1) % self.cfg.num_seats
            bb = (self.button + 2) % self.cfg.num_seats
            self.hero.start_hand()  # resets posted for hero
            self.hero.post_blinds(sb, bb, self.cfg.small_blind, self.cfg.big_blind)
            hero_posted = self.hero.posted

            # New deck + deal
            deck = Deck()
            deck.shuffle()
            for p in self.players:
                # For consistency, keep start_hand() on all players; it only resets posted on hero.
                if p is not self.hero:
                    p.start_hand()
                p.receive_hand(deck.deal(5))

            # Deal the board streets separately for future expansion
            flop = deck.deal(3)
            turn = deck.deal(1)
            river = deck.deal(1)
            board = flop + turn + river

            # Hero decision (ALL_IN or FOLD) per hero_range
            ctx_hero = {"street": "preflop"}
            hero_action = self.hero.decide(ctx_hero)

            resampled_this_hand = False
            hero_busted = False
            hero_shove_category: Optional[str] = None

            if hero_action == Action.FOLD:
                # If hero folds, we still log the hand (board omitted for brevity)
                hero_all_in_called = False  # folded; not an all-in & called event
                booked = 0
                resampled_this_hand = self._maybe_resample_after_hand(
                    booked, hero_all_in_called, hero_busted=False
                )

                log = HandLog(
                    hand_index=hand_index,
                    button_seat=self.button,
                    hero_seat=self.hero.seat,
                    hero_stack_before=hero_stack_before,
                    hero_posted=hero_posted,
                    hero_hand=self.hero.hand[:],  # shallow copy
                    flop=[],
                    turn=[],
                    river=[],
                    num_callers_actual=0,
                    opponents=[],
                    pot_total=hero_posted,
                    winners=[],
                    winners_names=[],
                    hero_won=False,
                    hero_net=-hero_posted,
                    hero_folded_pre=True,
                    resampled_this_hand=resampled_this_hand,
                    contenders_info=[],
                    hero_shove_category=None,
                )
                self.logs.append(log)
                self.playable_flags.append(0)
                self.bankroll_history.append(self.hero.total_wealth())
                self.button = (self.button + 1) % self.cfg.num_seats
                for p in self.players:
                    p.clear_hand()
                continue

            # Hero intends to shove: capture *first* category key he matches (ordered registry)
            hero_shove_category = first_matching_category(
                self.hero.hand, self.cfg.hero_range
            )
            self._record_category_attempt(hero_shove_category)

            # Villains decide whether to call facing an all-in
            ctx_v = {"street": "preflop", "hero_all_in": True} #context
            callers = [p for p in self.players[1:] if p.decide(ctx_v) == Action.CALL]

            # Hero shoves his stack
            hero_allin_amt = self.hero.all_in()

            # Pot model:
            #   Each caller must match the *total* that hero put in the pot this hand (blinds + all-in).
            #   So: pot = (hero_posted + hero_allin_amt) * (1 + num_callers)
            pot = (hero_posted + hero_allin_amt) * (1 + len(callers))

            # Showdown among hero + callers
            contenders = [self.hero] + callers
            evals = []
            for p in contenders:
                val, best5 = evaluate_plo5_with_best(p.hand, board)
                evals.append((p, val, best5, category_name_from_value(val)))
            best_val = max(evals, key=lambda e: e[1])[1]
            winners = [p for (p, v, b5, cat) in evals if v == best_val]
            winners_seats = [p.seat for p in winners]
            winners_names = [p.name for p in winners]
            share = pot // max(1, len(winners))

            # Hero result accounting:
            hero_won = any(p.is_hero for p in winners)
            if hero_won:
                self.hero.win(share)
                # Hero net = share - (what he put in this hand: posted blinds + all-in)
                hero_net = share - (hero_allin_amt + hero_posted)
            else:
                hero_net = -(hero_allin_amt + hero_posted)

            # Log contender details (hole + best5 + made-hand category)
            contenders_info = []
            for p, v, b5, cat_name in evals:
                info = {
                    "is_hero": bool(p.is_hero),
                    "seat": p.seat,
                    "name": p.name,
                    "style": p.style if p.style else "",
                    "hole": hand_str(p.hand),
                    "best5": hand_str(b5),
                    "category": cat_name,
                    "value": v,
                    "won_share": (share if p in winners else 0),
                }
                contenders_info.append(info)

            # show hero first, then winners (If the player is the hero → not True = False = 0, If the player is a villain → not False = True = 1)
            # Higher winnings → more negative value → sorts earlier.
            contenders_info.sort(key=lambda x: (not x["is_hero"], -x["won_share"]))

            # End-of-hand booking + “session” resample if configured
            hero_all_in_called = len(callers) > 0
            booked = self.hero.book_profits_if_needed()
            hero_busted = self.hero.stack == 0
            resampled_this_hand = self._maybe_resample_after_hand(
                booked, hero_all_in_called, hero_busted
            )

            # Update per-category stats
            self._record_category_result(hero_shove_category, hero_won, hero_net)

            # Log everything
            log = HandLog(
                hand_index=hand_index,
                button_seat=self.button,
                hero_seat=self.hero.seat,
                hero_stack_before=hero_stack_before,
                hero_posted=hero_posted,
                hero_hand=self.hero.hand[:],
                flop=flop[:],
                turn=turn[:],
                river=river[:],
                num_callers_actual=len(callers),
                pot_total=pot,
                winners=winners_seats[:],
                winners_names=winners_names[:],
                hero_won=hero_won,
                hero_net=hero_net,
                hero_folded_pre=False,
                resampled_this_hand=resampled_this_hand,
                contenders_info=contenders_info,
                hero_shove_category=hero_shove_category,
            )
            self.logs.append(log)
            self.playable_flags.append(1)
            self.bankroll_history.append(self.hero.total_wealth())

            # Rotate button; clear hands
            self.button = (self.button + 1) % self.cfg.num_seats
            for p in self.players:
                p.clear_hand()

    # ==================================================================
    # REPORTING: SUMMARY, CATEGORY STATS, LAST N HANDS, CSV, PLOT
    # ==================================================================

    def print_summary(self) -> None:
        total = len(self.bankroll_history)
        played = sum(self.playable_flags)
        final_total = self.hero.total_wealth()
        print("=== Simulation Summary ===")
        print(f"Hands attempted: {self.cfg.num_hands}")
        print(
            f"Hands actually simulated: {total}"
        )  # If bankroll gets exhausted, simulation stops
        print(f"Hands hero shoved (played): {played}")
        print(f"Final bankroll + on-table: ${final_total}")
        print(
            f"Hero on-table stack: ${self.hero.stack}, bankroll: ${self.hero.bankroll}"
        )
        print("")
        self.print_category_stats()

    def print_category_stats(self) -> None:
        """
        Show per-category hero performance:
          - Attempts: how many times hero shoved with that category
          - Wins: number of showdowns won (including chopped, counted as win in this implementation)
          - Win%: wins/attempts
          - Net$: total net dollars across all hands in that category
        """
        if not self.category_stats:
            print("No hero shove-category stats recorded.")
            return
        print("=== Hero Shove-Category Performance ===")
        rows = []
        for key, st in self.category_stats.items():
            att = st["attempts"]
            wins = st["wins"]
            net = st["net"]
            winpct = (wins / att * 100.0) if att > 0 else 0.0
            # Store both float and formatted string for winpct
            rows.append((key, att, wins, winpct, f"{winpct:.1f}%", net))

        # Sort by win percentage (descending)
        rows.sort(key=lambda r: r[3], reverse=True)

        print("\n=== Hero Hand Category Stats ===")
        print(f"{'Category':40} {'Attempts':>8} {'Wins':>6} {'Win%':>7} {'Net$':>10}")
        for r in rows:
            print(f"{r[0]:40} {r[1]:8d} {r[2]:6d} {r[4]:>7} {r[5]:10d}")

    def save_logs_csv(self, path: str = "hand_logs.csv") -> None:
        """
        Save detailed per-hand logs for downstream analysis. The 'contenders_info' field
        includes all showdown players with their hole, best-5, category, and win-share.
        """
        fieldnames = [
            "hand_index",
            "button_seat",
            "hero_stack_before",
            "hero_posted",
            "hero_hand",
            "hero_shove_category",
            "flop",
            "turn",
            "river",
            "num_callers_actual",
            "pot_total",
            "winners",
            "winners_names",
            "hero_won",
            "hero_net",
            "hero_folded_pre",
            "resampled_this_hand",
            "contenders_info",
        ]
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fieldnames)
            w.writeheader()
            for log in self.logs:
                parts = []
                for ci in log.contenders_info:
                    parts.append(
                        f"{ci['seat']}|{ci['name']}|{ci['style']}|{ci['hole']}|{ci['best5']}|{ci['category']}|{ci['won_share']}"
                    )
                row = {
                    "hand_index": log.hand_index,
                    "button_seat": log.button_seat,
                    "hero_stack_before": log.hero_stack_before,
                    "hero_posted": log.hero_posted,
                    "hero_hand": hand_str(log.hero_hand),
                    "hero_shove_category": (log.hero_shove_category or ""),
                    "flop": hand_str(log.flop),
                    "turn": hand_str(log.turn),
                    "river": hand_str(log.river),
                    "num_callers_actual": log.num_callers_actual,
                    "pot_total": log.pot_total,
                    "winners": ",".join(map(str, log.winners)),
                    "winners_names": ",".join(log.winners_names),
                    "hero_won": int(log.hero_won),
                    "hero_net": log.hero_net,
                    "hero_folded_pre": int(log.hero_folded_pre),
                    "resampled_this_hand": int(log.resampled_this_hand),
                    "contenders_info": " ; ".join(
                        parts
                    ),  # seat|name|style|hole|best5|category|won_share
                }
                w.writerow(row)
        print(f"[CSV] Wrote {len(self.logs)} rows to {path}")

    def save_category_stats_csv(self, path: str = "category_stats.csv") -> None:
        """
        Save summary of hero shove-category performance:
          category, attempts, wins, win_pct, net
        """
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["category", "attempts", "wins", "win_pct", "net"])
            # Build rows first so we can sort by win%
            rows = []
            for key, st in self.category_stats.items():
                att = st["attempts"]
                wins = st["wins"]
                net = st["net"]
                winpct = wins / att if att > 0 else 0.0
                rows.append((key, att, wins, winpct, net))
            # Sort by win% desc
            rows.sort(key=lambda r: r[3], reverse=True)
            for key, att, wins, winpct, net in rows:
                w.writerow([key, att, wins, f"{winpct:.4f}", net])
        print(f"[CSV] Wrote category stats to {path}")

    def plot_bankroll(self, path: str = "bankroll.png") -> None:
        """Plot hero total wealth (bankroll + on-table stack) across hands."""
        if not self.bankroll_history:
            print("[Plot] No bankroll history to plot.")
            return
        plt.figure(figsize=(9, 4))
        plt.plot(self.bankroll_history)
        plt.title("Hero total wealth (bankroll + on-table stack) over hands")
        plt.xlabel("Hand index")
        plt.ylabel("Dollars")
        plt.grid(alpha=0.4)
        plt.tight_layout()
        plt.savefig(path, dpi=150)
        plt.close()
        print(f"[Plot] Saved bankroll chart to {path}")
