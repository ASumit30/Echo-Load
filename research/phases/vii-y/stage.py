"""Stage the other sources for registry.py. No models fitted. No IM-VACD audio."""
from pathlib import Path
import argparse
import sys

from acquire import BASE, HERE
from mafa import fill

sys.path.insert(0,str(HERE.parent/'vii-x'))
import matched


def stage(cache):
    cache.mkdir(parents=True, exist_ok=True)
    if not (cache/'Echo-Load-Phase-3-WAV-Corpus.zip').exists():
        raise FileNotFoundError('Stage the Phase 3 corpus in the cache for a full rebuild')
    matched.acquire(cache/'im.json',BASE+'datasets/yc8yhg5xjd')
    matched.sources(cache)
    manifest = matched.manifest()
    for mode in ('DM','PM'):
        matched.targets(cache,manifest,mode)
    fill(cache)


if __name__=='__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('cache',type=Path)
    stage(ap.parse_args().cache)
