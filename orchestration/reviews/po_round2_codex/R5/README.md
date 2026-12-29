# PO SOLVER CROSS REVIEW 2 (Codex): R5

**Verdict.** Austin includes both measurements and calculations, and the EMCC paper reports measurements for all five shapes, but only the Austin deposit has a verified open data license in the records checked here.

## Source and rights check

| Source | What was measured | What was calculated | Reuse evidence |
| --- | --- | --- | --- |
| Jonathan Kelley, [Austin RCS Benchmark Suite](https://doi.org/10.21227/tbn0-sv67), IEEE DataPort, 2025 | Measurements are one source of reference results. The catalog counts 83 of 1,303 problems with reference results. It does not count measured curves separately. | The same total includes full-wave calculations and analytical references. | [DataCite](https://api.datacite.org/dois/10.21227/tbn0-sv67) and [the publisher](https://ieee-dataport.org/documents/austin-rcs-benchmark-suite) list [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit the creator, cite the deposit and license, retain applicable notices and identify changes. |
| Kelley, Maicke, Chamulak, Courtney and Yilmaz, [EXPEDITE-RCS paper](https://doi.org/10.47037/2020.ACES.J.351173), 2020 | The team measured physical scale models. | The team also produced numerical predictions. The paper describes both series. | The [paper record](https://api.crossref.org/works/10.47037/2020.ACES.J.351173) establishes provenance. The DataPort license applies to the covered deposit. It does not establish rights to other copies or article figures. |
| Woo, Wang, Schuh and Sanders, [EMCC paper](https://doi.org/10.1109/74.210840), IEEE Antennas and Propagation Magazine 35(1), 84–89, 1993 | The [indexed abstract](https://api.openalex.org/works/https://doi.org/10.1109/74.210840) describes measurements of the NASA almond, ogive, double ogive, cone-sphere and cone-sphere with gap. | A later simulation of a named shape has separate provenance. | [Crossref](https://api.crossref.org/works/10.1109/74.210840) gives [IEEE terms](https://ieeexplore.ieee.org/Xplorehelp/downloads/license-information/IEEE.html) for the article. No open grant for the underlying data was verified. |

All three sources are external to GRIM. No measurement arrays, graphs, meshes or paper text were redistributed. No individual series was authenticated by file, and no comparison or uncertainty estimate was made. The 3 dB question remains open.

## Repeat from the review branch

`python orchestration/reviews/po_round2_codex/R5/check_sources.py`

The script uses Python's standard library and four public catalog endpoints. It checks the identifiers, rights field and selected terms in the metadata. [Saved output](catalog.json) includes the source URLs. Classifications are a reading of those records. A keyword match alone cannot establish a license or authenticate a data file.
