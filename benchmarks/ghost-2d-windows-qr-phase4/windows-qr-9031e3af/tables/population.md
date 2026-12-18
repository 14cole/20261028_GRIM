# Changes of numerical status on matched requests

[Decision](../README.md) · [Membership](../results/population_keys.csv) · [All counts](../results/population.csv) · [Underlying contrasts](../results/transitions.csv.gz)

The two arms of a comparison always use the same input, discretization, angle sequence and budget. A request covers 722 columns. Each column is counted once if any limit is exceeded. New is a previously passing column that exceeds a limit on B. Cleared is the reverse. The P, E and F counts also include newly exceeded individual limits on columns that already failed a different test. The final two columns count entire requests that pass only with B or only with A.

A distinct request uses the case, snapshot hash, polynomial order, frequency, ordered angles, batch width, thread budget, number of unknowns and backend. Before grouping, the script checks both arms' field hashes and all transition counts. The active subset requires at least one support reduction in B. The inputs deliberately include hard and repeated experiments. Comparisons with different denominators cannot be ranked by dividing these totals by the number of tests.

## Distinct requests

| Test | A → B | Requests | Columns over any limit | New | Cleared | New P / E / F | Only B passes | Only A passes |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| cost | t-qr → w-qr | 154 | 5,543 → 8,175 | 4,279 | 1,647 | 206 / 2,602 / 2,232 | 4 | 16 |
| costAuto | t-auto → w-auto | 71 | 5,938 → 9,072 | 3,713 | 579 | 206 / 2,591 / 1,163 | 4 | 7 |
| costOff | t-off → w-off | 38 | 1,952 → 3,419 | 2,075 | 608 | 206 / 823 / 1,093 | 4 | 6 |
| default | s-auto → w-qr | 111 | 45,786 → 4,264 | 0 | 41,522 | 206 / 0 / 551 | 57 | 0 |
| fitAuto | s-auto → w-auto | 111 | 45,786 → 8,392 | 0 | 37,394 | 206 / 0 / 551 | 33 | 0 |
| fitOff | s-off → w-off | 47 | 24,005 → 2,806 | 0 | 21,199 | 103 / 0 / 430 | 27 | 0 |
| fitQR | s-qr → w-qr | 91 | 35,085 → 2,806 | 0 | 32,279 | 103 / 0 / 430 | 45 | 0 |
| sAuto | s-off → s-auto | 50 | 24,005 → 24,005 | 0 | 0 | 0 / 0 / 22 | 0 | 0 |
| sDisable | s-auto → s-idle | 3 | 1,444 → 1,444 | 0 | 0 | 0 / 0 / 0 | 0 | 0 |
| sDisableOff | s-off → s-idleoff | 2 | 1,444 → 1,444 | 0 | 0 | 0 / 0 / 0 | 0 | 0 |
| sNoRHS | s-off → s-qroff | 2 | 1,444 → 1,444 | 0 | 0 | 0 / 0 / 0 | 0 | 0 |
| sQR | s-auto → s-qr | 91 | 35,085 → 35,085 | 0 | 0 | 0 / 0 / 66 | 0 | 0 |
| sRhs | s-off → s-qr | 47 | 24,005 → 24,005 | 0 | 0 | 0 / 0 / 0 | 0 | 0 |
| tAuto | t-off → t-auto | 38 | 1,952 → 2,795 | 885 | 42 | 0 / 878 / 15 | 0 | 6 |
| tDisable | t-auto → t-idle | 2 | 404 → 404 | 0 | 0 | 0 / 0 / 0 | 0 | 0 |
| tDisableOff | t-off → t-idleoff | 2 | 0 → 0 | 0 | 0 | 0 / 0 / 0 | 0 | 0 |
| tNoRHS | t-off → t-qroff | 2 | 0 → 0 | 0 | 0 | 0 / 0 / 0 | 0 | 0 |
| tQR | t-auto → t-qr | 64 | 4,965 → 1,952 | 42 | 3,055 | 0 / 2 / 46 | 22 | 0 |
| tRhs | t-off → t-qr | 38 | 1,952 → 1,952 | 0 | 0 | 0 / 0 / 0 | 0 | 0 |
| tightAuto | s-auto → t-auto | 64 | 37,534 → 4,965 | 0 | 32,569 | 0 / 0 / 12 | 24 | 0 |
| tightOff | s-off → t-off | 36 | 20,683 → 1,452 | 0 | 19,231 | 0 / 0 / 12 | 22 | 0 |
| tightQR | s-qr → t-qr | 60 | 31,763 → 1,452 | 0 | 30,311 | 0 / 0 / 12 | 40 | 0 |
| wAuto | w-off → w-auto | 135 | 7,235 → 11,377 | 4,159 | 17 | 0 / 4,306 / 123 | 0 | 24 |
| wDisable | w-auto → w-idle | 20 | 581 → 581 | 0 | 0 | 0 / 0 / 0 | 0 | 0 |
| wDisableOff | w-off → w-idleoff | 2 | 0 → 0 | 0 | 0 | 0 / 0 / 0 | 0 | 0 |
| wNoRHS | w-off → w-qroff | 2 | 0 → 0 | 0 | 0 | 0 / 0 / 0 | 0 | 0 |
| wQR | w-auto → w-qr | 161 | 12,102 → 7,234 | 17 | 4,885 | 0 / 38 / 37 | 30 | 0 |
| wRhs | w-off → w-qr | 145 | 8,176 → 8,175 | 0 | 1 | 0 / 0 / 0 | 0 | 0 |

## Distinct requests with active support QR on B

| Test | A → B | Requests | Columns over any limit | New | Cleared | New P / E / F | Only B passes | Only A passes |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| cost | t-qr → w-qr | 146 | 5,543 → 8,175 | 4,279 | 1,647 | 206 / 2,602 / 2,232 | 4 | 16 |
| default | s-auto → w-qr | 98 | 42,907 → 4,264 | 0 | 38,643 | 206 / 0 / 551 | 53 | 0 |
| fitQR | s-qr → w-qr | 78 | 32,206 → 2,806 | 0 | 29,400 | 103 / 0 / 430 | 41 | 0 |
| sQR | s-auto → s-qr | 78 | 32,206 → 32,206 | 0 | 0 | 0 / 0 / 66 | 0 | 0 |
| sRhs | s-off → s-qr | 40 | 21,126 → 21,126 | 0 | 0 | 0 / 0 / 0 | 0 | 0 |
| tQR | t-auto → t-qr | 64 | 4,965 → 1,952 | 42 | 3,055 | 0 / 2 / 46 | 22 | 0 |
| tRhs | t-off → t-qr | 38 | 1,952 → 1,952 | 0 | 0 | 0 / 0 / 0 | 0 | 0 |
| tightQR | s-qr → t-qr | 54 | 31,763 → 1,452 | 0 | 30,311 | 0 / 0 / 12 | 40 | 0 |
| wQR | w-auto → w-qr | 146 | 12,102 → 7,234 | 17 | 4,885 | 0 / 38 / 37 | 30 | 0 |
| wRhs | w-off → w-qr | 130 | 8,176 → 8,175 | 0 | 1 | 0 / 0 / 0 | 0 | 0 |

## All trials including repeats

| Test | A → B | Requests | Columns over any limit | New | Cleared | New P / E / F | Only B passes | Only A passes |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| cost | t-qr → w-qr | 162 | 5,895 → 8,881 | 4,939 | 1,953 | 206 / 2,766 / 2,744 | 6 | 17 |
| costAuto | t-auto → w-auto | 74 | 5,976 → 9,163 | 3,800 | 613 | 206 / 2,591 / 1,254 | 4 | 7 |
| costOff | t-off → w-off | 40 | 2,008 → 3,517 | 2,173 | 664 | 206 / 823 / 1,191 | 4 | 6 |
| default | s-auto → w-qr | 111 | 45,786 → 4,264 | 0 | 41,522 | 206 / 0 / 551 | 57 | 0 |
| fitAuto | s-auto → w-auto | 111 | 45,786 → 8,392 | 0 | 37,394 | 206 / 0 / 551 | 33 | 0 |
| fitOff | s-off → w-off | 47 | 24,005 → 2,806 | 0 | 21,199 | 103 / 0 / 430 | 27 | 0 |
| fitQR | s-qr → w-qr | 91 | 35,085 → 2,806 | 0 | 32,279 | 103 / 0 / 430 | 45 | 0 |
| sAuto | s-off → s-auto | 50 | 24,005 → 24,005 | 0 | 0 | 0 / 0 / 22 | 0 | 0 |
| sDisable | s-auto → s-idle | 3 | 1,444 → 1,444 | 0 | 0 | 0 / 0 / 0 | 0 | 0 |
| sDisableOff | s-off → s-idleoff | 2 | 1,444 → 1,444 | 0 | 0 | 0 / 0 / 0 | 0 | 0 |
| sNoRHS | s-off → s-qroff | 2 | 1,444 → 1,444 | 0 | 0 | 0 / 0 / 0 | 0 | 0 |
| sQR | s-auto → s-qr | 91 | 35,085 → 35,085 | 0 | 0 | 0 / 0 / 66 | 0 | 0 |
| sRhs | s-off → s-qr | 47 | 24,005 → 24,005 | 0 | 0 | 0 / 0 / 0 | 0 | 0 |
| tAuto | t-off → t-auto | 40 | 2,008 → 2,833 | 895 | 70 | 0 / 882 / 21 | 0 | 6 |
| tDisable | t-auto → t-idle | 2 | 404 → 404 | 0 | 0 | 0 / 0 / 0 | 0 | 0 |
| tDisableOff | t-off → t-idleoff | 2 | 0 → 0 | 0 | 0 | 0 / 0 / 0 | 0 | 0 |
| tNoRHS | t-off → t-qroff | 2 | 0 → 0 | 0 | 0 | 0 / 0 / 0 | 0 | 0 |
| tQR | t-auto → t-qr | 66 | 5,003 → 2,008 | 70 | 3,065 | 0 / 2 / 74 | 22 | 0 |
| tRhs | t-off → t-qr | 40 | 2,008 → 2,008 | 0 | 0 | 0 / 0 / 0 | 0 | 0 |
| tightAuto | s-auto → t-auto | 64 | 37,534 → 4,965 | 0 | 32,569 | 0 / 0 / 12 | 24 | 0 |
| tightOff | s-off → t-off | 36 | 20,683 → 1,452 | 0 | 19,231 | 0 / 0 / 12 | 22 | 0 |
| tightQR | s-qr → t-qr | 60 | 31,763 → 1,452 | 0 | 30,311 | 0 / 0 / 12 | 40 | 0 |
| wAuto | w-off → w-auto | 144 | 7,941 → 12,099 | 4,192 | 34 | 0 / 4,332 / 130 | 0 | 24 |
| wDisable | w-auto → w-idle | 20 | 581 → 581 | 0 | 0 | 0 / 0 / 0 | 0 | 0 |
| wDisableOff | w-off → w-idleoff | 2 | 0 → 0 | 0 | 0 | 0 / 0 / 0 | 0 | 0 |
| wNoRHS | w-off → w-qroff | 2 | 0 → 0 | 0 | 0 | 0 / 0 / 0 | 0 | 0 |
| wQR | w-auto → w-qr | 169 | 12,824 → 7,940 | 34 | 4,918 | 0 / 57 / 51 | 30 | 0 |
| wRhs | w-off → w-qr | 153 | 8,882 → 8,881 | 0 | 1 | 0 / 0 / 0 | 0 | 0 |
