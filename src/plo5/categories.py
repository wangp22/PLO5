from typing import List, Dict, Tuple, Optional, TYPE_CHECKING
from collections import Counter
from .cards import Card, hand_str
from .constants import (
    RANK_TO_INDEX,
    BROADWAY
)

if TYPE_CHECKING:
    from .config import StrategyRange


# ======================================================================
# CATEGORY SYSTEM: 6 FAMILIES + SUBCATEGORIES (1. Aces, 2. High Cards, 3. Rundowns, 4, Suited Ace, 5. Pair Plus Hands, 6. Marginal Hands)
# ======================================================================
#
# IMPORTANT: Code classify hands by scanning CATEGORY_FUNCS in order and
# returning the FIRST match. "Best" hands come first; broad
# catch-alls come last. This is how we make, e.g., “big_9plus_headed_SA”
# outrank “big_9plus_DS”.
#
# Code also provide EXAMPLES for each category using Unicode suits.
# Note: Hole cards are 5 cards in this simulator.

# ---- Tunables (initialized once at startup via set_tunables) ----
class _CategoryEnv:
    """
    Read-only environment for hands thresholds.

    Stores integer indices (e.g. 0=deuce, 1=trey ...) derived from rank characters (e.g. "3", "T", "A").
    Conversion is handled by the static helper `_rank_char_to_index`.

    Attributes
    ----------
    rundown_lowest_rank_idx : int
        Minimum rank index allowed at the bottom of rundowns (e.g. 3 means 34567 is ok, 23456 not ok)
    sa_connected_min_low_idx : int
        Minimum rank index allowed as the low card in suited-ace connected categories (e.g. 5 means A5678 is ok, A4567 not ok)
    """
    @staticmethod
    def _rank_char_to_index(ch: str) -> int:
        """Convert a rank string like '3','T','A' to an index (0=deuce)."""
        ch = ch.upper()
        if ch not in RANK_TO_INDEX:
            raise ValueError(f"Invalid rank: {ch}")
        return RANK_TO_INDEX[ch]
    
    def __init__(self, rundown_lowest_rank: str = "3", sa_connected_min_low: str = "3"):
        self.rundown_lowest_rank_idx = self._rank_char_to_index(rundown_lowest_rank)
        self.sa_connected_min_low_idx = self._rank_char_to_index(sa_connected_min_low)

    def set(self, *, rundown_lowest_rank: Optional[str] = None,
                  sa_connected_min_low: Optional[str] = None) -> None:
        if rundown_lowest_rank is not None:
            self.rundown_lowest_rank_idx = self._rank_char_to_index(rundown_lowest_rank)
        if sa_connected_min_low is not None:
            self.sa_connected_min_low_idx = self._rank_char_to_index(sa_connected_min_low)

# Single module-local env; configured once from SimulationConfig at startup
_ENV = _CategoryEnv()

def set_tunables(*, rundown_lowest_rank: Optional[str] = None,
                       sa_connected_min_low: Optional[str] = None) -> None:
    """
    Called once at program startup, right after loading SimulationConfig, to push cfg values into _CategoryEnv
    All category predicates (_rundown_ok_low, _sa_connected_low_ok, etc.) will then use the updated thresholds.
    """
    _ENV.set(rundown_lowest_rank=rundown_lowest_rank,
             sa_connected_min_low=sa_connected_min_low)

# ---------- Low-level utilities used by category functions ----------


def _rank_list(hand: List[Card]) -> List[int]:
    return [c.rank_idx for c in hand]


def _rank_uniq_sorted_asc(hand: List[Card]) -> List[int]:
    return sorted(set(_rank_list(hand)))


def _suit_list(hand: List[Card]) -> List[str]:
    return [c.suit for c in hand]


def _suit_counts(hand: List[Card]) -> Dict[str, int]:
    return Counter(_suit_list(hand))


def _num_suits_ge2(hand: List[Card]) -> int:
    """How many suits appear at least twice in hand (used to detect DS/SS)."""
    return sum(1 for v in _suit_counts(hand).values() if v >= 2)


def _is_double_suited(hand: List[Card]) -> bool:
    """Whether a hand is double suited."""
    return _num_suits_ge2(hand) >= 2


def _is_single_suited(hand: List[Card]) -> bool:
    """Whether a hand is single suited."""
    return _num_suits_ge2(hand) == 1


def _has_suited_ace(hand: List[Card]) -> bool:
    """
    Return True if there exists an Ace whose suit appears at least twice.
    (We’re not requiring two suited aces here—that’s handled separately.)
    """
    suits = _suit_list(hand)
    return any(c.rank == "A" and suits.count(c.suit) >= 2 for c in hand)


def _is_all_high_9plus(hand: List[Card]) -> bool:
    """All five ranks are 9,T,J,Q,K,A."""
    return min(_rank_list(hand)) >= RANK_TO_INDEX["9"]


def _count_broadway(cards: List[Card], include_ace: bool = True) -> int:
    """
    Count broadway ranks among cards.
    If include_ace=False, treat A separately (useful for SA/AA filters).
    """
    if include_ace:
        return sum(1 for c in cards if c.rank in BROADWAY)
    else:
        return sum(1 for c in cards if c.rank in {"T", "J", "Q", "K"})


def _pair_info(hand: List[Card]) -> Dict[int, int]:
    """
    Map rank_idx -> 2 for ranks that form a pair.

    Example:
      Hand: [A♠, A♥, K♦, 7♣, 3♠]
      Return: {12: 2}   # 'A' is index 12, appears twice
    """
    counts = Counter(_rank_list(hand))
    return {r: n for r, n in counts.items() if n == 2}


def _two_pair_ranks(hand: List[Card]) -> Optional[Tuple[int, int]]:
    """
    Return the highest two pair ranks (hi, lo) if exactly two distinct pairs
    are present in the hand.

    Example:
      Hand: [A♠, A♥, K♦, K♣, 7♠]
      -> returns (12, 11)   # Ace=12 high pair, King=11 low pair
    """
    pairs = list(_pair_info(hand).keys())  # only pairs; trips/quads excluded
    if len(pairs) == 2:
        pairs.sort()
        return (pairs[1], pairs[0])  # (hi, lo)
    return None


# ---------- AA utilities ----------


def _has_AA(hand: List[Card]) -> bool:
    """Define AA hands as hole cards containing exactly two aces. Any more aces than two results in an significantly inferior hand."""
    return sum(1 for c in hand if c.rank == "A") == 2


def _AA_side_cards(hand: List[Card]) -> List[Card]:
    """Return the three non-Ace side cards for AA hands."""
    return [c for c in hand if c.rank != "A"]


def _AA_two_broadway(hand: List[Card]) -> bool:
    if not _has_AA(hand):
        return False
    return _count_broadway(_AA_side_cards(hand), include_ace=False) >= 2


def _AA_three_broadway(hand: List[Card]) -> bool:
    if not _has_AA(hand):
        return False
    return _count_broadway(_AA_side_cards(hand), include_ace=False) >= 3


def _AA_connectors3(hand: List[Card]) -> bool:
    """
    True iff an AA hand contains ANY 3-card consecutive run among its ranks.
    Counts A-K-Q as consecutive (Ace high).

    Does NOT count A-2 adjacency unless one uncomments the wheel code

    Examples that return True:
      AA + KQx         (A-K-Q present)
      AA + 789         (7-8-9 present)

    Examples that return False:
      AA + K78         (no 3-long run)
      AA + K35         (no 3-long run)
    """
    # must have exactly two Aces to be in the AA bucket
    if not _has_AA(hand):
        return False

    # distinct ranks among all five cards (two aces collapse to one rank)
    ranks = set(c.rank_idx for c in hand)
    if len(ranks) < 3:
        return False

    # Look for any r, r+1, r+2 present (this will count A-K-Q as 10,11,12 if present).
    # By default we do NOT treat A-2 adjacency; i.e., no wrap to 'low'.
    for r in ranks:
        if (r + 1 in ranks) and (r + 2 in ranks):
            return True

    # OPTIONAL: count A-2-3 as connected too (wheel):
    # if 12 in ranks and 0 in ranks and 1 in ranks:
    #     return True

    return False


def _AA_connectors2(hand: List[Card]) -> bool:
    """
    True iff an AA hand has at least one 2-card consecutive pair among its ranks
    (e.g., A-K, K-Q, 7-8), BUT does NOT have any 3-card consecutive run
    (so it doesn't overlap with _AA_connectors3).

    Does NOT count A-2 adjacency unless one uncomments the wheel code

    Examples that return True:
      AA + 78J    (7-8 counts as a connected pair)
      AA + K57    (K-A counts as a connected pair; no 3-long)

    Examples that return False:
      AA + 789    (that's a 3-long; belongs to _AA_connectors3 instead)
      AA + Q25    (no adjacent pair → False)
    """
    # must have exactly two Aces
    if not _has_AA(hand):
        return False

    # Exclude if it already qualifies as 3-long connected (more restrictive bucket)
    if _AA_connectors3(hand):
        return False

    ranks = set(c.rank_idx for c in hand)
    if len(ranks) < 2:
        return False

    # Any adjacent pair r, r+1 present? (This includes A-K as 11 & 12.)
    for r in ranks:
        if (r + 1) in ranks:
            return True

    # OPTIONAL: if you also want A-2 treated as connected, uncomment this:
    # if 12 in ranks and 0 in ranks:
    #     return True

    return False


def _AA_side_pair(hand: List[Card]) -> bool:
    """Side cards include a pair (e.g., AA77x)."""
    if not _has_AA(hand):
        return False
    non_ace_ranks = [c.rank_idx for c in _AA_side_cards(hand)]
    return any(v >= 2 for v in Counter(non_ace_ranks).values())


def _AA_other(hand: List[Card]) -> bool:
    """Catch-all AA that’s not any of the above (two/three broadway, connectors, side-pair)."""
    if not _has_AA(hand):
        return False
    return not (
        _AA_two_broadway(hand)
        or _AA_three_broadway(hand)
        or _AA_connectors3(hand)
        or _AA_connectors2(hand)
        or _AA_side_pair(hand)
    )


def _AA_suitedness(hand: List[Card]) -> Optional[str]:
    """
    For AA-only. Return:
      'DS'  -> both Aces are suited (with different suits)
      'SS'  -> exactly one Ace is suited
      'NSU' -> neither Ace is suited
    """
    aces = [c for c in hand if c.rank == "A"]
    if len(aces) != 2:
        return None
    suits = _suit_list(hand)
    seen = set()
    for a in aces:
        if suits.count(a.suit) >= 2:
            seen.add(a.suit)
    if len(seen) >= 2:
        return "DS"
    if len(seen) >= 1:
        return "SS"
    return "NSU"


def _AA_suitedness_is(hand: List[Card], kind: str) -> bool:

    return _has_AA(hand) and (_AA_suitedness(hand) == kind)


# ---------- Rundown structural analysis ----------


def _classify_rundown_unique5(uniq_asc: List[int]) -> Optional[str]:
    """
    Classify 5 distinct ranks (ascending) into a rundown subtype.

    Bracket notation in examples:
      - We show the full contiguous span from low to high and put brackets
        around any rank(s) that are missing. Example:
          4-[5]-6-7-8-9  means the present ranks are {4,6,7,8,9} and the missing rank is 5.

    Returns one of:
      'no_gap'                               e.g., 4-5-6-7-8
      'single_gap_bottom'                    e.g., 4-[5]-6-7-8-9       (span=6, missing low+1)
      'single_gap_middle'                    e.g., 4-5-[6]-7-8-9       (span=6, missing strictly between low+1 and high-1)
                                             or   4-5-6-[7]-8-9
      'double_consecutive_gaps_bottom'       e.g., 4-[5]-[6]-7-8-9-10  (span=7, missing {low+1, low+2})
      'double_consecutive_gaps_middle'       e.g., 4-5-6-[7]-[8]-9-10  (span=7, missing {k, k+1}, neither bottom-adjacent nor top-adjacent)
      'two_single_gaps_bottom_plus_other'    e.g., 4-[5]-6-[7]-8-9-10  (span=7, missing {low+1, x} with x != high-1 and not consecutive with low+1)
      'two_single_gaps_no_top'               e.g., 4-5-[6]-7-[8]-9-10  (span=7, two *non-consecutive* missings, neither is high-1)

    Policy: We are not interested in simulating rundowns with top gaps since it's well known that they are inferior to bottom or middle gaps type hands.
            Top-gap patterns returns None in this classifier, i.e. any case where a missing rank equals (high - 1).
      - Single gap: missing == high-1 → (returns None)
      - Two gaps: if either missing == high-1, or consecutive {high-2, high-1} → (returns None)

    Notes
    -----
    - Ranks are integer indices 0..12 for 2..A.
    - Input is normalized to a sorted set of 5 distinct ranks; otherwise returns None.
    """
    # normalize to exactly five unique, ascending ranks
    uniq_asc = sorted(set(uniq_asc))
    if len(uniq_asc) != 5:
        return None

    low, high = uniq_asc[0], uniq_asc[-1]
    span = high - low + 1

    # compute which ranks are missing inside the [low..high] span
    full = set(range(low, high + 1))
    missing = sorted(full.difference(uniq_asc))  # ensures m1 <= m2 when two

    # No gap: perfect 5 in a row
    if span == 5 and len(missing) == 0:
        return "no_gap"

    # Single gap: exactly 1 missing inside the span of 6
    if span == 6 and len(missing) == 1:
        m = missing[0]
        if m == low + 1:
            return "single_gap_bottom"
        if m == high - 1:
            # disallow top-adjacent gap
            return None
        # otherwise it's a middle gap (strictly between bottom and top adjacents)
        return "single_gap_middle"

    # Two gaps: exactly 2 missing inside the span of 7
    if span == 7 and len(missing) == 2:
        m1, m2 = missing  # sorted

        # Consecutive missing → double-consecutive gaps
        if m2 == m1 + 1:
            # bottom-consecutive {low+1, low+2}
            if m1 == low + 1:
                return "double_consecutive_gaps_bottom"
            # top-consecutive {high-2, high-1} is disallowed
            if m2 == high - 1:
                return None
            # otherwise the consecutive pair is in the middle
            return "double_consecutive_gaps_middle"

        # Non-consecutive missing → two separate single gaps
        # Any top-adjacent missing is disallowed
        if m1 == high - 1 or m2 == high - 1:
            return None

        # bottom + any other non-top gap
        if m1 == low + 1:
            return "two_single_gaps_bottom_plus_other"

        # both missings are non-top and not bottom-adjacent
        return "two_single_gaps_no_top"

    # Out of scope: spans larger than 7 imply >2 gaps; not classified
    return None


def _rundown_ok_low(uniq_asc: List[int]) -> bool:
    """Rundowns must start at or above configured lower bound."""
    return bool(uniq_asc) and (uniq_asc[0] >= _ENV.rundown_lowest_rank_idx)


def _rundown_base(hand: List[Card], want: str) -> bool:
    """Check if hand is a specific rundown subtype."""
    uniq = _rank_uniq_sorted_asc(hand)
    if len(uniq) != 5:
        return False
    if not _rundown_ok_low(uniq):
        return False
    return _classify_rundown_unique5(uniq) == want


# ---------- Suited-Ace utilities (for SA (Suited Ace) family, NOT AA) ----------


def _non_ace_cards(hand: List[Card]) -> List[Card]:
    return [c for c in hand if c.rank != "A"]


def _sa_connected_low_ok(cards: List[Card]) -> bool:
    """
    Check that connected cards start above the configured low bound.
    Safe to call with subsets (may be empty); returns False if no cards.
    """
    if not cards:
        return False
    return min(c.rank_idx for c in cards) >= _ENV.sa_connected_min_low_idx


def _non_ace_all_connected(cards: List[Card]) -> bool:
    """
    True iff the non-Ace cards form a perfect 4-card straight (e.g., 5-6-7-8).
    SA connected checks only the non-ace four cards are perfectly consecutive, connection to Ace itself not considered.

    Notes
    -----
    - Input must be exactly 4 non-Ace cards.
    """

    if len(cards) != 4 or any(c.rank == "A" for c in cards):
        return False

    ranks = sorted(set(c.rank_idx for c in cards))
    if len(ranks) != 4:
        return False
    low, high = ranks[0], ranks[-1]
    return high - low == 3


def _non_ace_three_connected(cards: List[Card]) -> bool:
    """
    True iff the 4 non-Ace cards contain at least a 3-card connected block
    (e.g., 3-4-5-x, or x-6-7-8), but NOT all 4 connected
    (i.e., not a perfect straight like 5-6-7-8).
    SA connected checks only the non-ace four cards are perfectly consecutive, connection to Ace itself not considered.

    Notes
    -----
    - Input must be exactly 4 non-Ace cards.
    - Uses set() to collapse duplicates; if distinct ranks < 3, return False.
    - Excludes the case where all 4 ranks are consecutive.
    """
    if len(cards) != 4 or any(c.rank == "A" for c in cards):
        return False

    ranks = sorted(set(c.rank_idx for c in cards))
    if len(ranks) < 3:
        return False

    # Exclude the case where all 4 are connected
    if _non_ace_all_connected(cards):
        return False

    # Look for any 3-long consecutive block among the distinct ranks
    for r in ranks:
        if (r + 1 in ranks) and (r + 2 in ranks):
            return True
    return False


def _non_ace_pair_present(cards: List[Card]) -> bool:
    """There is a pair among the 4 non-Aces."""
    return any(v >= 2 for v in Counter(c.rank_idx for c in cards).values())


def _sa_SS(hand):
    return _is_single_suited(hand) and _has_suited_ace(hand)


def _sa_DS(hand):
    return _is_double_suited(hand) and _has_suited_ace(hand)


# ---------- Marginal utilities ----------


def _big_non_ace_pair_rank(hand) -> Optional[int]:
    """
    Return rank_idx of a non-Ace pair that’s T or higher (TT+),
    and ensure it’s not AA.
    """
    if _has_AA(hand):
        return None
    pairs = list(_pair_info(hand).keys())  # only pairs, trips/quads excluded
    if len(pairs) != 1:
        return None
    r = pairs[0]
    if r >= RANK_TO_INDEX["T"] and r != RANK_TO_INDEX["A"]:
        return r
    return None


def _danglers_connected_count_to_rank(hand: List[Card], pair_rank: int) -> int:
    """
    Count how many non-pair cards are connected to the given pair rank by a chain
    of ±1 rank steps among the ranks present in the hand.

    Examples
    --------
    - QQJ32:   Reachable from Q via ±1 steps among present ranks: {J} -> count = 1
    - QQJT2:   Reachable from Q: {J, T} via Q–J–T -> count = 2
    - QQKAT:   Reachable from Q: {K, A} via Q–K–A -> count = 2
    - QQ974:   Reachable from Q: {} (no 9, no 11) -> count = 0

    Notes
    -----
    - No wrap-around (A–2) adjacency; A–K *is* adjacent (12–11 == 1).
    - Uses unique ranks (set) so duplicates don’t inflate the count.
    - Returns an integer in [0, number_of_other_unique_ranks].
    """
    # Unique ranks other than the pair's rank
    others = set(r for r in _rank_list(hand) if r != pair_rank)

    if not others:
        return 0

    # Graph nodes are the pair rank plus the other ranks present.
    nodes = others | {pair_rank}

    # BFS/DFS from the pair_rank using ±1 edges restricted to ranks present.
    visited = set([pair_rank])
    frontier = [pair_rank]

    while frontier:
        r = frontier.pop()
        for nbr in (r - 1, r + 1):
            if nbr in nodes and nbr not in visited:
                visited.add(nbr)
                frontier.append(nbr)

    # Exclude the pair node itself; only count connected "danglers".
    return len(visited - {pair_rank})


# ======================================================================
# CATEGORIES (ORDER MATTERS): "Best" starting hand to "Worst".
# Each function returns bool. Each has examples and explanation.
# ======================================================================


# ---------------------------
# 1) ACES (PAIR OF ACES / AA)
# Order of strength (inside each suitedness): 3 Broadways > 2 Broadways > 3 connectors > 2 connectors > side pair > other
# Suitedness groups ordered as DS > SS > NSU in the CATEGORY_FUNCS registry.
# For AA hands, DS, SS refers to double suited and single suited ACES, as opposed to suited non-ace cards.
# ---------------------------


# AA, Double-Suited
def cat_AA_DS_3BW(hand: List[Card]) -> bool:
    """
    AA with DOUBLE-SUITED Aces and three broadway side cards (T/J/Q/K).
    Example:
      A♠ A♥ K♠ Q♥ J♦
    """
    return _AA_suitedness_is(hand, "DS") and _AA_three_broadway(hand)


def cat_AA_DS_2BW(hand: List[Card]) -> bool:
    """
    AA DS with two broadway side cards.
    Example:
      A♠ A♥ K♠ Q♥ 7♦
    """
    return _AA_suitedness_is(hand, "DS") and _AA_two_broadway(hand)


def cat_AA_DS_conn3(hand: List[Card]) -> bool:
    """
    AA DS with three connected side cards (e.g., 7-8-9).
    Example:
      A♠ A♥ 7♠ 8♥ 9♦
    """
    return _AA_suitedness_is(hand, "DS") and _AA_connectors3(hand)


def cat_AA_DS_conn2(hand: List[Card]) -> bool:
    """
    AA DS with at least a two-rank connection among side cards, but not fully 3-long.
    Example:
      A♠ A♥ 8♠ 9♥ K♦
    """
    return _AA_suitedness_is(hand, "DS") and _AA_connectors2(hand)


def cat_AA_DS_pair(hand: List[Card]) -> bool:
    """
    AA DS with a side pair (e.g., 7-7-x).
    Example:
      A♠ A♥ 7♠ 7♥ K♦
    """
    return _AA_suitedness_is(hand, "DS") and _AA_side_pair(hand)


def cat_AA_DS_other(hand: List[Card]) -> bool:
    """
    AA DS that isn’t caught by the above subcategories.
    Example:
      A♠ A♥ 9♠ 5♥ 2♦
    """
    return _AA_suitedness_is(hand, "DS") and _AA_other(hand)


# AA, Single-Suited
def cat_AA_SS_3BW(hand: List[Card]) -> bool:
    """AA SS with three broadway side cards."""
    return _AA_suitedness_is(hand, "SS") and _AA_three_broadway(hand)


def cat_AA_SS_2BW(hand: List[Card]) -> bool:
    """AA SS with two broadway side cards."""
    return _AA_suitedness_is(hand, "SS") and _AA_two_broadway(hand)


def cat_AA_SS_conn3(hand: List[Card]) -> bool:
    """AA SS with three connected side cards."""
    return _AA_suitedness_is(hand, "SS") and _AA_connectors3(hand)


def cat_AA_SS_conn2(hand: List[Card]) -> bool:
    """AA SS with at least a two-rank side connection."""
    return _AA_suitedness_is(hand, "SS") and _AA_connectors2(hand)


def cat_AA_SS_pair(hand: List[Card]) -> bool:
    """AA SS with a side pair."""
    return _AA_suitedness_is(hand, "SS") and _AA_side_pair(hand)


def cat_AA_SS_other(hand: List[Card]) -> bool:
    """AA SS: other."""
    return _AA_suitedness_is(hand, "SS") and _AA_other(hand)


# AA, Not Suited
def cat_AA_NSU_3BW(hand: List[Card]) -> bool:
    return _AA_suitedness_is(hand, "NSU") and _AA_three_broadway(hand)


def cat_AA_NSU_2BW(hand: List[Card]) -> bool:
    return _AA_suitedness_is(hand, "NSU") and _AA_two_broadway(hand)


def cat_AA_NSU_conn3(hand: List[Card]) -> bool:
    return _AA_suitedness_is(hand, "NSU") and _AA_connectors3(hand)


def cat_AA_NSU_conn2(hand: List[Card]) -> bool:
    return _AA_suitedness_is(hand, "NSU") and _AA_connectors2(hand)


def cat_AA_NSU_pair(hand: List[Card]) -> bool:
    return _AA_suitedness_is(hand, "NSU") and _AA_side_pair(hand)


def cat_AA_NSU_other(hand: List[Card]) -> bool:
    return _AA_suitedness_is(hand, "NSU") and _AA_other(hand)


# ---------------------------
# 2) HIGH CARDS (all 9 or higher)
# ---------------------------


def cat_big_9plus_headed_SA(hand: List[Card]) -> bool:
    """
    Big cards headed by a *suited Ace*: all five ranks are 9+ and there exists
    an Ace that is suited (i.e., has at least one same-suit partner).

    Examples:
      A♠ K♠ Q♦ J♥ T♣   (A♠ has a ♠ partner K♠, all 9+)
      A♥ Q♥ K♦ J♦ T♣   (A♥ has ♥ partner Q♥, all 9+)
    """
    return _not_AA(hand) and _is_all_high_9plus(hand) and _has_suited_ace(hand)


def cat_big_9plus_DS(hand: List[Card]) -> bool:
    """
    Big cards, double-suited: among the five cards there are *two* different suits
    each occurring at least twice (i.e., two separate suits with 2+ occurrences).
    All ranks must be 9+.

    Example:
      K♠ Q♠ J♥ T♥ 9♦  (♠ occurs twice, ♥ occurs twice; all ranks 9+)
    """
    return _not_AA(hand) and _is_all_high_9plus(hand) and _is_double_suited(hand)


def cat_big_9plus_SS(hand: List[Card]) -> bool:
    """
    Big cards, single-suited: exactly one suit appears 2+ times, and no second suit
    meets that threshold. All ranks are 9+.

    Example:
      K♠ Q♠ J♦ T♥ 9♣  (only ♠ has a pair; all ranks 9+)
    """
    return _not_AA(hand) and _is_all_high_9plus(hand) and _is_single_suited(hand)


# ---------------------------
# 3) RUNDOWNS (connected-ish 5 unique ranks, controlled by "rundown_lowest_rank")
# DS is more restrictive than SS. No-gap > single-gap > double-consecutive-gaps > two-single-gaps.
# Top-gap patterns are excluded for single-/double-gap variants by design, since hands with top gaps are weak.
# ---------------------------


def cat_run_no_gap_DS(hand: List[Card]) -> bool:
    """
    Perfect 5-long straight in hole (e.g., 5-6-7-8-9) AND double-suited.

    Example:
      5♠ 6♠ 7♥ 8♥ 9♦  (no gaps; DS across ♠ and ♥)
    """
    return _rundown_base(hand, "no_gap") and _is_double_suited(hand)


def cat_run_no_gap_SS(hand: List[Card]) -> bool:
    """
    Perfect 5-long straight in hole AND single-suited.

    Example:
      5♠ 6♠ 7♦ 8♥ 9♣  (no gaps; only ♠ repeats)
    """
    return _rundown_base(hand, "no_gap") and _is_single_suited(hand)


def cat_run_single_gap_bottom_DS(hand: List[Card]) -> bool:
    """
    Single gap at the bottom (e.g., 4,6,7,8,9) with double-suitedness,
    and lowest rank >= rundown_lowest_rank.

    Example:
      4♠ 6♠ 7♥ 8♥ 9♦  (gap at 5; DS)
    """
    return _rundown_base(hand, "single_gap_bottom") and _is_double_suited(hand)


def cat_run_single_gap_bottom_SS(hand: List[Card]) -> bool:
    """
    Single bottom gap, single-suited.

    Example:
      4♠ 6♠ 7♦ 8♥ 9♣
    """
    return _rundown_base(hand, "single_gap_bottom") and _is_single_suited(hand)


def cat_run_single_gap_middle_DS(hand: List[Card]) -> bool:
    """
    Single gap in the middle (e.g., 4,5,7,8,9 or 4,5,6,8,9), double-suited.

    Example:
      4♠ 5♠ 7♥ 8♥ 9♦  (missing 6; DS)
    """
    return _rundown_base(hand, "single_gap_middle") and _is_double_suited(hand)


def cat_run_single_gap_middle_SS(hand: List[Card]) -> bool:
    """
    Single middle gap, single-suited.

    Example:
      4♠ 5♠ 7♦ 8♥ 9♣
    """
    return _rundown_base(hand, "single_gap_middle") and _is_single_suited(hand)


def cat_run_double_consec_gaps_bottom_DS(hand: List[Card]) -> bool:
    """
    Two consecutive missing ranks at the bottom (e.g., 4,7,8,9,T), double-suited.

    Example:
      4♠ 7♠ 8♥ 9♥ T♦  (missing 5,6; DS)
    """
    return _rundown_base(hand, "double_consecutive_gaps_bottom") and _is_double_suited(
        hand
    )


def cat_run_double_consec_gaps_bottom_SS(hand: List[Card]) -> bool:
    """
    Two consecutive missing ranks at the bottom, single-suited.

    Example:
      4♠ 7♠ 8♦ 9♥ T♣
    """
    return _rundown_base(hand, "double_consecutive_gaps_bottom") and _is_single_suited(
        hand
    )


def cat_run_double_consec_gaps_middle_DS(hand: List[Card]) -> bool:
    """
    Two consecutive missing ranks in the middle (e.g., 4,5,8,9,T), double-suited.

    Example:
      4♠ 5♠ 8♥ 9♥ T♦  (missing 6,7; DS)
    """
    return _rundown_base(hand, "double_consecutive_gaps_middle") and _is_double_suited(
        hand
    )


def cat_run_double_consec_gaps_middle_SS(hand: List[Card]) -> bool:
    """
    Two consecutive missing ranks in the middle, single-suited.

    Example:
      4♠ 5♠ 8♦ 9♥ T♣
    """
    return _rundown_base(hand, "double_consecutive_gaps_middle") and _is_single_suited(
        hand
    )


def cat_run_two_single_gaps_bottom_plus_other_DS(hand: List[Card]) -> bool:
    """
    Two single gaps: one at bottom, the other anywhere but the top; double-suited.

    Example:
      4♠ 6♠ 8♥ 9♥ T♦  (missing 5 and 7; DS)
    """
    return _rundown_base(
        hand, "two_single_gaps_bottom_plus_other"
    ) and _is_double_suited(hand)


def cat_run_two_single_gaps_bottom_plus_other_SS(hand: List[Card]) -> bool:
    """
    Two single gaps (one bottom + other not top), single-suited.

    Example:
      4♠ 6♠ 8♦ 9♥ T♣
    """
    return _rundown_base(
        hand, "two_single_gaps_bottom_plus_other"
    ) and _is_single_suited(hand)


def cat_run_two_single_gaps_no_top_DS(hand: List[Card]) -> bool:
    """
    Two single gaps anywhere but the very top; double-suited.

    Example:
      4♠ 5♠ 7♥ 9♥ T♦  (missing 6 and 8; DS)
    """
    return _rundown_base(hand, "two_single_gaps_no_top") and _is_double_suited(hand)


def cat_run_two_single_gaps_no_top_SS(hand: List[Card]) -> bool:
    """
    Two single gaps (no top-gap), single-suited.

    Example:
      4♠ 5♠ 7♦ 9♥ T♣
    """
    return _rundown_base(hand, "two_single_gaps_no_top") and _is_single_suited(hand)


# ---------------------------
# 4) SUITED ACE (NOT AA)
#    DS is stricter than SS; inside: all-4-connected > three-connected > pair > 3 broadway > 2 broadway
# ---------------------------


def cat_SA_all_connected_DS(hand: List[Card]) -> bool:
    """
    Suited Ace, DOUBLE-SUITED hand overall, and the 4 non-Ace cards are perfectly
    connected (e.g., 5-6-7-8). Lowest of that connection must be >= sa_connected_min_low.

    Example:
      A♠ 5♠ 6♥ 7♥ 8♦   (A♠ is suited; hand is DS via ♠ and ♥; non-aces are 5-6-7-8)
    """
    return (
        any(c.rank == "A" for c in hand)
        and _not_AA(hand)
        and _sa_DS(hand)
        and _sa_connected_low_ok(_non_ace_cards(hand))
        and _non_ace_all_connected(_non_ace_cards(hand))
    )


def cat_SA_all_connected_SS(hand: List[Card]) -> bool:
    """
    Suited Ace, SINGLE-SUITED hand overall, and 4 non-Aces are perfectly connected.

    Example:
      A♠ 5♠ 6♦ 7♥ 8♣   (A♠ suited; only one suit repeats; non-aces 5-6-7-8)
    """
    return (
        any(c.rank == "A" for c in hand)
        and _not_AA(hand)
        and _sa_SS(hand)
        and _sa_connected_low_ok(_non_ace_cards(hand))
        and _non_ace_all_connected(_non_ace_cards(hand))
    )


def cat_SA_three_connected_DS(hand: List[Card]) -> bool:
    """
    Suited Ace, DOUBLE-SUITED overall, and among 4 non-Aces there exists a run
    of 3 connected ranks (e.g., 6-7-8-x). Lowest must be >= sa_connected_min_low.

    Example:
      A♥ 6♥ 7♠ 8♠ 2♦
    """
    return (
        any(c.rank == "A" for c in hand)
        and _not_AA(hand)
        and _sa_DS(hand)
        and _sa_connected_low_ok(_non_ace_cards(hand))
        and _non_ace_three_connected(_non_ace_cards(hand))
    )


def cat_SA_three_connected_SS(hand: List[Card]) -> bool:
    """
    Suited Ace, SINGLE-SUITED overall, and non-Aces have a 3-long connected run.

    Example:
      A♥ 6♥ 7♦ 8♣ 2♠
    """
    return (
        any(c.rank == "A" for c in hand)
        and _not_AA(hand)
        and _sa_SS(hand)
        and _sa_connected_low_ok(_non_ace_cards(hand))
        and _non_ace_three_connected(_non_ace_cards(hand))
    )


def cat_SA_pair_DS(hand: List[Card]) -> bool:
    """
    Suited Ace, DOUBLE-SUITED overall, and among non-Aces there is a pair.

    Example:
      A♠ 7♠ 7♥ 4♥ T♦
    """
    return (
        any(c.rank == "A" for c in hand)
        and _not_AA(hand)
        and _sa_DS(hand)
        and _non_ace_pair_present(_non_ace_cards(hand))
    )


def cat_SA_pair_SS(hand: List[Card]) -> bool:
    """
    Suited Ace, SINGLE-SUITED overall, with a pair among non-Aces.

    Example:
      A♠ 7♠ 7♦ 4♥ T♣
    """
    return (
        any(c.rank == "A" for c in hand)
        and _not_AA(hand)
        and _sa_SS(hand)
        and _non_ace_pair_present(_non_ace_cards(hand))
    )


def cat_SA_three_broadway_DS(hand: List[Card]) -> bool:
    """
    Suited Ace, DOUBLE-SUITED overall, and 3 of the non-Ace cards are broadway
    (T/J/Q/K). (Ace itself doesn’t count here; we’re counting *other* cards.)

    Example:
      A♦ K♦ Q♠ J♠ 4♥
    """
    return (
        any(c.rank == "A" for c in hand)
        and _not_AA(hand)
        and _sa_DS(hand)
        and _count_broadway(_non_ace_cards(hand), include_ace=False) >= 3
    )


def cat_SA_three_broadway_SS(hand: List[Card]) -> bool:
    """
    Suited Ace, SINGLE-SUITED overall, with 3 non-Ace broadways.

    Example:
      A♦ K♦ Q♥ J♣ 4♠
    """
    return (
        any(c.rank == "A" for c in hand)
        and _not_AA(hand)
        and _sa_SS(hand)
        and _count_broadway(_non_ace_cards(hand), include_ace=False) >= 3
    )


def cat_SA_two_broadway_DS(hand: List[Card]) -> bool:
    """
    Suited Ace, DOUBLE-SUITED overall, with >=2 non-Ace broadways.

    Example:
      A♣ Q♣ K♥ T♥ 5♦
    """
    return (
        any(c.rank == "A" for c in hand)
        and _not_AA(hand)
        and _sa_DS(hand)
        and _count_broadway(_non_ace_cards(hand), include_ace=False) >= 2
    )


def cat_SA_two_broadway_SS(hand: List[Card]) -> bool:
    """
    Suited Ace, SINGLE-SUITED overall, with >=2 non-Ace broadways.

    Example:
      A♣ Q♣ K♦ T♥ 5♠
    """
    return (
        any(c.rank == "A" for c in hand)
        and _not_AA(hand)
        and _sa_SS(hand)
        and _count_broadway(_non_ace_cards(hand), include_ace=False) >= 2
    )


# ---------------------------
# 5) PAIR-PLUS (NOT AA)
#     - Pair + three connected kickers (strongest)
#     - Pair + two connected kickers
#     - Two pairs: both high / mixed / both low
# DS beats SS in ordering where relevant.
# ---------------------------


def _pair_with_3_connected(hand: List[Card]) -> bool:
    """
    True iff the hand has exactly ONE pair (rank R) and the set of all ranks in the hand
    forms 4 distinct values that are consecutive

    This captures patterns like:
      5-5-6-7-8   (uniq = {5,6,7,8})
      6-7-7-8-9   (uniq = {6,7,8,9})
      6-7-8-9-9   (uniq = {6,7,8,9})

    Notes:
      - Uses 0..12 indexing for ranks (2..A). No A-2 wrap considered.
      - If there's exactly one pair in a 5-card hand, then 4 distinct ranks implies the
        “pair + 3 connected” structure forms a consecutive window.
    """
    pairs = _pair_info(hand)  # rank_idx -> 2  (pairs only)
    if len(pairs) != 1:  # only consider single pair
        return False

    if _has_AA(hand):
        return False

    uniq = sorted(set(_rank_list(hand)))  # all distinct ranks in the hand
    if len(uniq) != 4:
        return False

    return (uniq[-1] - uniq[0]) == 3


def _pair_with_2_connected(hand: List[Card]) -> bool:
    """
    True iff the hand has exactly ONE pair (rank R) and there exist two other
    distinct ranks so that {R, x, y} is a 3-long consecutive window:
      - either {R-2, R-1, R}, {R-1, R, R+1}, or {R, R+1, R+2}
    (No A–2 wrap-around.)

    Examples (True)
    ---------------
    5-5-6-7-x   -> {5,6,7} includes pair(5)
    6-6-5-7-K   -> {5,6,7} includes pair(6)

    Examples (False)
    ----------------
    7-7-9-T-2   -> no 3-long window containing 7
    7-7-8-9-9   -> two pairs (not exactly one pair)

    Notes
    -----
    - Assumes ranks are 0..12 for 2..A; no A–2 adjacency.
    """
    pairs = _pair_info(hand)  # rank_idx -> 2 (pairs only)
    if len(pairs) != 1:
        return False

    if _has_AA(hand):
        return False

    pair_rank = next(iter(pairs))
    uniq = set(_rank_list(hand))  # all distinct ranks present

    # Three possible 3-long windows that can include the pair rank:
    # [R-2..R], [R-1..R+1], [R..R+2]
    for start in (pair_rank - 2, pair_rank - 1, pair_rank):
        if start < 0 or start + 2 > 12:
            continue
        window = {start, start + 1, start + 2}
        if pair_rank in window and window.issubset(uniq):
            return True

    return False


def _not_AA(hand: List[Card]) -> bool:
    return not _has_AA(hand)


def cat_pair_plus_3conn_DS(hand: List[Card]) -> bool:
    """
    Non-AA hand where you have a *pair* AND three connected side ranks that create
    a 4-long window including the pair rank. DOUBLE-SUITED.

    Example:
      5♠ 5♥ 6♠ 7♥ 8♦  (pair 5 + 6,7,8 contiguous; DS via ♠ and ♥)
    """
    return _not_AA(hand) and _is_double_suited(hand) and _pair_with_3_connected(hand)


def cat_pair_plus_3conn_SS(hand: List[Card]) -> bool:
    """
    Same as above but SINGLE-SUITED.

    Example:
      5♠ 5♥ 6♠ 7♦ 8♣  (only ♠ repeats)
    """
    return _not_AA(hand) and _is_single_suited(hand) and _pair_with_3_connected(hand)


def cat_pair_plus_2conn_DS(hand: List[Card]) -> bool:
    """
    Non-AA hand with a pair and at least TWO adjacent singletons to the pair that form a 3-long window. DOUBLE-SUITED.

    Example:
      6♠ 6♥ 5♠ 7♥ K♦
      5♠ 5♥ 6♠ 7♥ K♦
    """
    return _not_AA(hand) and _is_double_suited(hand) and _pair_with_2_connected(hand)


def cat_pair_plus_2conn_SS(hand: List[Card]) -> bool:
    """
    Same as above but SINGLE-SUITED.

    Example:
      6♠ 6♥ 5♠ 7♦ K♣
    """
    return _not_AA(hand) and _is_single_suited(hand) and _pair_with_2_connected(hand)


def cat_two_pair_both_high(hand: List[Card]) -> bool:
    """
    Exactly two distinct pairs, both > 8 (i.e., 9+), not AA only.
    Example:
      T♠ T♥ 9♦ 9♣ A♠
    """
    tp = _two_pair_ranks(hand)
    if not tp:
        return False
    hi, lo = tp
    return _not_AA(hand) and (hi > RANK_TO_INDEX["8"] and lo > RANK_TO_INDEX["8"])


def cat_two_pair_mixed(hand: List[Card]) -> bool:
    """
    Exactly two distinct pairs, one high (>8) and one low (<=8), excluding hands that contain AA.
    Example (True):  Q♠ Q♥ 7♦ 7♣ 5♠   -> (Q,7) => high+low
    Example (False): A♠ A♥ 9♦ 9♣ 5♠   -> contains AA (excluded)
    """
    tp = _two_pair_ranks(hand)
    if not tp:
        return False
    hi, lo = tp  # already sorted: hi >= lo
    return _not_AA(hand) and (hi > RANK_TO_INDEX["8"]) and (lo <= RANK_TO_INDEX["8"])


def cat_two_pair_both_low(hand: List[Card]) -> bool:
    """
    Exactly two distinct pairs, both <= 8, not AA only.
    Example:
      8♠ 8♥ 6♦ 6♣ K♠
    """
    tp = _two_pair_ranks(hand)
    if not tp:
        return False
    hi, lo = tp
    return _not_AA(hand) and (hi <= RANK_TO_INDEX["8"] and lo <= RANK_TO_INDEX["8"])


# ---------------------------
# 6) MARGINAL
#   - Dry big non-Ace pair with 0 connected danglers (DS > SS)
#   - Big non-Ace pair with exactly 1 connected dangler (DS > SS)
#   - Dry suited Ace not in any above SA groups
#   - 3 broadways + 2 danglers (DS > SS)
# ---------------------------


def cat_marginal_bigpair_one_connected_DS(hand: List[Card]) -> bool:
    """
    Big non-Ace pair with exactly one adjacent dangler; DOUBLE-SUITED.
    Example:
      Q♠ Q♥ J♠ 3♥ 2♦  (J adjacent to Q; DS)
    """
    r = _big_non_ace_pair_rank(hand)
    return (
        (r is not None)
        and _is_double_suited(hand)
        and (_danglers_connected_count_to_rank(hand, r) == 1)
    )


def cat_marginal_bigpair_one_connected_SS(hand: List[Card]) -> bool:
    """
    Same as above but SINGLE-SUITED.
    Example:
      Q♠ Q♥ J♠ 3♦ 2♣
    """
    r = _big_non_ace_pair_rank(hand)
    return (
        (r is not None)
        and _is_single_suited(hand)
        and (_danglers_connected_count_to_rank(hand, r) == 1)
    )


def cat_marginal_dry_bigpair_danglers_DS(hand: List[Card]) -> bool:
    """
    Exactly one big (*non-Ace*) pair (TT+), DOUBLE-SUITED overall,
    and *no* other cards adjacent to the pair rank (0 connected).
    Example:
      Q♠ Q♥ 8♠ 3♥ 2♦  (Q pair; 8,3,2 not adjacent to Q; DS)
    """
    r = _big_non_ace_pair_rank(hand)
    return (
        (r is not None)
        and _is_double_suited(hand)
        and (_danglers_connected_count_to_rank(hand, r) == 0)
    )


def cat_marginal_dry_bigpair_danglers_SS(hand: List[Card]) -> bool:
    """
    Same as above but SINGLE-SUITED overall.
    Example:
      Q♠ Q♥ 8♠ 3♦ 2♣
    """
    r = _big_non_ace_pair_rank(hand)
    return (
        (r is not None)
        and _is_single_suited(hand)
        and (_danglers_connected_count_to_rank(hand, r) == 0)
    )


def cat_marginal_dry_suited_ace(hand: List[Card]) -> bool:
    """
    Dry suited Ace: there is a *single-suited Ace*, but the hand doesn’t qualify for
    any of the stronger Suited-Ace buckets (no side pair, no 3/4 connection, not 2/3 Broadways).
    Also excludes AA.

    Example:
      A♠ 9♠ 6♦ 3♥ 2♣  (A♠ suited; others uncoordinated; not AA)
    """
    if _has_AA(hand):
        return False
    if not (_is_single_suited(hand) and _has_suited_ace(hand)):
        return False
    others = _non_ace_cards(hand)
    if _non_ace_pair_present(others):
        return False
    if _non_ace_all_connected(others) or _non_ace_three_connected(others):
        return False
    if _count_broadway(others, include_ace=False) >= 2:
        return False
    return True


def cat_marginal_3BW_plus_2_danglers_DS(hand: List[Card]) -> bool:
    """
    Three broadway ranks total (including Ace as broadway) plus 2 danglers,
    DOUBLE-SUITED overall. Ace not necessarily suited.

    Cannot be AA.

    Example:
      A♠ K♦ Q♥ 8♥ 4♦  (3+ broadways among five, with two low danglers; DS)
    """
    if _has_AA(hand):
        return False
    if (
        _count_broadway(hand) >= 3
        and sum(1 for c in hand if c.rank not in BROADWAY) >= 2
    ):
        return _is_double_suited(hand)
    return False


def cat_marginal_3BW_plus_2_danglers_SS(hand: List[Card]) -> bool:
    """
    Same as above but SINGLE-SUITED overall.

    Example:
      A♠ K♣ Q♦ 8♥ 4♣
    """
    if _has_AA(hand):
        return False

    if (
        _count_broadway(hand) >= 3
        and sum(1 for c in hand if c.rank not in BROADWAY) >= 2
    ):
        return _is_single_suited(hand)
    return False

# ---------- “Unplayable” detectors ----------
def _has_quads_in_hole(hand: List[Card]) -> bool:
    """True if 4-of-a-kind among the 5 hole cards."""
    counts = Counter(_rank_list(hand))
    return any(v == 4 for v in counts.values())

def _has_trips_in_hole(hand: List[Card]) -> bool:
    """True if exactly 3-of-a-kind among the 5 hole cards."""
    counts = Counter(_rank_list(hand))
    return any(v == 3 for v in counts.values())


# ---------------------------
# 7) ALL OTHER (must be last; catch-all)
# ---------------------------


def cat_all_other(hand: List[Card]) -> bool:
    """Catch-all: only True if no earlier categories matched."""
    return not _any_category_matches(hand)


def _any_category_matches(hand: List[Card]) -> bool:
    """Used to implement the final catch-all (“all_other”)."""
    for k, func in CATEGORY_FUNCS.items():
        if k == "all_other":
            continue
        if func(hand):
            return True
    return False


# ----------------------------------------------------------------------
# CATEGORY REGISTRY (ORDER MATTERS!)
# We scan in this order, returning the FIRST match.
# ----------------------------------------------------------------------
"""
CATEGORY SYSTEM ORDER AND OVERLAP RESOLUTION
----------------------------------------------

Many PLO starting hands satisfy *multiple* category predicates. For example:
- A "Suited Ace all-connected" hand (A♠ K♠ Q♥ J♥ T♦) also qualifies as "Big 9+"
- AA with a side pair may also qualify as "AA + 3 broadways"

In other words, the categories are *not disjoint*. I resolve overlaps
by scanning CATEGORY_FUNCS in a fixed, priority order based on rough hand strength and returning the **first match only**.
Reasons:
- Simplicity: the code is transparent and easy to follow.
- Interpretability: a given hand has exactly one "primary" label.
- Pragmatism: the simulation goal is to compare *profitability by broad hand
  type*, not to enforce a mathematically perfect taxonomy.

In the future, I may:
- Option 1: adding explicit "veto clauses" to broad categories (e.g. big_9plus
  excludes SA hands).
- Option 2: multi-label classification (log all matches, pick one as "primary").
"""
CATEGORY_FUNCS = {
    # 1) AA (by suitedness; within each, 3BW > 2BW > conn3 > pair > conn2 >  other)
    "AA_DS_3BW": cat_AA_DS_3BW,
    "AA_DS_2BW": cat_AA_DS_2BW,
    "AA_DS_conn3": cat_AA_DS_conn3,
    "AA_DS_pair": cat_AA_DS_pair,
    "AA_DS_conn2": cat_AA_DS_conn2,
    "AA_DS_other": cat_AA_DS_other,
    "AA_SS_3BW": cat_AA_SS_3BW,
    "AA_SS_2BW": cat_AA_SS_2BW,
    "AA_SS_conn3": cat_AA_SS_conn3,
    "AA_SS_pair": cat_AA_SS_pair,
    "AA_SS_conn2": cat_AA_SS_conn2,
    "AA_SS_other": cat_AA_SS_other,
    "AA_NSU_3BW": cat_AA_NSU_3BW,
    "AA_NSU_2BW": cat_AA_NSU_2BW,
    "AA_NSU_conn3": cat_AA_NSU_conn3,
    "AA_NSU_pair": cat_AA_NSU_pair,
    "AA_NSU_conn2": cat_AA_NSU_conn2,
    "AA_NSU_other": cat_AA_NSU_other,
    # 2) Big cards
    "big_9plus_headed_SA": cat_big_9plus_headed_SA,
    "big_9plus_DS": cat_big_9plus_DS,
    "big_9plus_SS": cat_big_9plus_SS,
    # 3A) Strong Rundowns
    "run_no_gap_DS": cat_run_no_gap_DS,
    "run_no_gap_SS": cat_run_no_gap_SS,
    "run_single_gap_bottom_DS": cat_run_single_gap_bottom_DS,
    "run_single_gap_bottom_SS": cat_run_single_gap_bottom_SS,
    "run_single_gap_middle_DS": cat_run_single_gap_middle_DS,
    "run_single_gap_middle_SS": cat_run_single_gap_middle_SS,
    # 5A) Strong Pair-plus (not AA)
    "two_pair_both_high": cat_two_pair_both_high,
    "two_pair_mixed": cat_two_pair_mixed,
    "pair_plus_3conn_DS": cat_pair_plus_3conn_DS,
    "pair_plus_3conn_SS": cat_pair_plus_3conn_SS,
    # 3B) Weak Rundowns
    "run_double_consec_gaps_bottom_DS": cat_run_double_consec_gaps_bottom_DS,
    "run_double_consec_gaps_bottom_SS": cat_run_double_consec_gaps_bottom_SS,
    "run_double_consec_gaps_middle_DS": cat_run_double_consec_gaps_middle_DS,
    "run_double_consec_gaps_middle_SS": cat_run_double_consec_gaps_middle_SS,
    "run_two_single_gaps_bottom_plus_other_DS": cat_run_two_single_gaps_bottom_plus_other_DS,
    "run_two_single_gaps_bottom_plus_other_SS": cat_run_two_single_gaps_bottom_plus_other_SS,
    "run_two_single_gaps_no_top_DS": cat_run_two_single_gaps_no_top_DS,
    "run_two_single_gaps_no_top_SS": cat_run_two_single_gaps_no_top_SS,
    # 4) Suited Ace (not AA)
    "SA_all_connected_DS": cat_SA_all_connected_DS,
    "SA_all_connected_SS": cat_SA_all_connected_SS,
    "SA_three_connected_DS": cat_SA_three_connected_DS,
    "SA_three_connected_SS": cat_SA_three_connected_SS,
    "SA_pair_DS": cat_SA_pair_DS,
    "SA_pair_SS": cat_SA_pair_SS,
    "SA_three_broadway_DS": cat_SA_three_broadway_DS,
    "SA_three_broadway_SS": cat_SA_three_broadway_SS,
    "SA_two_broadway_DS": cat_SA_two_broadway_DS,
    "SA_two_broadway_SS": cat_SA_two_broadway_SS,
    # 5B) Weak Pair-plus (not AA)
    "two_pair_both_low": cat_two_pair_both_low,
    "pair_plus_2conn_DS": cat_pair_plus_2conn_DS,
    "pair_plus_2conn_SS": cat_pair_plus_2conn_SS,
    # 6) Marginal
    "marginal_bigpair_one_connected_DS": cat_marginal_bigpair_one_connected_DS,  # big pairs here are not AA
    "marginal_bigpair_one_connected_SS": cat_marginal_bigpair_one_connected_SS,
    "marginal_dry_bigpair_danglers_DS": cat_marginal_dry_bigpair_danglers_DS,
    "marginal_dry_bigpair_danglers_SS": cat_marginal_dry_bigpair_danglers_SS,
    "marginal_dry_suited_ace": cat_marginal_dry_suited_ace,
    "marginal_3BW_plus_2_danglers_DS": cat_marginal_3BW_plus_2_danglers_DS,
    "marginal_3BW_plus_2_danglers_SS": cat_marginal_3BW_plus_2_danglers_SS,

    # 7) All other (LAST)
    "all_other": cat_all_other,
}


def _veto_reason_for(hand: List[Card], rng: "StrategyRange") -> Optional[str]:
    """
    Used to reject/veto certain hole cards, such as 4 of a kind or trips in the hole.
    If a veto applies, return a short reason string, else None.
    Defaults are conservative (True) if toggles are absent in the range.
    """
    veto_quads = bool(getattr(rng, "_veto_quads_in_hole", True))
    veto_trips = bool(getattr(rng, "_veto_trips_in_hole", True))
    if veto_quads and _has_quads_in_hole(hand):
        return "quads_in_hole"
    if veto_trips and _has_trips_in_hole(hand):
        return "trips_in_hole"
    return None

def first_matching_category(hand: List[Card], rng: "StrategyRange") -> Optional[str]:
    """Return the FIRST category matched by this hand for this style, or None.
    Early, style-specific vetoes prevent leakage into other categories.
    """
    # Style-specific vetoes: block trips/quads in hole cards BEFORE category scan
    if _veto_reason_for(hand, rng):
        return None
    for key, func in CATEGORY_FUNCS.items():
        if getattr(rng, key, False) and func(hand):
            return key
    return None
