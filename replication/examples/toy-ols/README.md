# Toy example: replicating a made-up paper

A fictitious paper (`paper/paper.tex`) with synthetic data (`data/make_data.py`, seed fixed) and "authors' code" (`authors_code/estimate.py`). Its printed table contains deliberate slips so that the example exercises every part of the Paper Replication Lab: a number reproduced exactly, a transposed digit, a column that cannot be obtained from the code, a count and a headline sentence.

    $ python replication/examples/toy-ols/run_example.py
    > 5 of 6 tested claims reproduced

The script fills `replication.json` with the claims as printed, a reproduction with the authors' code, a reimplementation written from the text only (`reimplementation/reimplement.py`), four reanalysis variants fixed in advance, and writes `assessment.json` and `report.md` with `tools/replication.py`.
