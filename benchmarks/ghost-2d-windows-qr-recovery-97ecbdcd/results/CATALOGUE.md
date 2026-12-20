# Earlier Windows failure catalogue

The 136 Phase 4 labels can share a source mesh, solve and angle. A row counts one channel and one metric. See [failure_groups.csv](failure_groups.csv) for all masks and [scope_members.csv](scope_members.csv) for the unique configurations in each summary. The [interactive review](../REVIEW.html) displays full requests. The [original configurations](../requests.json) retain the reduced examples.

## Replication by label

Full requests have 361 angles. Shortest requests preserve the earlier short grid. Active requests also need an accepted support-reduced QR proposal at a failed angle. A field reproduction must fail with both the short and full channel peak. A regression must fail at an original target angle that still passes on B under both normalizations. The Q and R columns count labels with at least one qualifying angle. Mask match compares the requested metric at every returned angle. The field hash spans both polarizations, so hashes can differ despite matching masks.

| Request | Scope | Labels | Keys | Key × fit | Q | R | Q hash vs archive | Q mask vs archive | R mask vs Q |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| full | all | 136 | 43 | 63 | 136 | 136 | 131 | 135 | 136 |
| full | priority | 17 | 7 | 10 | 17 | 17 | 16 | 17 | 17 |
| full | over limit | 102 | 38 | 56 | 102 | 102 | 98 | 101 | 102 |
| full | new vs ordinary | 34 | 20 | 24 | 34 | 34 | 33 | 34 | 34 |
| shortest | all | 136 | 76 | 86 | 136 | 136 | 126 | 136 | 136 |
| shortest | priority | 17 | 9 | 12 | 17 | 17 | 14 | 17 | 17 |
| shortest | over limit | 102 | 50 | 60 | 102 | 102 | 93 | 102 | 102 |
| shortest | new vs ordinary | 34 | 26 | 26 | 34 | 34 | 33 | 34 | 34 |
| active | all | 136 | 75 | 85 | 136 | 136 | 126 | 136 | 136 |
| active | priority | 17 | 9 | 11 | 17 | 17 | 14 | 17 | 17 |
| active | over limit | 102 | 58 | 68 | 102 | 102 | 93 | 102 | 102 |
| active | new vs ordinary | 34 | 26 | 26 | 34 | 34 | 33 | 34 | 34 |

## Full requests

P and E denote physical and equilibrated backward error. F denotes complex field. S, T and W denote standard, tight and weighted. A plus sign marks a regression relative to B. B, Q and R show total channel misses for that metric. Introduced and resolved compare R with B on all 361 angles. The retained count covers only the original target angles meeting the classification on R. Totals across rows would double-count shared failures.

### Priority set

| ID | Input | GHz / order / threads | Test | B | Q | R | New | Cleared | Retained | R peak |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F005 | coatSkew | 1 / P3 / 4T | W HH P | 103 | 103 | 103 | 0 | 0 | 103 | 1.1923e-12 @ 205° |
| F013 | coatSkewHigh | 1.35 / P1 / 4T | W VV F | 123 | 123 | 123 | 0 | 0 | 123 | 1.2523e-10 @ 255° |
| F019 | coatLarge | 1 / P2 / 4T | W HH E | 361 | 361 | 361 | 0 | 0 | 361 | 1.5025e-12 @ 27° |
| F020 | coatLarge | 1 / P3 / 4T | W VV E | 134 | 134 | 134 | 0 | 0 | 134 | 1.0748e-12 @ 234° |
| F021 | coatLarge | 1 / P3 / 4T | W VV F | 15 | 15 | 15 | 0 | 0 | 15 | 1.0226e-10 @ 197° |
| F022 | coatLarge | 1 / P3 / 4T | T HH E | 361 | 361 | 361 | 0 | 0 | 361 | 1.5329e-12 @ 133° |
| F023 | coatLarge | 1 / P3 / 4T | W HH E | 361 | 361 | 361 | 0 | 0 | 361 | 3.7755e-12 @ 318° |
| F032 | coatHighN56 | 1 / P3 / 4T | W HH F+ | 45 | 50 | 50 | 5 | 0 | 5 | 1.1774e-10 @ 244° |
| F053 | coatHighN96 | 1 / P3 / 4T | W HH E | 361 | 361 | 361 | 0 | 0 | 361 | 1.9386e-12 @ 279° |
| F054 | coatHighN96 | 1 / P3 / 4T | T HH E | 361 | 361 | 361 | 0 | 0 | 361 | 1.3835e-12 @ 247° |
| F055 | coatHighN96 | 1 / P3 / 4T | T HH F | 110 | 119 | 119 | 12 | 3 | 119 | 1.4157e-10 @ 13° |
| F093 | coatHighN55 | 1 / P3 / 4T | W VV F | 171 | 171 | 171 | 0 | 0 | 171 | 1.6204e-10 @ 339° |
| F094 | coatHighN55 | 1 / P3 / 4T | W HH E | 217 | 210 | 210 | 19 | 26 | 210 | 1.0431e-12 @ 336° |
| F095 | coatHighN55 | 1 / P3 / 4T | W HH E+ | 217 | 210 | 210 | 19 | 26 | 19 | 1.0431e-12 @ 336° |
| F096 | coatHighN55 | 1 / P3 / 4T | W HH F | 48 | 49 | 49 | 1 | 0 | 49 | 1.2677e-10 @ 58° |
| F097 | coatHighN55 | 1 / P3 / 4T | W HH F+ | 48 | 49 | 49 | 1 | 0 | 1 | 1.2677e-10 @ 58° |
| F098 | coatHighN55 | 1 / P3 / 4T | T HH E | 52 | 46 | 46 | 0 | 6 | 46 | 1.0192e-12 @ 291° |

### Additional archived cases

| ID | Input | GHz / order / threads | Test | B | Q | R | New | Cleared | Retained | R peak |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F001 | coatHigh | 1 / P1 / 4T | S HH F+ | 70 | 96 | 96 | 26 | 0 | 26 | 1.1415e-10 @ 202° |
| F002 | coatHigh | 1 / P1 / 1T | S HH F+ | 70 | 96 | 96 | 26 | 0 | 26 | 1.1403e-10 @ 202° |
| F003 | coatSkewHigh | 1 / P1 / 4T | S HH F+ | 269 | 270 | 270 | 1 | 0 | 1 | 2.7851e-10 @ 352° |
| F004 | coatMixed | 1 / P1 / 4T | S HH F+ | 255 | 254 | 254 | 7 | 8 | 7 | 3.4177e-10 @ 86° |
| F006 | coatHigh | 1 / P2 / 4T | S HH F+ | 337 | 337 | 337 | 2 | 2 | 2 | 8.6394e-10 @ 262° |
| F007 | coatHigh | 1 / P3 / 4T | W VV F | 149 | 149 | 149 | 0 | 0 | 149 | 2.2867e-10 @ 271° |
| F008 | coatHigh | 1 / P3 / 4T | T VV F | 139 | 139 | 139 | 0 | 0 | 139 | 1.8014e-10 @ 180° |
| F009 | coatHigh | 1 / P3 / 4T | W HH E | 361 | 361 | 361 | 0 | 0 | 361 | 2.0248e-12 @ 91° |
| F010 | coatHigh | 1 / P3 / 4T | T HH E | 361 | 361 | 361 | 0 | 0 | 361 | 1.8028e-12 @ 259° |
| F011 | coatHigh | 1 / P3 / 4T | T HH F | 137 | 136 | 136 | 3 | 4 | 136 | 1.3537e-10 @ 11° |
| F012 | coatHigh | 1 / P3 / 4T | T HH F+ | 137 | 136 | 136 | 3 | 4 | 3 | 1.3537e-10 @ 11° |
| F014 | coatN640 | 1 / P1 / 4T | W HH E | 343 | 21 | 21 | 0 | 322 | 21 | 1.0048e-12 @ 130° |
| F015 | coatN800 | 1 / P1 / 4T | W HH E | 361 | 361 | 361 | 0 | 0 | 361 | 1.7139e-12 @ 217° |
| F016 | coatN960 | 1 / P1 / 4T | W HH E | 361 | 361 | 361 | 0 | 0 | 361 | 1.7519e-12 @ 212° |
| F017 | coatN190 | 1 / P3 / 4T | W HH E | 361 | 361 | 361 | 0 | 0 | 361 | 1.4204e-12 @ 122° |
| F018 | coatN250 | 1 / P3 / 4T | W HH E | 361 | 361 | 361 | 0 | 0 | 361 | 2.0381e-12 @ 227° |
| F024 | coatSkew | 1 / P3 / 1T | W HH P | 103 | 103 | 103 | 0 | 0 | 103 | 1.1923e-12 @ 205° |
| F025 | coatHigh | 1 / P3 / 1T | W VV F | 149 | 149 | 149 | 0 | 0 | 149 | 2.289e-10 @ 271° |
| F026 | coatHigh | 1 / P3 / 1T | T VV F | 140 | 139 | 139 | 0 | 1 | 139 | 1.8009e-10 @ 181° |
| F027 | coatHigh | 1 / P3 / 1T | W HH E | 361 | 361 | 361 | 0 | 0 | 361 | 2.0248e-12 @ 91° |
| F028 | coatHigh | 1 / P3 / 1T | T HH E | 361 | 361 | 361 | 0 | 0 | 361 | 1.8028e-12 @ 259° |
| F029 | coatHigh | 1 / P3 / 1T | T HH F | 137 | 136 | 136 | 3 | 4 | 136 | 1.3535e-10 @ 11° |
| F030 | coatHigh | 1 / P3 / 1T | T HH F+ | 137 | 136 | 136 | 3 | 4 | 3 | 1.3535e-10 @ 11° |
| F031 | coatHighN56 | 1 / P3 / 4T | W HH F | 45 | 50 | 50 | 5 | 0 | 50 | 1.1774e-10 @ 244° |
| F033 | coatHighN56 | 1 / P3 / 4T | T HH F | 17 | 28 | 28 | 14 | 3 | 28 | 1.0499e-10 @ 192° |
| F034 | coatHighN64 | 1 / P3 / 4T | W HH F | 73 | 73 | 73 | 0 | 0 | 73 | 1.4054e-10 @ 245° |
| F035 | coatHighN64 | 1 / P3 / 4T | T HH E | 344 | 323 | 323 | 0 | 21 | 323 | 1.1073e-12 @ 254° |
| F036 | coatHighN64 | 1 / P3 / 4T | T HH F | 39 | 39 | 39 | 0 | 0 | 39 | 1.1684e-10 @ 8° |
| F037 | coatHighN72 | 1 / P3 / 4T | W HH E | 96 | 40 | 40 | 0 | 56 | 40 | 1.0207e-12 @ 230° |
| F038 | coatHighN72 | 1 / P3 / 4T | T HH E | 309 | 278 | 278 | 0 | 31 | 278 | 1.0705e-12 @ 146° |
| F039 | coatHighN72 | 1 / P3 / 4T | T HH F | 102 | 91 | 91 | 3 | 14 | 91 | 1.1279e-10 @ 184° |
| F040 | coatHighN80 | 1 / P3 / 4T | T VV F | 329 | 329 | 329 | 0 | 0 | 329 | 3.0258e-10 @ 102° |
| F041 | coatHighN80 | 1 / P3 / 4T | W HH E | 361 | 361 | 361 | 0 | 0 | 361 | 1.6127e-12 @ 90° |
| F042 | coatHighN80 | 1 / P3 / 4T | W HH F | 259 | 262 | 262 | 7 | 4 | 262 | 1.5164e-10 @ 224° |
| F043 | coatHighN80 | 1 / P3 / 4T | W HH F+ | 259 | 262 | 262 | 7 | 4 | 7 | 1.5164e-10 @ 224° |
| F044 | coatHighN80 | 1 / P3 / 4T | T HH E | 262 | 240 | 240 | 0 | 22 | 240 | 1.1131e-12 @ 273° |
| F045 | coatHighN80 | 1 / P3 / 4T | T HH F | 42 | 43 | 43 | 5 | 4 | 43 | 1.1241e-10 @ 4° |
| F046 | coatHighN88 | 1 / P3 / 4T | W VV F | 64 | 65 | 65 | 1 | 0 | 64 | 1.815e-10 @ 265° |
| F047 | coatHighN88 | 1 / P3 / 4T | T VV F | 205 | 205 | 205 | 0 | 0 | 205 | 1.4639e-10 @ 183° |
| F048 | coatHighN88 | 1 / P3 / 4T | W HH E | 361 | 361 | 361 | 0 | 0 | 361 | 1.7198e-12 @ 147° |
| F049 | coatHighN88 | 1 / P3 / 4T | W HH F | 168 | 181 | 181 | 14 | 1 | 181 | 1.9313e-10 @ 56° |
| F050 | coatHighN88 | 1 / P3 / 4T | W HH F+ | 168 | 181 | 181 | 14 | 1 | 14 | 1.9313e-10 @ 56° |
| F051 | coatHighN88 | 1 / P3 / 4T | T HH E | 361 | 361 | 361 | 0 | 0 | 361 | 1.5046e-12 @ 79° |
| F052 | coatHighN88 | 1 / P3 / 4T | T HH F | 97 | 94 | 94 | 4 | 7 | 94 | 1.584e-10 @ 194° |
| F056 | coatHighN104 | 1 / P3 / 4T | W VV F | 169 | 169 | 169 | 0 | 0 | 169 | 2.8282e-10 @ 73° |
| F057 | coatHighN104 | 1 / P3 / 4T | W HH E | 361 | 361 | 361 | 0 | 0 | 361 | 2.2007e-12 @ 101° |
| F058 | coatHighN104 | 1 / P3 / 4T | W HH F | 239 | 238 | 238 | 0 | 1 | 238 | 6.9646e-10 @ 187° |
| F059 | coatHighN104 | 1 / P3 / 4T | T HH E | 361 | 361 | 361 | 0 | 0 | 361 | 1.7725e-12 @ 72° |
| F060 | coatHighN104 | 1 / P3 / 4T | T HH F | 111 | 112 | 112 | 2 | 1 | 112 | 1.5748e-10 @ 16° |
| F061 | coatHighN112 | 1 / P3 / 4T | W VV F | 75 | 75 | 75 | 0 | 0 | 75 | 1.7824e-10 @ 1° |
| F062 | coatHighN112 | 1 / P3 / 4T | W HH E | 361 | 361 | 361 | 0 | 0 | 361 | 2.0878e-12 @ 95° |
| F063 | coatHighN112 | 1 / P3 / 4T | W HH F | 25 | 19 | 19 | 5 | 11 | 19 | 1.0182e-10 @ 228° |
| F064 | coatHighN112 | 1 / P3 / 4T | W HH F+ | 25 | 19 | 19 | 5 | 11 | 5 | 1.0182e-10 @ 228° |
| F065 | coatHighN112 | 1 / P3 / 4T | T HH E | 361 | 361 | 361 | 0 | 0 | 361 | 1.8338e-12 @ 254° |
| F066 | coatHighN112 | 1 / P3 / 4T | T HH F | 118 | 119 | 119 | 2 | 1 | 119 | 1.7033e-10 @ 9° |
| F067 | coatHighN116 | 1 / P3 / 4T | W HH E | 361 | 361 | 361 | 0 | 0 | 361 | 1.9435e-12 @ 93° |
| F068 | coatHighN116 | 1 / P3 / 4T | T HH E | 361 | 361 | 361 | 0 | 0 | 361 | 1.7711e-12 @ 253° |
| F069 | coatHighN116 | 1 / P3 / 4T | T HH F | 106 | 104 | 104 | 2 | 4 | 104 | 1.4599e-10 @ 189° |
| F070 | coatHighN119 | 1 / P3 / 4T | W VV F | 22 | 22 | 22 | 0 | 0 | 22 | 1.0937e-10 @ 213° |
| F071 | coatHighN119 | 1 / P3 / 4T | W HH E | 361 | 361 | 361 | 0 | 0 | 361 | 1.9352e-12 @ 245° |
| F072 | coatHighN119 | 1 / P3 / 4T | T HH E | 361 | 361 | 361 | 0 | 0 | 361 | 1.5975e-12 @ 43° |
| F073 | coatHighN119 | 1 / P3 / 4T | T HH F | 60 | 56 | 56 | 0 | 4 | 56 | 1.2885e-10 @ 60° |
| F074 | coatSkewHigh | 1.34 / P1 / 4T | W VV F | 41 | 41 | 41 | 0 | 0 | 41 | 1.6016e-10 @ 298° |
| F075 | coatSkewHigh | 1.35 / P1 / 1T | W VV F | 123 | 123 | 123 | 0 | 0 | 123 | 1.2522e-10 @ 255° |
| F076 | coatN640 | 1 / P1 / 1T | W HH E | 343 | 21 | 21 | 0 | 322 | 21 | 1.0048e-12 @ 130° |
| F077 | coatN620 | 1 / P1 / 4T | W HH E | 285 | 46 | 46 | 0 | 239 | 46 | 1.0261e-12 @ 124° |
| F078 | coatN660 | 1 / P1 / 4T | W HH E | 90 | 90 | 90 | 0 | 0 | 90 | 1.0329e-12 @ 131° |
| F079 | coatHighN56 | 1 / P3 / 1T | W HH F | 46 | 48 | 48 | 2 | 0 | 48 | 1.1777e-10 @ 244° |
| F080 | coatHighN56 | 1 / P3 / 1T | W HH F+ | 46 | 48 | 48 | 2 | 0 | 2 | 1.1777e-10 @ 244° |
| F081 | coatHighN56 | 1 / P3 / 1T | T HH F | 17 | 28 | 28 | 14 | 3 | 28 | 1.0496e-10 @ 192° |
| F082 | coatHighN56 | 1 / P3 / 1T | T HH F+ | 17 | 28 | 28 | 14 | 3 | 14 | 1.0496e-10 @ 192° |
| F083 | coatHighN56 | 1 / P3 / 4T | W HH F | 45 | 50 | 50 | 5 | 0 | 50 | 1.1774e-10 @ 244° |
| F084 | coatHighN56 | 1 / P3 / 4T | W HH F+ | 45 | 50 | 50 | 5 | 0 | 5 | 1.1774e-10 @ 244° |
| F085 | coatHighN56 | 1 / P3 / 4T | T HH F | 17 | 28 | 28 | 14 | 3 | 28 | 1.0499e-10 @ 192° |
| F086 | coatHighN56 | 1 / P3 / 4T | T HH F+ | 17 | 28 | 28 | 14 | 3 | 14 | 1.0499e-10 @ 192° |
| F087 | coatHighN44 | 1 / P3 / 4T | W VV F | 33 | 33 | 33 | 0 | 0 | 33 | 1.1934e-10 @ 274° |
| F088 | coatHighN44 | 1 / P3 / 4T | T VV F | 85 | 85 | 85 | 0 | 0 | 85 | 1.5071e-10 @ 74° |
| F089 | coatHighN50 | 1 / P3 / 4T | W HH F | 117 | 111 | 111 | 1 | 7 | 111 | 1.1865e-10 @ 112° |
| F090 | coatHighN50 | 1 / P3 / 4T | W HH F+ | 117 | 111 | 111 | 1 | 7 | 1 | 1.1865e-10 @ 112° |
| F091 | coatHighN51 | 1 / P3 / 4T | T HH F | 6 | 12 | 12 | 6 | 0 | 12 | 1.0105e-10 @ 7° |
| F092 | coatHighN54 | 1 / P3 / 4T | T HH E | 127 | 125 | 125 | 1 | 3 | 125 | 1.0587e-12 @ 269° |
| F099 | coatHighN44 | 1 / P3 / 1T | T VV F | 84 | 84 | 84 | 0 | 0 | 84 | 1.5087e-10 @ 74° |
| F100 | coatHighN44 | 1 / P3 / 1T | W VV F | 33 | 33 | 33 | 0 | 0 | 33 | 1.1975e-10 @ 274° |
| F101 | coatHighN44 | 1 / P3 / 4T | T VV F | 85 | 85 | 85 | 0 | 0 | 85 | 1.5071e-10 @ 74° |
| F102 | coatHighN44 | 1 / P3 / 4T | W VV F | 33 | 33 | 33 | 0 | 0 | 33 | 1.1934e-10 @ 274° |
| F103 | coatHighN50 | 1 / P3 / 1T | W HH F | 118 | 111 | 111 | 1 | 8 | 111 | 1.1861e-10 @ 111° |
| F104 | coatHighN50 | 1 / P3 / 1T | W HH F+ | 118 | 111 | 111 | 1 | 8 | 1 | 1.1861e-10 @ 111° |
| F105 | coatHighN50 | 1 / P3 / 4T | W HH F | 117 | 111 | 111 | 1 | 7 | 111 | 1.1865e-10 @ 112° |
| F106 | coatHighN50 | 1 / P3 / 4T | W HH F+ | 117 | 111 | 111 | 1 | 7 | 1 | 1.1865e-10 @ 112° |
| F107 | coatHighN51 | 1 / P3 / 1T | T HH F | 6 | 12 | 12 | 6 | 0 | 12 | 1.0106e-10 @ 7° |
| F108 | coatHighN51 | 1 / P3 / 1T | T HH F+ | 6 | 12 | 12 | 6 | 0 | 6 | 1.0106e-10 @ 7° |
| F109 | coatHighN51 | 1 / P3 / 4T | T HH F | 6 | 12 | 12 | 6 | 0 | 12 | 1.0105e-10 @ 7° |
| F110 | coatHighN51 | 1 / P3 / 4T | T HH F+ | 6 | 12 | 12 | 6 | 0 | 6 | 1.0105e-10 @ 7° |
| F111 | coatHighN54 | 1 / P3 / 1T | T HH E | 127 | 125 | 125 | 1 | 3 | 125 | 1.0587e-12 @ 269° |
| F112 | coatHighN54 | 1 / P3 / 1T | T HH E+ | 127 | 125 | 125 | 1 | 3 | 1 | 1.0587e-12 @ 269° |
| F113 | coatHighN54 | 1 / P3 / 4T | T HH E | 127 | 125 | 125 | 1 | 3 | 125 | 1.0587e-12 @ 269° |
| F114 | coatHighN54 | 1 / P3 / 4T | T HH E+ | 127 | 125 | 125 | 1 | 3 | 1 | 1.0587e-12 @ 269° |
| F115 | coatHighN55 | 1 / P3 / 1T | W VV F | 171 | 171 | 171 | 0 | 0 | 171 | 1.6187e-10 @ 339° |
| F116 | coatHighN55 | 1 / P3 / 1T | S HH F+ | 333 | 333 | 333 | 2 | 2 | 2 | 6.3695e-10 @ 100° |
| F117 | coatHighN55 | 1 / P3 / 1T | T HH E | 52 | 46 | 46 | 0 | 6 | 46 | 1.0192e-12 @ 291° |
| F118 | coatHighN55 | 1 / P3 / 1T | W HH E | 217 | 210 | 210 | 19 | 26 | 210 | 1.0431e-12 @ 336° |
| F119 | coatHighN55 | 1 / P3 / 1T | W HH E+ | 217 | 210 | 210 | 19 | 26 | 19 | 1.0431e-12 @ 336° |
| F120 | coatHighN55 | 1 / P3 / 1T | W HH F | 48 | 49 | 49 | 1 | 0 | 49 | 1.2675e-10 @ 58° |
| F121 | coatHighN55 | 1 / P3 / 1T | W HH F+ | 48 | 49 | 49 | 1 | 0 | 1 | 1.2675e-10 @ 58° |
| F122 | coatHighN55 | 1 / P3 / 4T | W VV F | 171 | 171 | 171 | 0 | 0 | 171 | 1.6204e-10 @ 339° |
| F123 | coatHighN55 | 1 / P3 / 4T | S HH F+ | 333 | 333 | 333 | 2 | 2 | 2 | 6.3696e-10 @ 100° |
| F124 | coatHighN55 | 1 / P3 / 4T | T HH E | 52 | 46 | 46 | 0 | 6 | 46 | 1.0192e-12 @ 291° |
| F125 | coatHighN55 | 1 / P3 / 4T | W HH E | 217 | 210 | 210 | 19 | 26 | 210 | 1.0431e-12 @ 336° |
| F126 | coatHighN55 | 1 / P3 / 4T | W HH E+ | 217 | 210 | 210 | 19 | 26 | 19 | 1.0431e-12 @ 336° |
| F127 | coatHighN55 | 1 / P3 / 4T | W HH F | 48 | 49 | 49 | 1 | 0 | 49 | 1.2677e-10 @ 58° |
| F128 | coatHighN55 | 1 / P3 / 4T | W HH F+ | 48 | 49 | 49 | 1 | 0 | 1 | 1.2677e-10 @ 58° |
| F129 | coatHighN56 | 1 / P3 / 1T | T HH F | 17 | 28 | 28 | 14 | 3 | 28 | 1.0496e-10 @ 192° |
| F130 | coatHighN56 | 1 / P3 / 1T | T HH F+ | 17 | 28 | 28 | 14 | 3 | 14 | 1.0496e-10 @ 192° |
| F131 | coatHighN56 | 1 / P3 / 1T | W HH F | 46 | 48 | 48 | 2 | 0 | 48 | 1.1777e-10 @ 244° |
| F132 | coatHighN56 | 1 / P3 / 1T | W HH F+ | 46 | 48 | 48 | 2 | 0 | 2 | 1.1777e-10 @ 244° |
| F133 | coatHighN56 | 1 / P3 / 4T | T HH F | 17 | 28 | 28 | 14 | 3 | 28 | 1.0499e-10 @ 192° |
| F134 | coatHighN56 | 1 / P3 / 4T | T HH F+ | 17 | 28 | 28 | 14 | 3 | 14 | 1.0499e-10 @ 192° |
| F135 | coatHighN56 | 1 / P3 / 4T | W HH F | 45 | 50 | 50 | 5 | 0 | 50 | 1.1774e-10 @ 244° |
| F136 | coatHighN56 | 1 / P3 / 4T | W HH F+ | 45 | 50 | 50 | 5 | 0 | 5 | 1.1774e-10 @ 244° |

## Priority reductions

Narrowed counts angles on accepted R batches where the QR input omitted at least one zero row. Q and R count qualifying target angles.

| ID | Request | Angles (°) | Batch | Narrowed | Q | R | R overlap (°) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F005 | shortest | 205 | 256 | 0 | 1 | 1 | 205 |
| F005 | active | 190…221 | 32 | 32 | 32 | 32 | 190..221 |
| F013 | shortest | 255 | 256 | 0 | 1 | 1 | 255 |
| F013 | active | 240…271 | 32 | 32 | 32 | 32 | 240..271 |
| F019 | shortest | 27 | 256 | 0 | 1 | 1 | 27 |
| F019 | active | 0…31 | 32 | 32 | 32 | 32 | 0..31 |
| F020 | shortest | 198 | 256 | 0 | 1 | 1 | 198 |
| F020 | active | 197…228 | 32 | 32 | 32 | 32 | 197..228 |
| F021 | shortest | 198 | 256 | 0 | 1 | 1 | 198 |
| F021 | active | 197…228 | 32 | 32 | 8 | 8 | 197..204 |
| F022 | shortest | 198 | 256 | 0 | 1 | 1 | 198 |
| F022 | active | 197…228 | 32 | 32 | 32 | 32 | 197..228 |
| F023 | shortest | 198 | 256 | 0 | 1 | 1 | 198 |
| F023 | active | 197…228 | 32 | 32 | 32 | 32 | 197..228 |
| F032 | shortest | 198…229 | 31 | 31 | 2 | 2 | 221..222 |
| F032 | active | 198…229 | 31 | 31 | 2 | 2 | 221..222 |
| F053 | shortest | 188 | 256 | 0 | 1 | 1 | 188 |
| F053 | active | 198…229 | 32 | 32 | 32 | 32 | 198..229 |
| F054 | shortest | 188 | 256 | 0 | 1 | 1 | 188 |
| F054 | active | 198…229 | 32 | 32 | 32 | 32 | 198..229 |
| F055 | shortest | 188 | 256 | 0 | 1 | 1 | 188 |
| F055 | active | 198…229 | 32 | 32 | 24 | 24 | 198..221 |
| F093 | shortest | 303 | 256 | 0 | 1 | 1 | 303 |
| F093 | active | 52…83 | 32 | 32 | 18 | 18 | 66..83 |
| F094 | shortest | 303 | 256 | 0 | 1 | 1 | 303 |
| F094 | active | 68…99 | 27 | 32 | 19 | 19 | 68..86 |
| F095 | shortest | 68…99 | 27 | 32 | 6 | 6 | 72 79..81 85..86 |
| F095 | active | 68…99 | 27 | 32 | 6 | 6 | 72 79..81 85..86 |
| F096 | shortest | 58 | 256 | 0 | 1 | 1 | 58 |
| F096 | active | 52…83 | 32 | 32 | 32 | 32 | 52..83 |
| F097 | shortest | 68…99 | 27 | 32 | 1 | 1 | 83 |
| F097 | active | 68…99 | 27 | 32 | 1 | 1 | 83 |
| F098 | shortest | 303 | 256 | 0 | 1 | 1 | 303 |
| F098 | active | 260…291 | 32 | 32 | 22 | 22 | 270..291 |
