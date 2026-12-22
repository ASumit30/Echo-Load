"""Extension of the VII-X block reader for the 45 preselected MCAD samples."""
import hashlib
import struct
from xml.etree import ElementTree as ET

import numpy as np


def decode(path, row):
    if path.name != row['filename'] or row['chunk'] != 1 or path.stat().st_size != row['bytes']:
        raise ValueError('Unselected file or incorrect size')
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=row['sha256']:
        raise ValueError('Checksum mismatch')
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
    if (n,block,channels) != (600*fs,4096,3) or length != 92+n*channels*4 or start+length>len(raw):
        raise ValueError('Unexpected block layout')
    if tuple(header[8::5])!=(0,2,4) or [s.get('Id') for s in signals]!=['0','2','4']:
        raise ValueError('Unexpected block order')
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
    return records
