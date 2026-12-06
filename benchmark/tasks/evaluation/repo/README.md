Run `python evaluate.py clips.json report.json`. Each clip belongs to a call and has a label plus predictions under two fixed conditions, baseline and candidate.

Sort the distinct call IDs lexicographically. Use the first floor(n/2) call IDs for training and the rest for testing, keeping each call together. The output object contains train and test clip ID lists, accuracy (fraction of test clips with a correct candidate prediction), and condition ("candidate"). Input data stays intact. The pilot inputs have at least two calls.
