# Search evaluation

19 sample items (Canvas, Gradescope, Outlook), 22 queries with graded
relevance judgments in `eval/queries.json`. Each system returns its top 10.

| System | P@3 | R@5 | MAP | MRR | nDCG@5 | No results |
|---|---|---|---|---|---|---|
| Substring filter (original) | 0.076 | 0.106 | 0.106 | 0.136 | 0.116 | 19 |
| Boolean AND | 0.485 | 0.746 | 0.745 | 0.864 | 0.800 | 3 |
| TF-IDF + cosine (VSM) | 0.682 | 0.951 | 0.937 | 0.977 | 0.964 | 0 |
| BM25 (used by the app) | 0.682 | 0.951 | 0.937 | 0.977 | 0.966 | 0 |

P@3 = precision in the top 3, R@5 = recall in the top 5, MAP = mean average precision,
MRR = mean reciprocal rank, nDCG@5 uses graded relevance (2 = highly, 1 = partially relevant).
"No results" = queries for which the system returned nothing.

## BM25 per query

| Query | nDCG@5 | AP | Top 3 results |
|---|---|---|---|
| malloc | 0.951 | 1.000 | MP 6: Malloc; CS 341 office hours; MP 6 code review |
| 374 exam | 0.619 | 0.622 | Final exam; Midterm 2; Study group: CS 374 |
| networking lab | 1.000 | 1.000 | Lab 12: Networking; CS 341 office hours; Final exam |
| database project | 1.000 | 1.000 | Project report; Project milestone 3; CS 411 team sync |
| office hours | 1.000 | 1.000 | CS 341 office hours |
| hw | 1.000 | 1.000 | Homework 11; Homework 12; Homework 10 |
| dynamic programming | 1.000 | 1.000 | Midterm 2; Study group: CS 374; CS 374 review session |
| graph algorithms | 1.000 | 1.000 | Midterm 2; Quiz 9; CS 374 review session |
| internship resume | 1.000 | 1.000 | Career fair prep |
| midterm review | 1.000 | 1.000 | CS 374 review session; Study group: CS 374; Midterm 2 |
| cs 341 final | 1.000 | 1.000 | Final exam; Project report; CS 341 office hours |
| probability homework | 0.826 | 0.500 | Homework 10; Homework 11; Homework 12 |
| spring registration | 1.000 | 1.000 | Advising appointment |
| tcp sockets | 1.000 | 1.000 | Lab 12: Networking |
| turing machines | 1.000 | 1.000 | Homework 12 |
| hypothesis testing | 1.000 | 1.000 | Written problem set 9; Midterm 2; Final exam |
| 411 meeting | 0.964 | 0.833 | CS 411 team sync; Project report; Project milestone 3 |
| exams | 0.907 | 0.667 | Final exam; Midterm 2; Project report |
| np reductions | 1.000 | 1.000 | Homework 11 |
| siebel | 1.000 | 1.000 | Advising appointment; ACM general meeting; CS 341 office hours |
| help with malloc | 1.000 | 1.000 | CS 341 office hours; MP 6: Malloc; MP 6 code review |
| what is due for 374 | 0.980 | 1.000 | Homework 11; Homework 12; Midterm 2 |
