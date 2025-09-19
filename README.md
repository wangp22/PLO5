## PLO5 Bankroll Simulator

This is a configurable 5-card Pot-Limit Omaha (PLO-5) bankroll simulator written in Python. PLO-5 is a high-variance game, even more so than Texas Hold’em, because having five hole cards greatly increases the number of playable combinations. 

This simulator models a simple **short-stack** preflop strategy. The hero (the player we are tracking) plays a simple all-in preflop strategy, while opponents (“villains”) follow different play styles (tight, loose, etc) sampled from probability weights. The weights can therefore be thought of as a population distribution of various playing styles.

The simulator can be used to evaluate the performance of various starting hands in the long run and how various bankroll management rules can affect profit/loss. The output logs and plots can be used to study the bankroll variance and trend over time.

### How the Simulator Works

#### Hero Mechanics

- Posting blinds: The hero posts the small blind or big blind when seated in those positions, just like at a real table. Villain blinds are abstracted away (only the hero’s stack is tracked).

- All-in strategy: When dealt a hand the hero chooses to play (configurable), hero goes all-in preflop. If not, hero folds. The hand categories hero play can be toggled true/false in config.json.

- Topping off: If the hero’s stack falls below a threshold (due to posting blinds), and if hero has enough bankroll left, the stack is topped back up to the buy-in.

- Rebuys: If the hero busts (stack hits 0), and bankroll is sufficient, a new stack equal to the buy-in is purchased. If the bankroll is empty, the simulation stops.

- Profit booking (session goal): If the hero’s stack grows beyond the session_goal threshold, profits are “booked" (moved back to the bankroll), and the hero continues at the table with exactly one buy-in again. This simulates a new "session". 

#### Villain Styles

- Each opponent is assigned a style (e.g., nit, tight, normal, maniac).

- Styles are sampled each session from the configured style probabilities (e.g., {"nit": 0.1, "tight": 0.2, "normal": 0.5, "maniac": 0.2}). This models real life table dynamics.

- A style determines which hole-card categories a villain is willing to play (call hero's all in, if hero goes all in):

  - Example: a tight villain may only play AA, big rundowns, and premium suited aces.

  - A maniac villain may play almost everything.

- The actual mapping from style → playable hand categories is controlled in config.json, where every category can be toggled true/false for each style.

- Villains never go broke. They are modeled as having infinite bankroll and stacks, so only the hero’s bankroll is tracked. This keeps the simulation focused on hero risk-of-ruin and win rate, not the bankroll swings of opponents.

#### Hand Resolution

- Every hand deals 5 hole cards to each player and a full 5-card board.

- Hands are evaluated using Omaha rules: exactly 2 hole cards + 3 board cards.

- The pot is split among all winning players. If the hero wins, hero's stack increases accordingly.

#### Why This Model

The simulation deliberately abstracts away complex real-world elements such as post-flop play, focusing instead on a straightforward preflop all-in or fold strategy with a short stack. This kind of approach is common among beginners—and even seasoned players—because it sidesteps the nuanced decision-making of deep-stack poker (e.g., bluffing or multi-street strategies). In the simulator, all five board cards are dealt at once and final hands are compared, ensuring outcomes are simple and unambiguous. Most importantly, this setup remains realistic: real PLO games are often played very loosely, and when short-stacked (and even when not so short stacked), it is quite common/easy for a player to get most of the money in preflop and face one or more callers. Unlike Hold’em, where strong preflop hands retain much of their advantage post-flop, in Omaha the gap between premium and weak starting hands is narrower — five hole cards create far more possible combinations and draws, giving even “trash” hands significant potential post-flop. This dynamic makes players far more willing to commit chips preflop, even without a premium holding.

Under such a strategy, the simulator aims to investigate:

- Profitability of different starting-hand categories

- Impact of villain styles and ranges — how opponents’ playing style affect hero’s results

- Trade-offs between patience and blinds — whether waiting for premium hands outweighs the steady drain of blinds

- Session management — stopping after hitting a profit goal or after losing a set number of buy-ins (similar to real world dynamics)

- How variance and profit/loss play out over many hands


## Requirements

Python 3.9+

matplotlib


## Quick Start

### Install
From the repo root (where pyproject.toml lives):
```bash
# install in editable mode
pip install -e .
```
### Run the simulator

From the repo root:
```bash
# run the simulator (uses config.json in repo root)
python -m plo5
```
### Run tests
```bash
# install pytest if not already installed
pip install pytest

# run all tests
pytest -q

# or run a specific test file
pytest tests/test_categories.py -q
```


## Outputs

The simulator produces several artifacts after a run:

### `hand_logs.csv`

Detailed hand-by-hand log of the simulation.  

- **hand_index**
- **button_seat**  
- **hero_stack_before**
- **hero_posted**  
- **hero_hand** — hero’s hole cards (e.g., `A♠ A♥ K♦ 7♣ 2♣`)  
- **hero_shove_category** — first matched category (or empty if hero folded)  
- **flop**
- **turn**
- **river**  
- **num_callers_actual**
- **pot_total**  
- **winners** (seat numbers)
- **winners_names** (labels)  
- **hero_won** (0/1)
- **hero_net** (signed $ result)  
- **hero_folded_pre** (0/1)
- **resampled_this_hand** (0/1)  
- **contenders_info** — semicolon-separated records


### `category_stats.csv`

Starting Hand Category-level aggregate statistics. 
**Columns:**

- **category** — hand category label  
- **attempts** — number of times hero shoved with this hand category  
- **wins** — number of showdowns won  
- **win_pct** — win percentage (showdown win rate)  
- **net** — aggregate net $ outcome  


### `bankroll.png`

Line plot showing hero’s **total wealth** (stack + bankroll) after each hand.  
This graph visualizes bankroll progression over the course of the simulation.



## Configuration Parameters

| Parameter                   | Description                                                              | Default                 |
| --------------------------- | ------------------------------------------------------------------------ | ----------------------- |
| `buyin`                     | Buy-in stack size for Hero.                                              | `100`                   |
| `topup_threshold`           | If stack < threshold, Hero tops off to full buy-in (if bankroll allows). | `80`                    |
| `hero_starting_bankroll`    | Total bankroll available at start.                                       | `10000`                 |
| `session_goal`              | If Hero’s stack ≥ this, excess is banked to bankroll.                    | `500`                   |
| `new_sessions`              | Resample villain styles after booking or a bust streak.                  | `true`                  |
| `busts_in_row_for_resample` | Bust streak length that triggers resampling.                             | `3`                     |
| `num_seats`                 | Table size including Hero.                                               | `8`                     |
| `small_blind` / `big_blind` | Blind sizes.                                                             | `1` / `2`               |
| `num_hands`                 | Number of hands to simulate.                                             | `5000`                 |
| `style_probs`               | Probabilities for villain styles (`nit`, `tight`, `normal`, `maniac`).   | `{0.1,0.2,0.5,0.2}`     |
| `*_range`                   | Per-style **hand category toggles**                                      | see config.json         |
| `rundown_lowest_rank`       | Min low card allowed in rundown families (e.g., `"3"` allows 34567+).    | `"3"`                   |
| `sa_connected_min_low`      | Min low card for SA connected checks (non-Ace run).                      | `"3"`                   |

The playing style (`nit`, `tight`, `normal`, `maniac`) for villians (all other players other than hero) are randomly determined based on style_probs. 

The kind of hands each playing style plays can be configured in config.json to override the defaults, in addition to the parameters above.

Certain starting hands in PLO - such as four of a kind or trips in one's hole cards, are considered especially bad. By default, all playing styles reject those hands (hero will not shove with those, villians will not call with those). However, there are toggles for those in config.json.

## Hand Categories

I divided PLO hands into 7 families:
- 1) Aces (AA)
- 2) Big cards
- 3) Rundowns
- 4) Suited Ace (not AA)
- 5) Pair Plus (A pair with some other combination)
- 6) Marginal (weaker hands)
- 7) All others

A family can be broken up into sub-families. For example, rundowns can be separated into strong rundowns and weak rundowns.

Within each family or sub-family, there are multiple categories.

Each starting hand is assigned to exactly **one category**, shown below, rank by approximate hand strength. A PLO hand can sometimes fall into multiple categories. However, in this current version, hand is classified based on the first category it matches, in the following order (ranked by approximate strength).

---

### 1) Aces (AA)

AA, Double-Suited (each Ace has a same-suit partner; hand has two different repeated suits)

- AA_DS_3BW — AA DS + three Broadway side cards (T/J/Q/K)  
  - Example: A♠ A♥ K♠ Q♥ J♦

- AA_DS_2BW — AA DS + two Broadway side cards
  - Example: A♠ A♥ K♠ Q♥ 7♦

- AA_DS_conn3 — AA DS + a 3-long connected run (A-K adjacency counts, but not A-2)
  - Example: A♠ A♥ 7♠ 8♥ 9♦, A♠ A♥ K♠ Q♥ 7♦

- AA_DS_pair — AA DS + a side pair (non-Ace pair)
  - Example: A♠ A♥ 7♠ 7♥ K♦

- AA_DS_conn2 — AA DS + a 2-long connected run (A-K adjacency counts, but not A-2)
  - Example: A♠ A♥ 8♠ 9♥ Q♦, A♠ A♥ K♠ 8♥ 4♦

- AA_DS_other — AA DS not caught by the above (no 2/3 BW, no conn3/conn2, no side pair)
  - Example: A♠ A♥ 9♠ 5♥ 2♦

- AA, Single-Suited (exactly one Ace has a same-suit partner)

- AA_SS_3BW — AA SS + three Broadway sides
  - Example: A♠ A♥ K♠ Q♦ J♣

- AA_SS_2BW — AA SS + two Broadway sides
  - Example: A♠ A♥ K♠ Q♦ 7♣

- AA_SS_conn3 — AA SS + 3-long connected run (A-K adjacency counts, but not A-2)
  - Example: A♠ A♥ 7♠ 8♦ 9♣

- AA_SS_conn2 — AA SS + a 2-long connected run (A-K adjacency counts, but not A-2)
  - Example: A♠ A♥ 8♠ 9♦ Q♣

- AA_SS_pair — AA SS + side pair
  - Example: A♠ A♥ 7♠ 7♦ K♣

- AA_SS_other — AA SS none of the above
  - Example: A♠ A♥ 9♠ 5♦ 2♣

AA, Not-Suited (neither Ace’s suit appears twice among the five cards)

- AA_NSU_3BW — AA NSU + three Broadway sides
  - Example: A♠ A♥ K♦ Q♦ J♣

- AA_NSU_2BW — AA NSU + two Broadway sides
  - Example: A♠ A♥ K♦ Q♣ 7♦

- AA_NSU_conn3 — AA NSU + 3-long connected run (A-K adjacency counts, but not A-2)
  - Example: A♠ A♥ 7♦ 8♦ 9♣

- AA_NSU_conn2 — AA NSU + a 2-long connected run (A-K adjacency counts, but not A-2)
  - Example: A♠ A♥ 8♦ 9♣ K♦

- AA_NSU_pair — AA NSU + side pair
  - Example: A♠ A♥ 7♦ 7♣ K♦

- AA_NSU_other — AA NSU none of the above
  - Example: A♠ A♥ 9♦ 5♣ 2♦

---

### 2) Big Cards (all ranks ≥ 9), not AA

- big_9plus_headed_SA — All 9+, contains a suited Ace (Ace has a same-suit partner)
  - Example: A♠ K♠ Q♦ J♥ T♣

- big_9plus_DS — All 9+, double-suited overall
  - Example: K♠ Q♠ J♥ T♥ 9♦

- big_9plus_SS — All 9+, single-suited overall
  - Example: K♠ Q♠ J♦ T♥ 9♣

---

### 3A) Strong Rundowns (5 distinct ranks; top-gap patterns excluded by design)

- run_no_gap_DS — Perfect 5-in-a-row, double-suited
  - Example: 5♠ 6♠ 7♥ 8♥ 9♦

- run_no_gap_SS — Perfect 5-in-a-row, single-suited
  - Example: 5♠ 6♠ 7♦ 8♥ 9♣

- run_single_gap_bottom_DS — Single gap at bottom (e.g., 4,6,7,8,9), double-suited
  - Example: 4♠ 6♠ 7♥ 8♥ 9♦

- run_single_gap_bottom_SS — Single bottom gap, single-suited
  - Example: 4♠ 6♠ 7♦ 8♥ 9♣

- run_single_gap_middle_DS — Single gap in middle (e.g., 4,5,7,8,9), double-suited
  - Example: 4♠ 5♠ 7♥ 8♥ 9♦, 4♠ 5♠ 6♥ 8♥ 9♦

- run_single_gap_middle_SS — Single middle gap, single-suited
  - Example: 4♠ 5♠ 7♦ 8♥ 9♣, 4♠ 5♠ 6♦ 8♥ 9♣

---

### 5A) Strong Pair-Plus (not AA)

- two_pair_both_high — Exactly two pairs, both ≥ 9
  - Example: T♠ T♥ 9♦ 9♣ A♠

- two_pair_mixed — Exactly two pairs, one ≥ 9, one ≤ 8
  - Example: Q♠ Q♥ 7♦ 7♣ 5♠

- pair_plus_3conn_DS — Exactly one pair + three connected kickers (4-card window), double-suited
  - Example: 5♠ 5♥ 6♠ 7♥ 8♦, 5♠ 6♥ 6♠ 7♥ 8♦

- pair_plus_3conn_SS — Same but single-suited
  - Example: 5♠ 5♥ 6♠ 7♦ 8♣, 5♠ 6♥ 6♠ 7♦ 8♣

---

### 3B) Weak Rundowns (still exclude top-gap patterns)

- run_double_consec_gaps_bottom_DS — Two consecutive gaps at bottom (e.g., 4,[5],[6],7,8,9,T), double-suited
  - Example: 4♠ 7♠ 8♥ 9♥ T♦

- run_double_consec_gaps_bottom_SS — Same, single-suited
  - Example: 4♠ 7♠ 8♦ 9♥ T♣

- run_double_consec_gaps_middle_DS — Two consecutive gaps in middle, double-suited
  - Example: 4♠ 5♠ 8♥ 9♥ T♦, 4♠ 5♠ 6♥ 9♥ T♦

- run_double_consec_gaps_middle_SS — Same, single-suited
  - Example: 4♠ 5♠ 8♦ 9♥ T♣, 4♠ 5♠ 6♦ 9♥ T♣

- run_two_single_gaps_bottom_plus_other_DS — Bottom gap + another non-top gap (two singles), double-suited
  - Example: 4♠ 6♠ 8♥ 9♥ T♦ (missing 5 and 7), 4♠ 6♠ 7♥ 9♥ T♦ (missing 5 and 8)

- run_two_single_gaps_bottom_plus_other_SS — Same, single-suited
  - Example: 4♠ 6♠ 8♦ 9♥ T♣, 4♠ 6♠ 7♦ 9♥ T♣

- run_two_single_gaps_no_top_DS — Two single gaps, neither is top-adjacent, double-suited
  - Example: 4♠ 5♠ 7♥ 9♥ T♦ (missing 6 and 8)

- run_two_single_gaps_no_top_SS — Same, single-suited
  - Example: 4♠ 5♠ 7♦ 9♥ T♣

---

### 4) Suited Ace (non-AA)

(Requires at least one Ace that is suited with a partner. DS variants mean the hand is double-suited overall and the Ace is suited; SS variants mean single-suited overall and the Ace is suited.)

- SA_all_connected_DS — Suited Ace + all 4 non-Aces connected (4-straight), double-suited
  - Example: A♠ 5♠ 6♥ 7♥ 8♦

- SA_all_connected_SS — Same, single-suited
  - Example: A♠ 5♠ 6♦ 7♥ 8♣

- SA_three_connected_DS — Suited Ace + some 3-connected block among the non-Aces (but not all 4), double-suited
  - Example: A♥ 6♥ 7♠ 8♠ 2♦

- SA_three_connected_SS — Same, single-suited
  - Example: A♥ 6♥ 7♦ 8♣ 2♠

- SA_pair_DS — Suited Ace + a non-Ace pair, double-suited
  - Example: A♠ 7♠ 7♥ 4♥ T♦

- SA_pair_SS — Same, single-suited
  - Example: A♠ 7♠ 7♦ 4♥ T♣

- SA_three_broadway_DS — Suited Ace + three non-Ace Broadways, double-suited
  - Example: A♦ K♦ Q♠ J♠ 4♥

- SA_three_broadway_SS — Same, single-suited
  - Example: A♦ K♦ Q♥ J♣ 4♠

- SA_two_broadway_DS — Suited Ace + two non-Ace Broadways, double-suited
  - Example: A♣ Q♣ K♥ T♥ 5♦

- SA_two_broadway_SS — Same, single-suited
  - Example: A♣ Q♣ K♦ T♥ 5♠

---

### 5B) Weak Pair-Plus (not AA)

- two_pair_both_low — Exactly two pairs, both ≤ 8
  - Example: 8♠ 8♥ 6♦ 6♣ K♠

- pair_plus_2conn_DS — Exactly one pair + two connected kickers (3-long window with the pair), double-suited
  - Example: 6♠ 6♥ 5♠ 7♥ K♦

- pair_plus_2conn_SS — Same, single-suited
  - Example: 6♠ 6♥ 5♠ 7♦ K♣

---

### 6) Marginal

- marginal_bigpair_one_connected_DS — Single TT+ pair, double-suited, and only 1 adjacent side rank
  - Example: Q♠ Q♥ J♠ 3♥ 2♦

- marginal_bigpair_one_connected_SS — Same with single-suited
  - Example: Q♠ Q♥ J♠ 3♦ 2♣

- marginal_dry_bigpair_danglers_DS — Single TT+ pair (non-Ace), double-suited, and 0 side cards adjacent to the pair rank
  - Example: Q♠ Q♥ 8♠ 3♥ 2♦

- marginal_dry_bigpair_danglers_SS — Same with single-suited
  - Example: Q♠ Q♥ 8♠ 3♦ 2♣

- marginal_dry_suited_ace — Single-suited Ace, not AA, and none of the stronger SA structures (no side pair, no 3/4 connection, < 2 non-Ace Broadways)
  - Example: A♠ 9♠ 6♦ 3♥ 2♣

- marginal_3BW_plus_2_danglers_DS — 3 Broadways total (Ace counts) + two dangler cards, double-suited
  - Example: A♠ K♦ Q♥ 8♥ 4♦

- marginal_3BW_plus_2_danglers_SS — Same, single-suited
  - Example: A♠ K♣ Q♦ 8♥ 4♣

---

### 7) All Other

- all_other — Any hand not matching earlier categories (final catch-all)
