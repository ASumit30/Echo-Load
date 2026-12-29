# Echo-Load VII-Z

[Results and limitations](REPORT.md) · [Frozen protocol](PREREGISTRATION.md) · [Per-recording predictions](results.json). Research only.

The experiment uses the Phase VII-Y registry and unchanged sibling files from VII-S and VII-W/Online. From this directory, on Python 3.12.16:

```bash
python -m pip install -r requirements.txt
export PYTHONPATH=../vii-y
export OPENBLAS_NUM_THREADS=1
python -m unittest -v
```

Five tests use synthetic inputs. One verifies the MCAD normal reference if its original file is available, otherwise it is skipped. The real-data test expects the command to run from the repository root, where `private-vii-z` is located, or the cache can be linked there. The reported six tests all passed with the cache present.

From the repository root, download the 127 selected recordings into `private-vii-z` and run:

```bash
export OPENBLAS_NUM_THREADS=1
python research/phases/vii-z/download.py
python research/phases/vii-z/experiment.py private-vii-z --out replay-vii-z.json
cmp research/phases/vii-z/results.json replay-vii-z.json
```

The downloader completed in the measured execution, downloading approximately 6.4 GB. The FSTF ZIP is verified against its pinned SHA-256. Every selected source recording is individually checked against the registry, including downloaded Ottawa MAT files and MCAD archive members. The extractor checks the frozen code and registry checksums before running. Upstream services may return errors. The program does not substitute data when retrieval or checksums fail.

For the reference signal test, run from the repository root with:

```bash
PYTHONPATH=research/phases/vii-y python -m unittest discover -s research/phases/vii-z -v
```

The test imports the Phase VII-Y decoder. The repository includes it and the channel reference hashes. The real-data path requires the downloader cache. A full replay with all selected originals reproduced [results.json](results.json) byte-for-byte in the same environment. CPU, numerical libraries or upstream availability may affect another run. The dataset files have their own licences. Do not upload downloaded recordings to GitHub.

The models are multiclass SVM research baselines and supplied-RPM candidates. The original ELAAF anomaly detector is a different task. Phase VII-Z did not modify ELAAF.
