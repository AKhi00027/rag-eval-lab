# RAG evaluation lab

**Did search miss the policy, or did the reply misuse it?** In Q04 the retriever finds the right refund policy. The reply promises five business days. The policy says seven.

Weighted search found every required policy on **11 of 12** answerable questions. Only **7 of 12** replies were complete. Four more questions test when to abstain.

This offline Python lab uses synthetic policies and fixed answers. No live model is involved.

[View the report](RESULTS.md) · [Inspect the evaluator](run.py) · [Browse the tests](test_lab.py) · [More projects](https://github.com/AKhi00027)

## Quick start

From the repository root, use Python 3.11 or later. The standard library is sufficient.

```sh
python3 run.py
python3 -B -m unittest discover -s . -v
```

**Try it.** Run `python3 run.py --k 1`. Why does Q11 lose a source while mean reciprocal rank stays the same?

[How it works and what to try](DESIGN.md) · [CI runs](https://github.com/AKhi00027/rag-eval-lab/actions/workflows/checks.yml)
