# Camera rental support | Retrieval evaluation

Synthetic questions, hand-labelled policies and fixed replies. No model or live service was used.

## Search quality at k = 2

| Search | Macro Recall@2 | MRR@2 | All required sources found | Empty on unanswerable |
| --- | ---: | ---: | ---: | ---: |
| Overlap | 0.625 | 0.667 | 7/12 | 1/4 |
| Weighted | 0.917 | 0.917 | 11/12 | 2/4 |

Recall and reciprocal rank average over answerable questions only. Empty results are tracked separately on questions outside the policies.

## Fixed replies checked against weighted retrieval

- 11/14 claims exactly match their cited policy. 9/14 also cite a relevant source in the retrieved set.
- 7/12 answerable questions have complete cited answers. 2/4 unanswerable questions get an explicit abstention.

## Evidence by question

Source IDs appear in rank order. ∅ means no source. The last column grades the fixed reply using only the weighted run for retrieval context.

| ID | Required | Overlap | Weighted | Reply audit |
| --- | --- | --- | --- | --- |
| Q01 | hold | hold, damage | hold, id | complete |
| Q02 | id | id | id | complete |
| Q03 | cancel | cancel, hold | cancel, refund | complete |
| Q04 | refund | refund, cancel | refund, cancel | unsupported |
| Q05 | deposit | deposit, hold | deposit | complete |
| Q06 | store | ∅ | ∅ | source missed |
| Q07 | late | ∅ | late | complete |
| Q08 | extend | ∅ | extend | unused evidence |
| Q09 | damage | damage, id | damage | complete |
| Q10 | courier | ∅ | courier | wrong citation |
| Q11 | cancel, refund | cancel, late | refund, cancel | complete |
| Q12 | store, late | late, store | late, store | partial |
| Q13 | ∅ | deposit | deposit | correct abstention |
| Q14 | ∅ | late, cancel | late | off topic |
| Q15 | ∅ | damage, id | ∅ | unsupported |
| Q16 | ∅ | ∅ | ∅ | correct abstention |

[Questions](cases.json) · [Policies](policies.json) · [Replies](answers.json) · [Method](README.md)
