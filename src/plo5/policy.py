from typing import Dict
from .categories import first_matching_category
from .config import StrategyRange, SimulationConfig
from typing import TYPE_CHECKING


if TYPE_CHECKING:
    from .player import Player
# ======================================================================
# ACTIONS & POLICIES
# ======================================================================


class Action:
    FOLD = "fold"
    CALL = "call"
    ALL_IN = "all_in"
    NONE = "none"


class BasePolicy:
    """Interface for decision policies."""

    def decide(self, player: "Player", context: Dict) -> str:
        raise NotImplementedError


class HeroAllInPolicy(BasePolicy):
    """
    Hero shoves IFF his hand matches at least one category in hero_range.
    (I.e., hero still behaves like a “style,” but his style is controlled directly
    by hero_range toggles.)
    """

    def __init__(self, hero_range_cfg: StrategyRange):
        self.hero_range_cfg = hero_range_cfg

    def decide(self, player: "Player", context: Dict) -> str:
        return (
            Action.ALL_IN
            if first_matching_category(player.hand, self.hero_range_cfg)
            else Action.FOLD
        )


class FacingAllInCallPolicy(BasePolicy):
    """
    Villain calls IFF their hand matches the range for their *style* (nit, maniac, etc).
    """

    def __init__(self, style: str, sim_cfg: SimulationConfig):
        self.style = style
        self.cfg = sim_cfg

    def _range_for_style(self) -> StrategyRange:
        if self.style == "nit":
            return self.cfg.opp_nit_range
        if self.style == "tight":
            return self.cfg.opp_tight_range
        if self.style == "normal":
            return self.cfg.opp_normal_range
        if self.style == "maniac":
            return self.cfg.opp_maniac_range
        return self.cfg.opp_normal_range

    def decide(self, player: "Player", context: Dict) -> str:
        if not context.get("hero_all_in", False):
            return Action.NONE
        return (
            Action.CALL
            if first_matching_category(player.hand, self._range_for_style())
            else Action.FOLD
        )
