# Candidate generation and evaluation

Create blocks from normalized names of length four or more, their first and last five characters and tokens of at least five characters. Skip blocks over 150 companies. Include an available exact company reference separately. This snapshot has no common registration ID field, comparable business websites or MoC GPS. Those comparisons remain null. Only four mapped features have district tags. Missing values contribute no agreement.

Take the maximum RapidFuzz character or token-sort ratio across the two records' available names. Reject fuzzy scores below 86 and cross-province nonexact names from the queue. Candidates at 97 or above with common category, matching province and a sufficiently long name enter the high-confidence queue. No automatic verification. Thresholds are configurable in config/v4.json. Scores measure similarity and are not probabilities.

The 166 pairs involve 290 distinct source records. 137 pairs need standard review and 29 are priority candidates. All require human decisions. The 48,718 records with no candidate remain searchable. Some genuine links can be missed by blocking or due to unrelated brand names.

blind_sample.csv contains 150 shuffled pairs without scores. Preserve independent annotations outside the generated file. Have two reviewers assess evidence independently, adjudicate disagreement and hold out whole chains. Also sample records outside the candidate blocks to estimate missed links. Candidate-only labels cannot establish pipeline recall. No precision or recall is claimed.