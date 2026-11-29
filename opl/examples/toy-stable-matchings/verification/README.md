# Verification: maximum number of stable matchings, sizes 1 to 4

Python 3.10 or later, standard library only. Run each command in this folder; the lines after `>` are the
expected output.

Claim 1 (sizes 1 to 3, every instance), by enumeration:

    $ python count_max.py
    > n=1 max=1
    > n=2 max=2
    > n=3 max=3
    > certificate n4_ten.txt: 10 stable matchings

The same claims, by a separately written program (backtracking over rank tables):

    $ python check_backtrack.py
    > n=1 max=1
    > n=2 max=2
    > n=3 max=3
    > certificate n4_ten.txt: 10 stable matchings

Claim 2 (size 4, at least 10): `certificates/n4_ten.txt` is an instance; both programs count its stable
matchings. Running time: a few seconds each.
