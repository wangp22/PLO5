# ======================================================================
# INITIAL TEST CASES (more to be added later)
# ======================================================================
try:
    from plo5.cards import Card
    from plo5.categories import CATEGORY_FUNCS, set_tunables
except ModuleNotFoundError:
    import sys, pathlib
    sys.path.append(str(pathlib.Path(__file__).resolve().parents[1] / "src"))
    from plo5.cards import Card
    from plo5.categories import CATEGORY_FUNCS, set_tunables

# Set tunables for tests (lowest card allowed in rundown, suited ace with connected side cards)
set_tunables(rundown_lowest_rank="3", sa_connected_min_low="3")

# Handy suit shorthands
S, H, D, C = "♠", "♥", "♦", "♣"


def HND(cards):
    """Build a 5-card hand from (rank, suit) tuples."""
    return [Card(r, s) for (r, s) in cards]


# For each category: lists of positive and negative examples.

CASES = {
    # 1) AA DS (double suited)
    "AA_DS_3BW": {
        "pos": [
            HND([("A", S), ("A", H), ("K", S), ("Q", H), ("J", D)]),
        ],
        "neg": [
            HND(
                [("A", S), ("A", H), ("K", S), ("7", H), ("4", D)]
            ),  # DS but < 3 non-ace broadways
            HND(
                [("A", S), ("A", H), ("K", C), ("Q", H), ("J", D)]
            ),  # 3 non-ace broadways but ONLY SS
            HND([("A", S), ("K", S), ("Q", H), ("J", D), ("T", C)]),  # no AA at all
        ],
    },
    "AA_DS_2BW": {
        "pos": [HND([("A", S), ("A", H), ("K", S), ("Q", H), ("7", D)])],
        "neg": [
            HND(
                [("A", S), ("A", H), ("7", S), ("8", H), ("9", D)]
            ),  # no non-ace broadways
            HND(
                [("A", S), ("A", H), ("K", S), ("Q", C), ("7", D)]
            ),  # 2 non-ace broadways but ONLY SS
            HND([("A", S), ("K", S), ("Q", H), ("7", D), ("7", C)]),  # no AA
        ],
    },
    "AA_DS_conn3": {
        "pos": [HND([("A", S), ("A", H), ("7", S), ("8", H), ("9", D)])],
        "neg": [
            HND([("A", S), ("A", H), ("8", S), ("9", H), ("K", D)]),  # only 2-long conn
            HND([("A", S), ("K", H), ("7", S), ("8", H), ("9", D)]),  # no AA
            HND([("A", S), ("A", H), ("7", S), ("8", S), ("9", S)]),  # ONLY SS
        ],
    },
    "AA_DS_pair": {
        "pos": [HND([("A", S), ("A", H), ("7", S), ("7", H), ("K", D)])],
        "neg": [
            HND([("A", S), ("A", H), ("7", S), ("8", H), ("9", D)]),  # no side pair
            HND([("A", S), ("K", H), ("7", S), ("7", H), ("Q", D)]),  # no AA
            HND(
                [("A", S), ("A", H), ("7", S), ("7", D), ("Q", D)]
            ),  # no DS aces (although it's DS overall)
        ],
    },
    "AA_DS_conn2": {
        "pos": [HND([("A", S), ("A", H), ("8", S), ("9", H), ("K", D)])],
        "neg": [
            HND(
                [("A", S), ("A", H), ("7", S), ("7", H), ("Q", D)]
            ),  # side pair instead
            HND([("A", S), ("K", H), ("8", S), ("9", H), ("Q", D)]),  # no AA
            HND([("A", S), ("A", H), ("8", S), ("9", D), ("Q", D)]),  # no DS aces
        ],
    },
    "AA_DS_other": {
        "pos": [HND([("A", S), ("A", H), ("9", S), ("5", H), ("2", D)])],
        "neg": [
            HND(
                [("A", S), ("A", H), ("K", S), ("Q", H), ("7", D)]
            ),  # 2 broadway → higher bucket
            HND([("A", S), ("A", H), ("7", S), ("7", H), ("Q", D)]),  # side pair bucket
            HND([("A", S), ("K", H), ("9", S), ("5", H), ("2", D)]),  # no AA
        ],
    },
    # 1) AA SS
    "AA_SS_3BW": {
        "pos": [HND([("A", S), ("A", H), ("K", S), ("Q", D), ("J", C)])],
        "neg": [
            HND([("A", S), ("A", H), ("K", S), ("Q", H), ("J", D)]),  # DS, not SS
            HND([("A", S), ("A", H), ("K", S), ("Q", H), ("5", D)]),  # only 2 broadways
            HND([("A", S), ("K", S), ("Q", D), ("J", C), ("T", H)]),  # no AA
        ],
    },
    "AA_SS_2BW": {
        "pos": [HND([("A", S), ("A", H), ("K", S), ("Q", D), ("7", C)])],
        "neg": [
            HND(
                [("A", S), ("A", H), ("7", S), ("8", H), ("9", D)]
            ),  # no non-ace broadway
            HND([("A", S), ("A", H), ("K", S), ("Q", H), ("7", C)]),  # DS
            HND([("A", S), ("K", H), ("K", S), ("Q", D), ("7", C)]),  # no AA
        ],
    },
    "AA_SS_conn3": {
        "pos": [HND([("A", S), ("A", H), ("7", S), ("8", D), ("9", C)])],
        "neg": [
            HND([("A", S), ("A", H), ("7", S), ("8", H), ("9", D)]),  # DS version
            HND([("A", S), ("A", H), ("7", S), ("8", D), ("4", C)]),  # not 3-long
            HND([("A", S), ("K", H), ("7", S), ("8", D), ("9", C)]),  # no AA
        ],
    },
    "AA_SS_pair": {
        "pos": [HND([("A", S), ("A", H), ("7", S), ("7", D), ("K", C)])],
        "neg": [
            HND([("A", S), ("A", H), ("7", S), ("7", H), ("K", D)]),  # DS
            HND([("A", S), ("K", H), ("7", S), ("7", D), ("K", C)]),  # no AA
        ],
    },
    "AA_SS_conn2": {
        "pos": [HND([("A", S), ("A", H), ("8", S), ("9", D), ("K", C)])],
        "neg": [
            HND([("A", S), ("A", H), ("7", S), ("8", D), ("9", C)]),  # conn3, not conn2
            HND([("A", S), ("K", H), ("8", S), ("9", D), ("Q", C)]),  # no AA
            HND([("A", S), ("A", H), ("8", S), ("9", H), ("K", C)]),  # DS
        ],
    },
    "AA_SS_other": {
        "pos": [HND([("A", S), ("A", H), ("9", S), ("5", D), ("2", C)])],
        "neg": [
            HND([("A", S), ("A", H), ("K", S), ("Q", D), ("7", C)]),  # 2BW
            HND([("A", S), ("K", H), ("9", S), ("5", D), ("2", C)]),  # no AA
            HND([("A", S), ("A", H), ("9", S), ("5", H), ("2", C)]),  # DS
        ],
    },
    # 1) AA NSU (neither Ace suited)
    "AA_NSU_3BW": {
        "pos": [
            HND([("A", S), ("A", H), ("K", D), ("Q", D), ("J", C)])
        ],  # no suited ace
        "neg": [
            HND(
                [("A", S), ("A", H), ("K", S), ("Q", D), ("J", C)]
            ),  # A♠ is suited → not NSU
            HND([("K", S), ("A", H), ("K", D), ("Q", D), ("J", C)]),  # no AA
            HND(
                [("A", S), ("A", H), ("K", D), ("Q", D), ("2", C)]
            ),  # not enough broadway
        ],
    },
    "AA_NSU_2BW": {
        "pos": [HND([("A", S), ("A", H), ("K", D), ("Q", C), ("7", D)])],
        "neg": [
            HND([("A", S), ("A", H), ("7", D), ("8", C), ("9", D)]),  # no broadway
            HND(
                [("A", S), ("A", H), ("K", S), ("Q", C), ("7", D)]
            ),  # A♠ suited → not NSU
            HND([("K", S), ("A", H), ("K", D), ("Q", D), ("J", C)]),  # no AA
        ],
    },
    "AA_NSU_conn3": {
        "pos": [HND([("A", S), ("A", H), ("7", D), ("8", D), ("9", C)])],
        "neg": [
            HND([("A", S), ("A", H), ("8", D), ("9", C), ("K", D)]),  # only 2-long
            HND(
                [("A", S), ("A", H), ("7", S), ("8", D), ("9", C)]
            ),  # A suited → not NSU
        ],
    },
    "AA_NSU_pair": {
        "pos": [HND([("A", S), ("A", H), ("7", D), ("7", C), ("K", D)])],
        "neg": [
            HND([("A", S), ("A", H), ("7", D), ("8", D), ("9", C)]),  # no side pair
            HND(
                [("A", S), ("A", H), ("7", S), ("7", C), ("K", D)]
            ),  # A suited → not NSU
        ],
    },
    "AA_NSU_conn2": {
        "pos": [HND([("A", S), ("A", H), ("8", D), ("9", C), ("K", D)])],
        "neg": [
            HND([("A", S), ("A", H), ("7", D), ("7", C), ("Q", D)]),  # no connectors
            HND(
                [("A", S), ("A", H), ("8", S), ("9", C), ("K", D)]
            ),  # A suited → not NSU
        ],
    },
    "AA_NSU_other": {
        "pos": [HND([("A", S), ("A", H), ("9", D), ("5", C), ("2", D)])],
        "neg": [
            HND([("A", S), ("A", H), ("K", D), ("Q", C), ("7", D)]),  # 2BW
            HND([("A", S), ("K", H), ("9", D), ("5", C), ("2", D)]),  # no AA
        ],
    },
    # 2) Big cards (non-AA)
    "big_9plus_headed_SA": {
        "pos": [HND([("A", S), ("K", S), ("Q", D), ("J", H), ("T", C)])],
        "neg": [
            HND([("K", S), ("K", H), ("Q", D), ("J", C), ("T", C)]),  # no Ace suited
            HND(
                [("A", S), ("K", S), ("Q", D), ("J", C), ("8", C)]
            ),  # suited ace, but not all 9+
            HND(
                [("A", S), ("A", H), ("K", D), ("Q", H), ("T", C)]
            ),  # AA excluded by _not_AA
        ],
    },
    "big_9plus_DS": {
        "pos": [HND([("K", S), ("Q", S), ("J", H), ("T", H), ("9", D)])],
        "neg": [
            HND([("K", S), ("Q", S), ("J", D), ("T", H), ("9", C)]),  # SS not DS
            HND(
                [("K", S), ("Q", S), ("8", D), ("T", H), ("9", H)]
            ),  # DS, but not all 9+
            HND([("A", S), ("A", H), ("K", S), ("Q", H), ("T", D)]),  # AA excluded
        ],
    },
    "big_9plus_SS": {
        "pos": [HND([("K", S), ("Q", S), ("J", D), ("T", H), ("9", C)])],
        "neg": [
            HND([("K", S), ("Q", S), ("J", H), ("T", H), ("9", D)]),  # DS not SS
            HND(
                [("K", S), ("Q", S), ("J", D), ("T", H), ("8", C)]
            ),  # SS, but not all 9+
            HND([("A", S), ("A", H), ("K", D), ("Q", H), ("T", C)]),  # AA excluded
        ],
    },
    # 3A) Strong Rundowns (defaults require low >= '3')
    "run_no_gap_DS": {
        "pos": [HND([("5", S), ("6", S), ("7", H), ("8", H), ("9", D)])],
        "neg": [
            HND([("5", S), ("6", S), ("7", D), ("8", H), ("9", C)]),  # SS not DS
            HND(
                [("2", S), ("3", S), ("4", H), ("5", H), ("6", D)]
            ),  # too low if RUNDOWN_LOWEST_RANK = '3'
            HND(
                [("5", S), ("6", S), ("7", H), ("8", H), ("T", C)]
            ),  # DS but not all connected
        ],
    },
    "run_no_gap_SS": {
        "pos": [HND([("5", S), ("6", S), ("7", D), ("8", H), ("9", C)])],
        "neg": [
            HND([("5", S), ("6", S), ("7", H), ("8", H), ("9", D)]),  # DS not SS
            HND(
                [("5", S), ("6", S), ("7", H), ("8", D), ("T", C)]
            ),  # SS but not all connected
        ],
    },
    "run_single_gap_bottom_DS": {
        "pos": [HND([("4", S), ("6", S), ("7", H), ("8", H), ("9", D)])],
        "neg": [
            HND([("4", S), ("6", S), ("7", D), ("8", H), ("9", C)]),  # SS not DS
            HND(
                [("6", S), ("7", S), ("8", H), ("9", H), ("J", D)]
            ),  # not a single bottom gap (top-ish gap pattern)
            HND(
                [("4", S), ("7", S), ("8", H), ("9", H), ("T", D)]
            ),  # double gap at bottom
        ],
    },
    "run_single_gap_bottom_SS": {
        "pos": [HND([("4", S), ("6", S), ("7", D), ("8", H), ("9", C)])],
        "neg": [
            HND([("4", S), ("6", S), ("7", H), ("8", H), ("9", D)]),  # DS not SS
            HND(
                [("5", S), ("6", S), ("8", D), ("9", H), ("T", C)]
            ),  # middle gap, not bottom gap
            HND([("5", S), ("6", S), ("7", D), ("8", H), ("9", C)]),  # perfect rundown
        ],
    },
    "run_single_gap_middle_DS": {
        "pos": [HND([("4", S), ("5", S), ("7", H), ("8", H), ("9", D)])],
        "neg": [
            HND([("4", S), ("5", S), ("7", D), ("8", H), ("9", C)]),  # SS not DS
            HND(
                [("5", S), ("7", S), ("8", H), ("9", H), ("T", D)]
            ),  # bottom gap, not middle
            HND([("5", S), ("6", S), ("7", D), ("8", D), ("9", C)]),  # perfect rundown
        ],
    },
    "run_single_gap_middle_SS": {
        "pos": [HND([("4", S), ("5", S), ("7", D), ("8", H), ("9", C)])],
        "neg": [
            HND([("4", S), ("5", S), ("7", H), ("8", H), ("9", D)]),  # DS not SS
            HND(
                [("4", S), ("6", S), ("7", D), ("8", H), ("9", C)]
            ),  # bottom gap, not middle
            HND([("5", S), ("6", S), ("7", D), ("8", H), ("9", C)]),  # perfect rundown
        ],
    },
    # 5A) Strong Pairs (non-AA)
    "two_pair_both_high": {
        "pos": [HND([("T", S), ("T", H), ("9", D), ("9", C), ("A", S)])],
        "neg": [
            HND([("5", S), ("5", H), ("6", D), ("6", C), ("A", S)]),  # both low
            HND([("K", S), ("K", H), ("J", D), ("T", C), ("A", S)]),  # no two pair
            HND([("K", S), ("K", H), ("5", D), ("5", C), ("A", S)]),  # 1 high 1 low
            HND(
                [("A", S), ("A", H), ("9", D), ("9", C), ("5", S)]
            ),  # contains AA → excluded
        ],
    },
    "two_pair_mixed": {
        "pos": [HND([("Q", S), ("Q", H), ("6", D), ("6", C), ("5", S)])],
        "neg": [
            HND([("T", S), ("T", H), ("J", D), ("J", C), ("A", S)]),  # both high
            HND([("4", S), ("4", H), ("6", D), ("6", C), ("K", S)]),  # both low
            HND([("K", S), ("K", H), ("J", D), ("T", C), ("A", S)]),  # no two pair
            HND(
                [("A", S), ("A", H), ("9", D), ("9", C), ("5", S)]
            ),  # contains AA → excluded
        ],
    },
    "pair_plus_3conn_DS": {
        "pos": [
            HND([("5", S), ("5", H), ("6", S), ("7", H), ("8", D)])
        ],  # 4-long window, as it should
        "neg": [
            HND([("5", S), ("5", H), ("6", S), ("7", D), ("8", C)]),  # SS not DS
            HND(
                [("5", S), ("5", H), ("6", S), ("9", D), ("T", C)]
            ),  # not 4-long window
            HND([("A", S), ("A", H), ("6", S), ("7", H), ("8", D)]),  # AA (excluded)
            HND(
                [("5", S), ("5", H), ("6", S), ("7", H), ("A", C)]
            ),  # DS, but not 4-long window
        ],
    },
    "pair_plus_3conn_SS": {
        "pos": [HND([("5", S), ("5", H), ("6", S), ("7", D), ("8", C)])],
        "neg": [
            HND([("5", S), ("5", H), ("6", S), ("7", H), ("8", D)]),  # DS not SS
            HND(
                [("6", S), ("6", H), ("4", S), ("6", D), ("8", C)]
            ),  # SS, trips, not pair
            HND(
                [("5", S), ("5", H), ("6", S), ("7", D), ("A", C)]
            ),  # SS, but not 4-long window
        ],
    },
    # 3B) Weak Rundowns
    "run_double_consec_gaps_bottom_DS": {
        "pos": [HND([("4", S), ("7", S), ("8", H), ("9", H), ("T", D)])],  # missing 5,6
        "neg": [
            HND([("4", S), ("7", S), ("8", D), ("9", H), ("T", C)]),  # SS not DS
            HND(
                [("5", S), ("6", S), ("9", H), ("T", H), ("J", D)]
            ),  # DS, but double consec gap (7,8) in middle
            HND(
                [("6", S), ("8", S), ("9", H), ("T", H), ("J", D)]
            ),  # DS, but single gap at bottom
        ],
    },
    "run_double_consec_gaps_bottom_SS": {
        "pos": [HND([("4", S), ("7", S), ("8", D), ("9", H), ("T", C)])],
        "neg": [
            HND([("4", S), ("7", S), ("8", H), ("9", H), ("T", D)]),  # DS not SS
            HND(
                [("5", S), ("7", S), ("8", D), ("9", H), ("J", C)]
            ),  # SS, but not bottom-consecutive
        ],
    },
    "run_double_consec_gaps_middle_DS": {
        "pos": [HND([("4", S), ("5", S), ("8", H), ("9", H), ("T", D)])],  # missing 6,7
        "neg": [
            HND([("4", S), ("5", S), ("8", D), ("9", H), ("T", C)]),  # SS not DS
            HND(
                [("6", S), ("7", S), ("8", H), ("9", H), ("J", D)]
            ),  # DS, but top single gap
            HND(
                [("4", S), ("7", S), ("8", H), ("9", H), ("T", D)]
            ),  # DS, consec gaps, but at bottom
        ],
    },
    "run_double_consec_gaps_middle_SS": {
        "pos": [HND([("4", S), ("5", S), ("8", D), ("9", H), ("T", C)])],
        "neg": [
            HND([("4", S), ("5", S), ("8", H), ("9", H), ("T", D)]),  # DS not SS
            HND(
                [("6", S), ("7", S), ("8", H), ("9", C), ("J", D)]
            ),  # SS, but top single gap
            HND(
                [("4", S), ("7", S), ("8", H), ("9", C), ("T", D)]
            ),  # SS, consec gaps, but at bottom
        ],
    },
    "run_two_single_gaps_bottom_plus_other_DS": {
        "pos": [
            HND([("4", S), ("6", S), ("8", H), ("9", H), ("T", D)])
        ],  # miss 5 and 7
        "neg": [
            HND([("4", S), ("6", S), ("8", D), ("9", H), ("T", C)]),  # SS not DS
            HND(
                [("5", S), ("7", S), ("8", H), ("9", H), ("J", D)]
            ),  # DS, but contains top gap
            HND(
                [("4", S), ("7", S), ("8", H), ("9", H), ("T", D)]
            ),  # DS, but gaps are consec at bottom
        ],
    },
    "run_two_single_gaps_bottom_plus_other_SS": {
        "pos": [HND([("4", S), ("6", S), ("8", D), ("9", H), ("T", C)])],
        "neg": [
            HND([("4", S), ("6", S), ("8", H), ("9", H), ("T", D)]),  # DS not SS
            HND(
                [("5", S), ("7", S), ("8", H), ("9", C), ("J", D)]
            ),  # SS, but contains top gap
            HND(
                [("4", S), ("7", S), ("8", H), ("9", C), ("T", D)]
            ),  # SS, but gaps are consec at bottom
        ],
    },
    "run_two_single_gaps_no_top_DS": {
        "pos": [
            HND([("4", S), ("5", S), ("7", H), ("9", H), ("T", D)])
        ],  # miss 6 and 8, no top gap
        "neg": [
            HND([("4", S), ("5", S), ("7", D), ("9", H), ("T", C)]),  # SS not DS
            HND([("5", S), ("6", S), ("8", H), ("9", H), ("J", D)]),  # DS, but top-gap
        ],
    },
    "run_two_single_gaps_no_top_SS": {
        "pos": [HND([("4", S), ("5", S), ("7", D), ("9", H), ("T", C)])],
        "neg": [
            HND([("4", S), ("5", S), ("7", D), ("9", D), ("T", C)]),  # DS not SS
            HND([("5", S), ("6", S), ("8", H), ("9", C), ("J", D)]),  # SS, but top-gap
        ],
    },
    # 4) Suited Ace (NOT AA)
    "SA_all_connected_DS": {
        "pos": [HND([("A", S), ("5", S), ("6", H), ("7", H), ("8", D)])],
        "neg": [
            HND([("A", S), ("5", S), ("6", D), ("7", H), ("8", C)]),  # SS not DS
            HND(
                [("A", S), ("5", D), ("6", D), ("7", H), ("8", C)]
            ),  # Ace not actually suited
            HND(
                [("A", S), ("5", S), ("6", H), ("7", H), ("9", D)]
            ),  # DS, but not perfectly 4-connected (6-7-9)
            HND([("A", S), ("A", H), ("5", S), ("6", H), ("7", D)]),  # AA excluded
        ],
    },
    "SA_all_connected_SS": {
        "pos": [HND([("A", S), ("5", S), ("6", D), ("7", H), ("8", C)])],
        "neg": [
            HND([("A", S), ("5", S), ("6", H), ("7", H), ("8", D)]),  # DS not SS
            HND([("A", S), ("5", D), ("6", D), ("7", H), ("8", C)]),  # Ace not suited
            HND(
                [("A", S), ("2", S), ("3", D), ("4", H), ("5", C)]
            ),  # too low (if SA_CONNECTED_MIN_LOW='3')
        ],
    },
    "SA_three_connected_DS": {
        "pos": [HND([("A", H), ("6", H), ("7", S), ("8", S), ("4", D)])],
        "neg": [
            HND([("A", H), ("6", H), ("7", D), ("8", C), ("4", S)]),  # SS not DS
            HND(
                [("A", H), ("6", H), ("7", S), ("T", S), ("Q", D)]
            ),  # DS, but no 3-long among non-aces
            HND(
                [("A", H), ("6", H), ("7", S), ("8", S), ("9", D)]
            ),  # DS, but non-aces all connected
            HND([("A", H), ("A", S), ("6", H), ("7", S), ("8", S)]),  # AA excluded
        ],
    },
    "SA_three_connected_SS": {
        "pos": [HND([("A", H), ("6", H), ("7", D), ("8", C), ("4", S)])],
        "neg": [
            HND([("A", H), ("6", H), ("7", S), ("8", S), ("4", D)]),  # DS not SS
            HND(
                [("A", H), ("6", H), ("7", S), ("T", H), ("Q", D)]
            ),  # SS, but no 3-long among non-aces
            HND(
                [("A", H), ("6", H), ("7", S), ("8", H), ("9", D)]
            ),  # SS, but non-aces all connected
            HND([("A", H), ("A", S), ("6", H), ("7", H), ("8", S)]),  # AA excluded
        ],
    },
    "SA_pair_DS": {
        "pos": [HND([("A", S), ("7", S), ("7", H), ("4", H), ("T", D)])],
        "neg": [
            HND([("A", S), ("7", S), ("7", D), ("4", H), ("T", C)]),  # SS not DS
            HND([("A", S), ("9", S), ("6", D), ("3", D), ("2", C)]),  # DS, but pair
            HND([("A", S), ("A", H), ("7", S), ("7", H), ("4", D)]),  # DS AA excluded
        ],
    },
    "SA_pair_SS": {
        "pos": [HND([("A", S), ("7", S), ("7", D), ("4", H), ("T", C)])],
        "neg": [
            HND([("A", S), ("7", S), ("7", H), ("4", H), ("T", D)]),  # DS not SS
            HND([("A", S), ("9", S), ("6", D), ("3", H), ("2", C)]),  # SS, no pair
            HND([("A", S), ("A", H), ("7", S), ("7", C), ("4", D)]),  # SS AA excluded
        ],
    },
    "SA_three_broadway_DS": {
        "pos": [HND([("A", D), ("K", D), ("Q", S), ("J", S), ("4", H)])],
        "neg": [
            HND([("A", D), ("K", D), ("Q", H), ("J", C), ("4", S)]),  # SS not DS
            HND(
                [("A", D), ("9", D), ("Q", S), ("J", S), ("4", H)]
            ),  # DS, only 2 broadways
            HND([("A", D), ("A", S), ("Q", D), ("J", S), ("4", H)]),  # DS AA excluded
        ],
    },
    "SA_three_broadway_SS": {
        "pos": [HND([("A", D), ("K", D), ("Q", H), ("J", C), ("4", S)])],
        "neg": [
            HND([("A", D), ("K", D), ("Q", S), ("J", S), ("4", H)]),  # DS not SS
            HND(
                [("A", D), ("9", D), ("Q", H), ("J", C), ("4", S)]
            ),  # SS, only 2 broadways
            HND([("A", D), ("A", S), ("Q", D), ("J", C), ("4", H)]),  # SS AA excluded
        ],
    },
    "SA_two_broadway_DS": {
        "pos": [HND([("A", C), ("Q", C), ("K", H), ("6", H), ("5", D)])],
        "neg": [
            HND(
                [("A", C), ("Q", C), ("K", D), ("6", H), ("5", S)]
            ),  # two broadways, but SS
            HND(
                [("A", C), ("J", C), ("9", D), ("6", D), ("5", S)]
            ),  # DS, but only 1 broadway
            HND([("A", C), ("A", D), ("K", C), ("T", D), ("5", D)]),  # DS AA excluded
        ],
    },
    "SA_two_broadway_SS": {
        "pos": [HND([("A", C), ("Q", C), ("K", D), ("6", H), ("5", S)])],
        "neg": [
            HND([("A", C), ("Q", C), ("K", H), ("6", H), ("5", D)]),  # DS not SS
            HND(
                [("A", C), ("J", C), ("9", D), ("6", H), ("5", S)]
            ),  # SS, but only 1 broadway
            HND([("A", C), ("A", D), ("K", C), ("T", H), ("5", S)]),  # SS AA excluded
        ],
    },
    # 5B) Weak Pair-plus (non-AA)
    "two_pair_both_low": {
        "pos": [HND([("5", S), ("5", H), ("6", D), ("6", C), ("K", S)])],
        "neg": [
            HND(
                [("Q", S), ("Q", H), ("4", D), ("4", C), ("5", S)]
            ),  # mixed (one high, one low)
            HND([("T", S), ("T", H), ("K", D), ("K", C), ("A", S)]),  # both high
            HND([("5", S), ("5", H), ("9", D), ("K", C), ("A", S)]),  # only pair only
            HND([("4", S), ("5", H), ("6", D), ("7", C), ("A", S)]),  # no pair
        ],
    },
    "pair_plus_2conn_DS": {
        "pos": [
            HND([("6", S), ("6", H), ("5", S), ("7", H), ("K", D)]),
            HND([("6", S), ("6", H), ("7", S), ("8", H), ("K", D)]),
        ],  # 3-long window around the pair
        "neg": [
            HND([("6", S), ("6", H), ("5", S), ("7", D), ("K", C)]),  # SS not DS
            HND(
                [("6", S), ("6", H), ("4", S), ("8", H), ("K", C)]
            ),  # DS but not a 3-long window around the pair
            HND([("A", S), ("A", H), ("K", S), ("Q", H), ("8", C)]),  # DS AA excluded
        ],
    },
    "pair_plus_2conn_SS": {
        "pos": [
            HND([("6", S), ("6", H), ("5", S), ("7", D), ("K", C)]),
            HND([("6", S), ("6", H), ("7", S), ("8", D), ("K", C)]),
        ],
        "neg": [
            HND([("6", S), ("6", H), ("5", S), ("7", H), ("K", D)]),  # DS not SS
            HND(
                [("6", S), ("6", H), ("4", S), ("8", D), ("K", C)]
            ),  # SS, but not 3-long window
            HND([("A", S), ("A", H), ("K", S), ("Q", D), ("8", C)]),  # SS AA excluded
        ],
    },
    # 6) Marginal
    "marginal_bigpair_one_connected_DS": {
        "pos": [
            HND([("Q", S), ("Q", H), ("J", S), ("3", H), ("2", D)])
        ],  # exactly 1 connected (J to pair of Qs)
        "neg": [
            HND([("Q", S), ("Q", H), ("J", S), ("3", C), ("2", D)]),  # SS not DS
            HND(
                [("Q", S), ("Q", H), ("8", S), ("3", H), ("2", D)]
            ),  # DS, but 0 connected
            HND(
                [("Q", S), ("Q", H), ("J", S), ("K", H), ("3", D)]
            ),  # DS, but 2+ connected chain
        ],
    },
    "marginal_bigpair_one_connected_SS": {
        "pos": [HND([("Q", S), ("Q", H), ("J", S), ("3", D), ("2", C)])],
        "neg": [
            HND([("Q", S), ("Q", H), ("J", S), ("3", H), ("2", D)]),  # DS not SS
            HND(
                [("Q", S), ("Q", H), ("8", S), ("3", C), ("2", D)]
            ),  # SS, but 0 connected
            HND(
                [("Q", S), ("Q", H), ("T", S), ("J", D), ("3", C)]
            ),  # SS, but 2+ connected chain
        ],
    },
    "marginal_dry_bigpair_danglers_DS": {
        "pos": [HND([("Q", S), ("Q", H), ("8", S), ("3", H), ("2", D)])],  # 0 connected
        "neg": [
            HND([("Q", S), ("Q", H), ("8", S), ("3", C), ("2", D)]),  # SS
            HND(
                [("Q", S), ("Q", H), ("J", S), ("3", H), ("2", D)]
            ),  # DS, but 1 connected dangler
            HND([("5", S), ("5", H), ("8", S), ("3", H), ("2", D)]),  # DS, but low pair
            HND([("Q", S), ("Q", H), ("J", S), ("J", H), ("2", D)]),  # DS, but two pair
            HND([("A", S), ("Q", H), ("J", S), ("5", H), ("2", D)]),  # DS, but no pair
        ],
    },
    "marginal_dry_bigpair_danglers_SS": {
        "pos": [HND([("Q", S), ("Q", H), ("8", S), ("3", D), ("2", C)])],
        "neg": [
            HND([("Q", S), ("Q", H), ("8", S), ("3", H), ("2", D)]),  # DS not SS
            HND(
                [("Q", S), ("Q", H), ("J", S), ("3", D), ("2", C)]
            ),  # SS, but 1 connected
            HND([("5", S), ("5", H), ("8", S), ("3", C), ("2", D)]),  # SS, but low pair
            HND([("Q", S), ("Q", H), ("J", S), ("J", C), ("2", D)]),  # SS, but two pair
            HND([("A", S), ("Q", H), ("J", S), ("5", C), ("2", D)]),  # SS, but no pair
        ],
    },
    "marginal_dry_suited_ace": {
        "pos": [
            HND([("A", S), ("9", S), ("6", D), ("3", H), ("2", C)])
        ],  # SA present; no pair; no 3/4 connected; <2 broadways, etc
        "neg": [
            HND([("A", S), ("9", S), ("9", D), ("3", H), ("2", C)]),  # has non-Ace pair
            HND(
                [("A", S), ("6", S), ("7", D), ("8", C), ("2", H)]
            ),  # 3-connected among non-Aces
            HND(
                [("A", S), ("K", S), ("Q", D), ("3", H), ("2", C)]
            ),  # 2 broadways (K,Q) → higher SA bucket
            HND([("A", S), ("A", H), ("9", D), ("3", H), ("2", C)]),  # AA excluded
            HND([("K", S), ("K", H), ("9", D), ("3", H), ("2", C)]),  # no ace at all
        ],
    },
    "marginal_3BW_plus_2_danglers_DS": {
        "pos": [
            HND(
                [("A", S), ("K", D), ("Q", H), ("8", H), ("4", D)]
            ),  # ace count as a broadway here
            HND([("K", S), ("Q", D), ("J", H), ("9", H), ("4", D)]),
        ],
        "neg": [
            HND(
                [("A", S), ("K", C), ("Q", D), ("8", H), ("4", C)]
            ),  # SS not DS (overall suits, not just suited ace)
            HND(
                [("K", S), ("Q", D), ("7", H), ("8", H), ("4", D)]
            ),  # DS, but only 2 broadways
        ],
    },
    "marginal_3BW_plus_2_danglers_SS": {
        "pos": [
            HND([("A", S), ("K", C), ("Q", D), ("8", H), ("4", C)]),
            HND([("K", S), ("Q", C), ("J", D), ("9", H), ("4", C)]),
        ],
        "neg": [
            HND([("J", S), ("K", D), ("T", H), ("8", H), ("4", D)]),  # DS not SS
            HND(
                [("J", S), ("Q", D), ("5", H), ("9", H), ("4", C)]
            ),  # SS, but only 2 broadways
        ],
    },
 
    # 7) All other (catch-all: only true if NO earlier category matches)
    "all_other": {
        "pos": [
            HND(
                [("9", S), ("7", D), ("5", C), ("4", H), ("2", S)]
            ),  # random trash hand
            HND([("A", S), ("7", D), ("J", C), ("4", H), ("2", D)]),  # ace rag
        ],
        "neg": [
            HND([("K", S), ("Q", S), ("J", D), ("T", H), ("9", C)]),  # big_9plus_SS
            HND(
                [("A", S), ("5", S), ("6", D), ("7", H), ("8", C)]
            ),  # SA_all_connected_SS
            HND([("A", S), ("A", S), ("6", D), ("7", H), ("8", C)]),  # AA
            HND([("K", S), ("K", S), ("6", D), ("6", H), ("8", C)]),  # two pair
            HND([("5", S), ("6", S), ("7", D), ("8", H), ("9", C)]),  # rundown
            HND([("5", S), ("5", S), ("6", D), ("7", H), ("K", C)]),  # pair +
            HND([("K", S), ("K", S), ("6", D), ("2", H), ("8", C)]),  # big pair
        ],
    },
}


def test_all_categories_pos_neg_samples():
    """
    For each category: every 'pos' should pass; every 'neg' should fail.
    """
    for key, samples in CASES.items():
        assert key in CATEGORY_FUNCS, f"Unknown category key: {key}"
        func = CATEGORY_FUNCS[key]

        for i, hand in enumerate(samples.get("pos", []), 1):
            assert func(hand) is True, f"{key} pos[{i}] should be True, got False"

        for i, hand in enumerate(samples.get("neg", []), 1):
            assert func(hand) is False, f"{key} neg[{i}] should be False, got True"


if __name__ == "__main__":
    # Optional: run this file directly with `python tests/test_categories.py`
    test_all_categories_pos_neg_samples()
    print("All category predicate tests passed.")
