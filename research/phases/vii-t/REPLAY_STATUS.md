# Phase VII-T — Independent replay status

Research-session experiments ran successfully against checksum-verified FSTF (24 recordings) and Ottawa (45 recordings), and the frozen Phase VII-S reference results reproduced.

**10/10 offline regression tests passed** for the final local runner.

A separate subprocess fetched the exact committed GitHub runner and attempted a full rerun, but upstream dataset availability prevented completion:

1. First replay: official Ottawa whole-archive endpoint returned `502 Bad Gateway` while the remote ZIP reader attempted an HTTP byte-range fetch. The newer runner narrowly handles its `remotezip.RemoteIOError` form, retrying via the official redirect.
2. Second replay: FSTF official whole-archive URL responded **HTTP 200 containing a JSON `code: 502` error payload**, not the pinned 75 MB ZIP. The frozen loader's SHA-256 check correctly rejected the response. This is an **upstream data-delivery failure**, and the complete independent rerun remains **unverified**.

No checksum or validation requirement was disabled to make the replay pass. Downloaded raw recordings are not bundled or redistributed.

Measured per-record development results were obtained in the original isolated research session and committed separately to `research/phases/vii-t/results_measured.json`. The exact committed runner and original source checks must be rerun when Mendeley's API works again.