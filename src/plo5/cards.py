from typing import List
import random
from .constants import RANKS, SUITS, RANK_TO_INDEX


class Card:
    """Simple playing card: rank (e.g. 'A', 'T') and suit (e.g. '♠')."""

    def __init__(self, rank: str, suit: str):
        self.rank = rank
        self.suit = suit
        self.rank_idx = RANK_TO_INDEX[rank]  # handy numeric index

    def __repr__(self) -> str:
        # Pretty like "A♠" or "T♥"
        return f"{self.rank}{self.suit}"


class Deck:
    """Standard 52-card deck with shuffle and deal."""

    def __init__(self):
        self.cards: List[Card] = [Card(rank, suit) for rank in RANKS for suit in SUITS]

    def shuffle(self) -> None:
        random.shuffle(self.cards)

    def deal(self, n: int) -> List[Card]:
        """Deal n cards; removes them from the deck (top from the end for speed)."""
        if n > len(self.cards):
            raise ValueError("Not enough cards to deal")
        out = self.cards[-n:]
        del self.cards[-n:]
        return out


def card_str(c: Card) -> str:
    return f"{c.rank}{c.suit}"


def hand_str(cards: List[Card]) -> str:
    return " ".join(card_str(c) for c in cards)
