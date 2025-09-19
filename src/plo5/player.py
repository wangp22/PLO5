from typing import List, Dict, Optional
from .cards import Card
from .policy import BasePolicy

# ======================================================================
# PLAYER (Hero and Villain share a class; policy controls behavior)
# ======================================================================


class Player:
    """
    Hero:
      - Tracks bankroll + on-table stack
      - Posts blinds from stack
      - Tops off to buyin when below threshold (if bankroll allows)
      - Shoves all-in when policy says ALL_IN
      - Books profits after hand if stack >= session_goal (excess to bankroll, reset stack to buyin)
      - Reloads when stack hits 0 (if bankroll allows)

    Villain:
      - Abstracted stack (only need their decisions, assumes infinite bankroll and stack)
      - Calls hero’s all-in based on style’s range
    """

    def __init__(
        self,
        seat: int,
        name: str,
        policy: BasePolicy,
        *,
        is_hero: bool = False,
        buyin: int = 0,
        session_goal: int = 0,
        starting_bankroll: int = 0,
        style: Optional[str] = None,
    ):
        # --- validate style early ---
        if is_hero:
            # Ensure logs don’t show style=None for hero, hero uses HeroAllInPolicy, not style
            style = style or "hero"
        else:
            # Villains must always have a valid style
            assert style in {
                "nit",
                "tight",
                "normal",
                "maniac",
            }, f"Non-hero must have a valid style, got: {style}"

        self.seat = seat
        self.name = name
        self.policy = policy
        self.is_hero = is_hero
        self.style = style  # 'nit'/'tight'/'normal'/'maniac' or 'hero'
        self.hand: List[Card] = []
        self.posted = 0
        self.buyin = buyin
        self.session_goal = session_goal
        if is_hero:
            if starting_bankroll < buyin:
                raise ValueError("Not enough starting bankroll for initial buyin")
            self.stack = buyin
            self.bankroll = starting_bankroll - buyin
        else:
            self.stack = 0
            self.bankroll = 0

    def start_hand(self):
        self.posted = 0

    def receive_hand(self, cards: List[Card]):
        self.hand = cards

    def clear_hand(self):
        self.hand = []

    def top_off_to_buyin_if_below(self, threshold: int) -> int:
        """
        If hero stack < threshold, top off to full buyin (if bankroll covers).
        Returns the amount moved from bankroll to stack.
        """
        if not self.is_hero or threshold <= 0:
            return 0
        if self.stack < threshold:
            need = self.buyin - self.stack
            if need > 0 and self.bankroll >= need:
                self.bankroll -= need
                self.stack += need
                return need
        return 0

    def post_blinds(
        self, sb_seat: int, bb_seat: int, small_blind: int, big_blind: int
    ) -> None:
        if not self.is_hero:
            return
        if self.seat == sb_seat:
            amt = min(small_blind, self.stack)
            self.stack -= amt
            self.posted += amt
        if self.seat == bb_seat:
            amt = min(big_blind, self.stack)
            self.stack -= amt
            self.posted += amt

    def all_in(self) -> int:
        """Hero shoves entire current stack; returns the all-in amount (stack goes to 0)."""
        if not self.is_hero:
            return 0
        amt = self.stack
        self.stack = 0
        return amt

    def win(self, amount: int) -> None:
        if self.is_hero:
            self.stack += amount

    def book_profits_if_needed(self) -> int:
        """
        If hero stack >= session_goal, move excess (stack - buyin) into bankroll and reset stack to buyin.
        Return the amount booked.
        """
        if not self.is_hero or self.session_goal <= 0:
            return 0
        if self.stack >= self.session_goal:
            excess = self.stack - self.buyin
            if excess > 0:
                self.bankroll += excess
                self.stack = self.buyin
                return excess
        return 0

    def reload_if_needed(self) -> bool:
        """
        If hero stack == 0, try to reload a full buyin from bankroll.
        Return True if ready to play this hand (either had chips or reloaded).
        """
        if not self.is_hero:
            return True
        if self.stack > 0:
            return True
        if self.bankroll >= self.buyin:
            self.bankroll -= self.buyin
            self.stack = self.buyin
            return True
        return False

    def total_wealth(self) -> int:
        return (self.bankroll + self.stack) if self.is_hero else 0

    def decide(self, context: Dict) -> str:
        """Defer to policy (HeroAllInPolicy or FacingAllInCallPolicy)."""
        return self.policy.decide(self, context)
