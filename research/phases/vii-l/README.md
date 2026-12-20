# Phase VII-L — fault-labelled acoustic datasets

Research stage: verified dataset descriptions; no independent labelled bearing benchmark was run in VII-L.

| Dataset | Published source | Acoustic fault labels | Main caveat |
|---|---|---|---|
| University of Ottawa UORED-VAFCLS v5 | https://data.mendeley.com/datasets/y2px5tg92h/5 (CC BY 4.0) | Inner/outer/ball/cage bearing faults; 20 bearings, healthy/developing/faulty | Group by physical bearing and preserve per-condition load and speed. |
| University of Ottawa UOEMD-VAFCVS v1 | https://data.mendeley.com/datasets/msxs4vj48g/1 (CC BY 4.0) | Mechanical/electrical motor faults, microphone column | A physical motor can be confounded with its fault class; do not claim motor-independent diagnosis from random windows. |
| Variable-load multimodal rotating machine | https://data.mendeley.com/datasets/ztmf3m7h5x/3 (CC BY 4.0) | Bearing/shaft/rotor fault conditions and severities | Operating load is a diagnostic confound. |
| MaFaulDa | https://www02.smt.ufrj.br/~offshore/mfs/page_01.html | Imbalance, misalignment, bearing faults; includes microphone | Independent redistribution license must be verified. |
| FSTF bearing acoustic | https://data.mendeley.com/datasets/n9y9c7xrz3/1 (CC BY 4.0) | Six bearing states, three speed bands and two capture methods | Repeated recordings from same physical condition; not independently new bearings. |

MIMII anomaly labels alone cannot establish exact defective components. Do not use vibration-only CWRU accelerometer measurements to claim microphone-only diagnosis. Validation must prevent segments from the same original recording or physical specimen entering both training and test partitions.
