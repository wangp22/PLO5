from typing import List, Tuple, Optional
from itertools import combinations
from collections import Counter
from .cards import Card
from .constants import CATEGORY_NAME


# ======================================================================
# HAND EVALUATION: CLASSIC 5-CARD EVAL + PLO5 "2 from 5 + 3 from board"
# ======================================================================


def _five_eval(cards5: List[Card]) -> Tuple:
    """
    Evaluate a 5-card poker hand. Return a tuple for lexicographic comparison:
        (category, tie-breakers...)
    Higher tuple -> better hand.

    Categories (category codes):
      8: Straight Flush
      7: Four of a Kind
      6: Full House
      5: Flush
      4: Straight
      3: Three of a Kind
      2: Two Pair
      1: One Pair
      0: High Card
    """
    ranks = [c.rank_idx for c in cards5]
    suits = [c.suit for c in cards5]
    ranks_sorted = sorted(ranks, reverse=True)

    # Flush detection: all suits the same?
    flush = len(set(suits)) == 1

    # Straight detection (including wheel A-2-3-4-5):
    uniq = sorted(set(ranks), reverse=True)
    straight = False
    straight_high = None
    if len(uniq) == 5:
        # Standard straight: max - min == 4 and all unique
        if uniq[0] - uniq[-1] == 4:
            straight = True
            straight_high = uniq[0]
        # Wheel: A-5-4-3-2 = indices [12,3,2,1,0]
        if uniq == [12, 3, 2, 1, 0]:
            straight = True
            straight_high = 3  # treat as 5-high straight

    # Group (rank -> count), then sort by (count desc, rank desc)
    counts = Counter(ranks)
    groups = sorted(counts.items(), key=lambda x: (x[1], x[0]), reverse=True)

    # Category resolution in order of strength:
    if straight and flush:
        return (8, straight_high)
    if groups[0][1] == 4:
        kicker = max(r for r, c in groups[1:])
        return (7, groups[0][0], kicker)
    if groups[0][1] == 3 and groups[1][1] == 2:
        return (6, groups[0][0], groups[1][0])
    if flush:
        return (5, ranks_sorted)
    if straight:
        return (4, straight_high)
    if groups[0][1] == 3:
        kickers = sorted([r for r, c in groups[1:]], reverse=True)
        return (3, groups[0][0], kickers)
    if groups[0][1] == 2 and groups[1][1] == 2:
        pair_high, pair_low = groups[0][0], groups[1][0]
        kicker = max(r for r, c in groups[2:]) if len(groups) > 2 else -1
        return (2, pair_high, pair_low, kicker)
    if groups[0][1] == 2:
        kickers = sorted([r for r, c in groups[1:]], reverse=True)
        return (1, groups[0][0], kickers)
    return (0, ranks_sorted)


def evaluate_plo5(hole5: List[Card], board5: List[Card]) -> Tuple:
    """
    Evaluate the best 5-card hand using exactly 2 from hole and 3 from board.
    Enumerate all C(5,2) * C(5,3) = 100 combos and pick the best tuple.
    """
    best: Optional[Tuple] = None
    for h2 in combinations(hole5, 2):
        for b3 in combinations(board5, 3):
            val = _five_eval(list(h2) + list(b3))
            if best is None or val > best:
                best = val
    return best


def evaluate_plo5_with_best(
    hole5: List[Card], board5: List[Card]
) -> Tuple[Tuple, List[Card]]:
    """
    Same as evaluate_plo5, but also return the actual best 5 cards (for the log).
    """
    best_val: Optional[Tuple] = None
    best_five: Optional[List[Card]] = None
    for h2 in combinations(hole5, 2):
        for b3 in combinations(board5, 3):
            five = list(h2) + list(b3)
            val = _five_eval(five)
            if best_val is None or val > best_val:
                best_val = val
                best_five = five
    return best_val, best_five  # type: ignore


def category_name_from_value(value_tuple: Tuple) -> str:
    """Human-friendly name for a _five_eval result."""
    return CATEGORY_NAME.get(value_tuple[0], "Unknown")
