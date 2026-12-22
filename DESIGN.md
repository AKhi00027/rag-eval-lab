# Retrieval and citation checks

[Quick start](README.md) · [Results](RESULTS.md)

## What the experiment measures

| Measure | Term overlap | Weighted search |
| --- | ---: | ---: |
| Macro Recall@2 | 0.625 | 0.917 |
| Mean reciprocal rank at 2 | 0.667 | 0.917 |
| All required policies found | 7/12 | 11/12 |
| Empty result on an unanswerable question | 1/4 | 2/4 |

The first three rows cover 12 answerable questions. Recall averages the fraction of required policies found per question. Reciprocal rank scores the first relevant hit as 1, ½ or 0 for a miss. The final row covers four unanswerable questions separately.

**Weighted search found all required policies for 11 of 12 questions. Only 7 of 12 fixed replies fully answered them.** Of 14 claims, 11 exactly match their cited policy and nine also cite relevant, retrieved evidence. Two of four unanswerable questions received an explicit abstention.

## How it works

```mermaid
flowchart TD
    Q["Questions"] --> S["Search policy text and titles"]
    S --> B["Term overlap"]
    S --> W["Weighted search"]
    B --> R["Retrieval metrics"]
    W --> R
    L["Hand-labelled policy IDs"] --> R
    L --> C["Citation audit"]
    W --> C
    A["Fixed replies and source text"] --> C
    R --> O["Case report"]
    C --> O
```

1. **Search.** Both methods split [policies](policies.json) and questions into lowercase terms, drop common words and break ties by policy ID. The baseline counts distinct term matches. Weighted search normalises aliases, requires two distinct matches and doubles the weight of title matches. A term found in `df` of `N` policies has weight `1 + ln((N + 1) / (df + 1))`.
2. **Score.** The scorer checks rankings against the [hand-labelled source IDs](cases.json). Search cannot see the labels or replies. An empty relevance list means the catalogue cannot answer the question.
3. **Audit.** Each [fixed reply](answers.json) contains cited sentences or an explicit `null` for abstention. The checker verifies the exact quote, source relevance and presence in the weighted results. A complete reply must cover every required policy. Missing reply records fail validation.

| Case | Evidence | Diagnosis |
| --- | --- | --- |
| Q04 | The refund policy ranks first, but the reply changes seven days to five. | Unsupported claim |
| Q06 | The correct sentence exists in the catalogue. Neither search finds it. | Retrieval miss |
| Q08 | The extension policy ranks first and the reply abstains. | Unused evidence |
| Q10 | The courier sentence is attributed to the store policy. | Wrong citation |
| Q12 | A reply gives the late fee and omits the return location. | Incomplete answer |
| Q14 | A genuine late fee says nothing about holiday waivers. | Off-topic evidence |

## Try retrieving just one policy

Run `python3 run.py --k 1` and inspect Q11. The weighted search still ranks the refund rule first, but the cancellation rule drops out. Mean reciprocal rank stays at 0.917 while complete retrieval drops from 11/12 to 9/12. This is why a two-part question needs a coverage check alongside a first-hit metric.

## Tradeoffs

Holding replies fixed makes it possible to ask whether the available evidence would support them. It cannot establish what a model actually used. Exact matching also rejects valid paraphrases. The vocabulary and examples were designed together, so the measured gains apply only to this set. A next experiment would freeze the ranking rules, label unseen questions independently and review model replies for meaning.
