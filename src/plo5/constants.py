# Ranks in ascending order; we’ll index them 0..12
RANKS = ["2", "3", "4", "5", "6", "7", "8", "9", "T", "J", "Q", "K", "A"]

# Use Unicode suits so logs look great:
#   ♠ spade, ♥ heart, ♦ diamond, ♣ club
SUITS = ["♠", "♥", "♦", "♣"]

# Map rank char -> numeric index; A=12
RANK_TO_INDEX = {r: i for i, r in enumerate(RANKS)}

# Human-readable names for made hands (based on _five_eval category codes)
CATEGORY_NAME = {
    8: "Straight Flush",
    7: "Four of a Kind",
    6: "Full House",
    5: "Flush",
    4: "Straight",
    3: "Three of a Kind",
    2: "Two Pair",
    1: "One Pair",
    0: "High Card",
}

BROADWAY = {"T", "J", "Q", "K", "A"}
