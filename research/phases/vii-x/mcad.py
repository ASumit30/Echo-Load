"""Decode one pinned MCAD normal member only. No waveform redistribution."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
from xml.etree import ElementTree as ET

import numpy as np

URL = 'https://data.mendeley.com/public-api/zip/j99rf8rsrz/download/1'
NAME = 'nm1000r-0-32Khz.1.bkc'
SHA = '6035c174eb291d818a944dc02f551b18e7857b5a060fb9837f69d2e62ab93253'


def verify(raw):
    if len(raw) != 235945353 or hashlib.sha256(raw).hexdigest() != SHA:
        raise ValueError('Unverified MCAD file')


def obtain(cache):
    path = cache/NAME
    if not path.exists():
        import requests
        from remotezip import RemoteZip
        with requests.Session() as s:
            with s.get(URL, headers={'Range':'bytes=0-0'}, stream=True, timeout=60) as r:
                if r.status_code != 206:
                    raise ValueError('Range access unavailable')
                link = r.url
            with RemoteZip(link, session=s, timeout=180) as z:
                member, = [i for i in z.infolist() if Path(i.filename).name == NAME]
                if member.file_size != 235945353:
                    raise ValueError('Unexpected size')
                raw = z.read(member)
        verify(raw)
        cache.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
    return path


def decode(path):
    raw = path.read_bytes()
    verify(raw)
    # Part 0 follows the XML. Read the directory as a separate consistency check.
    start, length = struct.unpack_from('<QQ', raw, 44)
    if start != raw.index(b'</Storage>')+10 or raw[start:start+4] != b'M<+\x1a':
        raise ValueError('Unexpected directory')
    root = ET.fromstring(raw[raw.index(b'<?xml'):start])
    signals = [s for s in root.findall('./ClockSource/Table/Sequence')
               if s.findtext('General/IsPrimaryData') == 'True']
    units = [s.findtext('Interpretation/Unit/Part/Text') for s in signals]
    if units != ['V','Pa','Pa']:
        raise ValueError('Unexpected channel units')
    for i, s in enumerate(signals):
        if (s.get('Name') != f'Signal {i+1}' or s.get('DataType') != 'Single'
                or s.findtext('ChannelInformation/SamplingPeriod') != '7056000'
                or s.findtext('File') != '.Part0'
                or float(s.findtext('Interpretation/Scale')) != 1
                or float(s.findtext('Interpretation/Offset')) != 0):
            raise ValueError('Unexpected sample representation')
    fs = 231211008000 // 7056000
    header = struct.unpack_from('<23I',raw,start)
    n, block, channels = header[4],header[6],header[7]
    if (n,block,channels) != (600*fs,4096,3) or length != 92+n*channels*4:
        raise ValueError('Unexpected block layout')
    samples = np.frombuffer(raw, dtype='<f4', count=n*channels, offset=start+92)
    blocks = samples.reshape(-1,channels,block)
    records = []
    for i, unit in enumerate(units):
        x = blocks[:,i,:].reshape(-1)
        if not np.isfinite(x).all() or np.ptp(x) == 0:
            raise ValueError('Corrupt or flat signal')
        # A boundary discontinuity much larger than typical internal steps is suspicious.
        edges = np.abs(blocks[1:,i,0]-blocks[:-1,i,-1])
        step = np.mean(np.abs(np.diff(x)),dtype=np.float64)
        records.append(dict(signal=i+1, unit=unit, sha256_float32_le=hashlib.sha256(x).hexdigest(),
                            rms=float(np.sqrt(np.mean(np.square(x,dtype=np.float64)))),
                            peak=float(np.max(np.abs(x))), mean_step_ratio=float(edges.mean()/step)))
    return dict(source=URL, filename=NAME, sha256=SHA, bytes=len(raw), condition='normal',
                nominal_rpm=1000, load_percent=0, fs_hz=fs, samples_per_channel=n,
                seconds=n/fs, block_size=block, channels=records)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path)
    print(json.dumps(decode(obtain(p.parse_args().cache)), indent=2))
