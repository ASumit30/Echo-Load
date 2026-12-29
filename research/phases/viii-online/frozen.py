"""Load exact, integrity-checked VII-K audit files from its existing Git archive."""
import hashlib
import importlib.util
import sys
from pathlib import Path
from types import ModuleType
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
ARCHIVE=HERE.parent.parent/"archives/Echo-Load-Phase-VII-K.zip"
ARCHIVE_SHA="13204215005836fd1ad6dad4f8576b89bee09017d4e59094bf5a1a41825ffc2a"
BENCH_SHA="aa8bc0f28c8c8967350149cb42bab5f4d7b335bd6885cc5c2868fe23a1388470"
CAL_SHA="af26028b595dbefd8f42d114227aa31d709216cf8fcafa97a493135194764ebd"

def digest(data):
    return hashlib.sha256(data).hexdigest()

def archived(path):
    if digest(ARCHIVE.read_bytes())!=ARCHIVE_SHA:
        raise ValueError("Frozen archive checksum mismatch")
    with ZipFile(ARCHIVE) as z:
        return z.read("phase-vii-k/"+path)

def load_bench():
    code=archived("frozen/bench.py")
    if digest(code)!=BENCH_SHA:
        raise ValueError("Frozen bench checksum mismatch")
    mod=ModuleType("echo_frozen_bench")
    exec(compile(code,"frozen/bench.py","exec"),mod.__dict__)
    return mod

def load_calibration():
    path=HERE.parent/"vii-k/calibration.py"
    if digest(path.read_bytes())!=CAL_SHA:
        raise ValueError("Frozen calibration checksum mismatch")
    spec=importlib.util.spec_from_file_location("echo_calibration",path)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod
