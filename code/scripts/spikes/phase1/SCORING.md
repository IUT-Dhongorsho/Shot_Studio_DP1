# Phase 1 scoring sheet

At least two people score. Three is better. Work alone, and do not talk about the clips until everyone is done.
Do not open `key_do_not_open.json`.

Each video shows the grey clip on the left and the realistic clip on the right. Watch each one twice, full screen.
Fill in your own `scorer_N.csv`. Delete nothing.

| Column | Question | Answer |
| --- | --- | --- |
| `looks_real_1_to_5` | Could this be a real camera recording of a person? 1 = clearly fake, 3 = real at first but not for the whole clip, 4 = real with one small fault, 5 = I cannot tell | 1 to 5 |
| `same_person_in_set_yes_no` | Is the woman the same person in all three clips of this set? Look at face shape, eyes, nose, hairline and age | yes or no |
| `camera_matches_yes_no` | Do the framing, the angle and the camera movement match the grey clip from start to end? | yes or no |
| `mouth_matches_line_yes_no` | Speaking clip only: do the lips follow the grey mouth? The line is "I got the visa, Dad. I leave in March." | yes or no |
| `notes` | What is wrong, and at which second | text |

## Pass rule

A size passes when all three clips have:

- a middle (median) score of 4 or more for "looks real"; and
- "yes" from more than half of the scorers for "same person" and for "camera matches".

The gate passes if one size passes. The mouth answer is recorded but does not decide the gate, because the mouth
shapes here were timed by hand and there is no voice yet.

## Also record

| | 768x448 | 1280x704 |
| --- | --- | --- |
| Did it finish? If not, what stopped it? | | |
| Minutes per shot (wide, close, speaking) | | |
| Most GPU memory, GB | | |
| Most RAM, GB | | |
| If it looks poor: could the low resolution be the cause? | | |

The first four rows are in `summary.json` from notebook 3. The first shot also includes loading the model.
