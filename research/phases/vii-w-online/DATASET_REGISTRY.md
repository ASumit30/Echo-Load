# Acoustic-bearing public dataset registry — online first

As audited 21 December 2026. "Publicly downloadable" does not imply verified raw-file redistribution rights. Retain the original source identifiers and preserve physical specimen groups.

| Origin / official identifier | Real modality | Grouping and labels | Actual raw status | License status | Research role |
|---|---|---|---|---|---|
| [AHU](https://github.com/Lab-of-AMFD/AHU-Parabolic-Acoustic-Mirror-Bearing-Dataset) / [public Drive](https://drive.google.com/drive/folders/1Ul3F-i-szqncYjdr7SBZS-g7-fdw6eT0) | 20kHz `.mat` microphone, 25s; DM + parabolic mirror PM | 9 defect specimens + 1 healthy ref, ball/inner/outer with pitting/crack/wear, 600/900/1200 RPM, paired acquisitions | **60/60 actually downloaded, SHA256 hashed, and parsed** | GitHub no explicit license. Raw files kept outside public GitHub | New real external test and within-rig specimen-grouped feasibility; now exposed development source |
| [FSTF](https://data.mendeley.com/datasets/n9y9c7xrz3/1), DOI `10.17632/n9y9c7xrz3.1` | 44.1 kHz audio MAT, stethoscope/direct | 36 originals across 6 classes, 3 speeds, 2 sensor arrangements; fixed physical specimens unclear | 24 common-class files loaded from original hash-verified ZIP | CC BY 4.0 | Prior source model training |
| [Ottawa UORED-VAFCLS](https://data.mendeley.com/datasets/y2px5tg92h/5), DOI `10.17632/y2px5tg92h.5` | microphone column plus vibration, speed, load | 60 raw MAT recordings, 20 physical bearings, 3 stages; 15 bearings/45 files used by four-class source train | 45 files individually SHA verified | CC BY 4.0 | Prior source model training; not untouched test |
| [MAFAULDA](https://www02.smt.ufrj.br/~offshore/mfs/page_01.html) | acoustic mic plus vibration/tach | 32 original test recordings in VII-U; inner label folder `cage_fault` ambiguous | Measured and previously exposed | No independently confirmed redistribution license | Prior external negative test; no longer untouched |
| [MCAD normal](https://data.mendeley.com/datasets/j99rf8rsrz/1), DOI `10.17632/j99rf8rsrz.1` | 3 mic, 32,768 Hz, `.bkc` | normal; 3 speeds × 3 loads × 5 sequential files | **45 files listed; source download blocked** | CC BY 4.0 landing page | Decoding/access backlog |
| [MCAD inner](https://data.mendeley.com/datasets/w9d6g35kcy/1), DOI `10.17632/w9d6g35kcy.1` | Same | inner pitting | **45 files listed; not downloaded** | CC BY 4.0 landing page | Backlog |
| [MCAD outer](https://data.mendeley.com/datasets/g2kzkwnkgw/1), DOI `10.17632/g2kzkwnkgw.1` | Same | outer pitting | **45 files listed; not downloaded** | CC BY 4.0 landing page | Backlog |
| [MCAD cage](https://data.mendeley.com/datasets/jvv7p4wfgv/1), DOI `10.17632/jvv7p4wfgv.1` | Same | cage fracture | **45 files listed; not downloaded** | CC BY 4.0 landing page | Backlog |
| [MCAD compound](https://data.mendeley.com/datasets/bbvhrygxjz/1), DOI `10.17632/bbvhrygxjz.1` | Same | inner+outer pitting compound | **45 files listed; not downloaded** | CC BY 4.0 landing page | Backlog |

**MCAD size:** official datasets catalogue reports 53,087,704,723 bytes across 225 individual `.bkc` files. The five states share one experiment collection: they are *not five independent laboratories*. Repetitions at different speed/load do not increase unique specimen count. The source paper does not establish enough separate specimens per class for an independent-bearing claim.

**Acquisition decision:** Continue examining other openly downloadable real microphone datasets for unique physical machine and bearing IDs. If exploring MCAD, first confirm access plus an independently reproducible `.bkc` decode on a small original sample, not on images/spectrograms, and never bypass a provider's access policy.
