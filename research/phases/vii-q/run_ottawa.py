#!/usr/bin/env python3
"""Echo-Load Phase VII-Q: Ottawa independent-bearing acoustic-only benchmark.

Dataset: UORED-VAFCLS (Sehri & Dumond), DOI 10.17632/y2px5tg92h.5,
CC BY 4.0. Only the 60 raw MATLAB recordings are accessed; derived image
archives and all non-acoustic measurement channels are excluded.

Training/test split is by physical bearing ID (1..20), with ALL three
recordings from a held-out bearing excluded from the training set.
Measured results are exploratory: do not claim new-motor generalization.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import io
import json
import re
from collections import Counter
from pathlib import Path

import numpy as np
import scipy.io as sio
import scipy.signal as ss
from scipy.fft import dct
from scipy.spatial.distance import cdist
from sklearn.dummy import DummyClassifier
from sklearn.metrics import accuracy_score, balanced_accuracy_score, confusion_matrix, f1_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

VERSION = 5
SOURCE = 'https://data.mendeley.com/public-api/zip/y2px5tg92h/download/5'
METADATA = 'https://data.mendeley.com/public-api/datasets/y2px5tg92h'
DOI = '10.17632/y2px5tg92h.5'
FS = 42_000
N = FS * 2
ORDERS = np.array([.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5, 6, 7, 8, 9, 10, 12, 14, 16, 20, 24, 28])
FFT_EDGES = np.geomspace(20, 12000, 29)
ENV_EDGES = np.geomspace(4, 600, 19)
MODELS = ('rms', 'fft', 'envelope', 'cepstral', 'hybrid_no_rpm', 'hybrid', 'hybrid_bank')
FAMILIES = {'H': 'healthy', 'I': 'inner', 'O': 'outer', 'B': 'ball', 'C': 'cage'}
CLASSES = ['healthy', 'inner', 'outer', 'ball', 'cage']
SENSOR_COLUMN = 1  # microphone, zero-indexed; NOT vibration or machine operating metadata


def source_metadata():
    import requests
    s = requests.Session()
    s.headers.update({'User-Agent': 'Mozilla/5.0', 'Referer': 'https://data.mendeley.com/'})
    res = s.get(METADATA, timeout=35)
    res.raise_for_status()
    meta = res.json()
    if meta.get('version') != VERSION or meta.get('doi', {}).get('id') != DOI:
        raise ValueError('Unexpected source metadata version; results must be pinned to version 5')
    files = {f['filename']: f for f in meta['files'] if f['filename'].endswith('.mat')}
    if len(files) != 60:
        raise ValueError(f'Expected 60 original .mat records, found {len(files)}')
    return s, files


def physical_identity(filename):
    """Return family, physical bearing ID, condition/stage from official filenames."""
    m = re.fullmatch(r'([HIBOC])_(\d+)_(\d)\.mat', filename)
    if not m:
        raise ValueError(f'Unexpected file name: {filename}')
    family, number, stage = m.groups()
    number, stage = int(number), int(stage)
    expected_family = 'I' if number <= 5 else 'O' if number <= 10 else 'B' if number <= 15 else 'C'
    if not (1 <= number <= 20 and 0 <= stage <= 2):
        raise ValueError('Out-of-range specimen or stage')
    if (stage == 0 and family != 'H') or (stage > 0 and family != expected_family):
        raise ValueError(f'Inconsistent fault family and physical bearing ID: {filename}')
    return family, number, stage


def load_recordings(zipfile_object, expected_files):
    recordings = []
    for entry in zipfile_object.infolist():
        if not entry.filename.endswith('.mat'):
            continue
        name = entry.filename.rsplit('/', 1)[-1]
        if name not in expected_files:
            raise ValueError('Unverified MATLAB archive entry: ' + name)
        family, bearing_id, stage = physical_identity(name)
        raw = zipfile_object.read(entry.filename)
        sha = hashlib.sha256(raw).hexdigest()
        expected_sha = expected_files[name]['content_details']['sha256_hash']
        if sha != expected_sha:
            raise ValueError(f'SHA-256 mismatch for {name}: {sha} != {expected_sha}')
        mat = sio.loadmat(io.BytesIO(raw), squeeze_me=True)
        x = mat.get(name[:-4])
        if x is None or x.shape != (420000, 5):
            raise ValueError(f'Unexpected channel layout: {name} {getattr(x, "shape", None)}')
        if not np.isfinite(x[:, SENSOR_COLUMN]).all():
            raise ValueError(f'Invalid microphone samples in {name}')
        samples = np.asarray(x[:, SENSOR_COLUMN], dtype=np.float64).copy()
        recordings.append({
            'name': name, 'bearing_id': bearing_id, 'family': family, 'stage': stage,
            'audio': samples, 'sha256': sha, 'metadata_rpm': float(x[0, 2]),
            'metadata_load': float(x[0, 3]),
        })
    if len(recordings) != 60:
        raise ValueError(f'Expected exactly 60 .mat recordings; found {len(recordings)}')
    ids = Counter(r['bearing_id'] for r in recordings)
    if len(ids) != 20 or any(count != 3 for count in ids.values()):
        raise ValueError(f'Physical specimen grouping invalid: {ids}')
    for i in range(1, 21):
        stages = sorted(r['stage'] for r in recordings if r['bearing_id'] == i)
        if stages != [0, 1, 2]:
            raise ValueError(f'Bearing {i} does not have all three stages: {stages}')
    if len({r['name'] for r in recordings}) != 60:
        raise ValueError('Duplicate file names')
    return recordings


def logbands(freqs, power, edges):
    p = np.maximum(power, 1e-20)
    return np.array([
        np.log10(np.mean(p[(freqs >= low) & (freqs < high)]) + 1e-20)
        if np.any((freqs >= low) & (freqs < high)) else -20.
        for low, high in zip(edges[:-1], edges[1:])
    ])


def orderstats(freqs, power, shaft_frequency):
    out = []
    for order in ORDERS:
        target = order * shaft_frequency
        width = max(.9, .06 * target)
        keep = np.abs(freqs - target) <= width
        out.append(np.log10(np.max(power[keep]) + 1e-20) if np.any(keep) else -20.)
    return np.asarray(out)


def clip_features(audio):
    if len(audio) != N:
        raise ValueError(f'Expected {N} mono microphone samples, got {len(audio)}')
    x = np.asarray(audio, dtype=np.float64)
    x = x - np.mean(x)
    rms = np.sqrt(np.mean(x*x) + 1e-20)
    xn = x / max(rms, 1e-10)
    crest = np.max(np.abs(xn))
    kurt = np.mean(xn**4)
    freq, ps = ss.welch(xn, fs=FS, nperseg=8192, noverlap=4096)
    fft = logbands(freq, ps, FFT_EDGES)
    sos = ss.butter(4, [700, 7000], fs=FS, btype='bandpass', output='sos')
    filtered = ss.sosfiltfilt(sos, xn)
    env = np.abs(ss.hilbert(filtered))
    env -= np.mean(env)
    fe, pe = ss.welch(env, fs=FS, nperseg=65536, noverlap=32768)
    envelope = logbands(fe, pe, ENV_EDGES)
    # Fixed 1800 RPM nominal shaft rate; not inferred from test labels or x[:,2:4].
    order = orderstats(fe, pe, 30)
    bank = np.sort(np.vstack([
        orderstats(fe, pe, 30 * factor) for factor in np.linspace(1/1.08, 1/.92, 9)
    ]), axis=0)[-2:].mean(axis=0)
    stats = np.array([np.log10(rms + 1e-20), np.log10(crest + 1e-20), np.log10(kurt + 1e-20)])
    # DCT of log-frequency FFT bands (cepstral proxy, NOT canonical MFCC).
    cepstral = dct(fft, type=2, norm='ortho')[1:14]
    features = {
        'rms': stats[:1], 'fft': fft, 'envelope': envelope, 'cepstral': cepstral,
        'hybrid_no_rpm': np.r_[fft, envelope],
        'hybrid': np.r_[fft, envelope, order],
        'hybrid_bank': np.r_[fft, envelope, bank],
    }
    if not all(np.isfinite(value).all() for value in features.values()):
        raise ValueError('Nonfinite feature representation')
    return features


def featurize(records):
    for row in records:
        audio = row['audio']
        windows = [clip_features(audio[i*N:(i+1)*N]) for i in range(5)]
        row['feat_10s'] = {
            model: np.mean(np.stack([win[model] for win in windows]), axis=0)
            for model in MODELS
        }
        row['feat_2s'] = windows[0]
        # Raw samples are not needed after extraction; avoid retaining full audio in RAM.
        del row['audio']


def split_for_bearing(records, held_out_id):
    train = [r for r in records if r['bearing_id'] != held_out_id]
    test = [r for r in records if r['bearing_id'] == held_out_id]
    if set(r['bearing_id'] for r in train) & set(r['bearing_id'] for r in test):
        raise AssertionError('Physical bearing leaked across train and test')
    if not test or not train:
        raise ValueError('Empty fold')
    return train, test


def evaluate(records, subset, window):
    if subset not in ('all', 'loadmatched') or window not in ('feat_2s', 'feat_10s'):
        raise ValueError('Unsupported protocol')
    # Ball specimens 11–15 have load=0 in faulty recordings while other
    # families have load=400. Exclude their healthy AND faulty recordings.
    eligible = [r for r in records if subset == 'all' or r['bearing_id'] not in {11,12,13,14,15}]
    classes = CLASSES if subset == 'all' else ['healthy', 'inner', 'outer', 'cage']
    ids = sorted({r['bearing_id'] for r in eligible})
    output = {'data': subset, 'features': window, 'classes': classes,
              'n_specimens': len(ids), 'results': {}, 'predictions': {}}
    for model in ['majority', *MODELS]:
        truth, pred, details = [], [], []
        for held_id in ids:
            train, test = split_for_bearing(eligible, held_id)
            labels = [FAMILIES[r['family']] for r in train]
            if model == 'majority':
                clf = DummyClassifier(strategy='most_frequent')
                clf.fit(np.ones((len(train), 1)), labels)
                guesses = clf.predict(np.ones((len(test), 1)))
            else:
                clf = make_pipeline(StandardScaler(), SVC(C=2, gamma='scale', class_weight='balanced'))
                clf.fit(np.stack([r[window][model] for r in train]), labels)
                guesses = clf.predict(np.stack([r[window][model] for r in test]))
            for r, guess in zip(test, guesses):
                actual = FAMILIES[r['family']]
                truth.append(actual); pred.append(str(guess))
                details.append({'file': r['name'], 'id': r['bearing_id'],
                                'stage': r['stage'], 'truth': actual, 'pred': str(guess)})
        output['results'][model] = {
            'n': len(truth), 'correct': sum(a == b for a,b in zip(truth,pred)),
            'acc': float(accuracy_score(truth,pred)),
            'macro_f1': float(f1_score(truth,pred,labels=classes,average='macro',zero_division=0)),
            'balanced_accuracy': float(balanced_accuracy_score(truth,pred)),
            'healthy_false_alarms': sum(a=='healthy' and b!='healthy' for a,b in zip(truth,pred)),
            'healthy_total': sum(a=='healthy' for a in truth),
            'confusion': confusion_matrix(truth,pred,labels=classes).tolist(),
        }
        output['predictions'][model] = details
    return output



def unknown_family_trials(records):
    """Exploratory training-only heuristic, NOT calibrated open-set detection.

    One entire fault family's physical bearing IDs are excluded from training;
    a Euclidean-distance rejection threshold is selected using cross-fitted,
    held-out WHOLE known-bearing groups. This is only an approximate 95th
    percentile rule, not a formal conformal guarantee.
    """
    measurements = {}
    details = []
    for method in ('fft', 'hybrid_no_rpm', 'hybrid'):
        results = {}
        for unknown_family in ('I', 'O', 'B', 'C'):
            unknown_ids = {r['bearing_id'] for r in records
                           if r['family'] == unknown_family and r['stage'] > 0}
            known = [r for r in records if r['bearing_id'] not in unknown_ids]
            unseen = [r for r in records if r['bearing_id'] in unknown_ids]
            cv_distances = []
            for held_id in sorted({r['bearing_id'] for r in known}):
                tr, val = split_for_bearing(known, held_id)
                scaler = StandardScaler().fit(np.stack([r['feat_10s'][method] for r in tr]))
                ref = scaler.transform(np.stack([r['feat_10s'][method] for r in tr]))
                query = scaler.transform(np.stack([r['feat_10s'][method] for r in val]))
                cv_distances.extend(np.min(cdist(query, ref), axis=1).tolist())
            cutoff = float(np.quantile(cv_distances, .95))
            scaler = StandardScaler().fit(np.stack([r['feat_10s'][method] for r in known]))
            ref = scaler.transform(np.stack([r['feat_10s'][method] for r in known]))
            query = scaler.transform(np.stack([r['feat_10s'][method] for r in unseen]))
            distances = np.min(cdist(query, ref), axis=1)
            hits = sum(float(distance) > cutoff for r, distance in zip(unseen, distances)
                       if r['stage'] > 0)
            healthy_false_rejects = sum(float(distance) > cutoff for r, distance in zip(unseen, distances)
                                        if r['stage'] == 0)
            for r, distance in zip(unseen, distances):
                details.append({'method': method, 'withheld_family': unknown_family,
                                'file': r['name'], 'bearing_id': r['bearing_id'],
                                'stage': r['stage'], 'distance': float(distance),
                                'threshold': cutoff, 'rejected_as_unknown': float(distance) > cutoff})
            results[unknown_family] = {
                'unknown_detected': hits, 'unknown_total': 10,
                'healthy_rejected': healthy_false_rejects, 'healthy_total': 5,
                'threshold': cutoff, 'training_specimens': len(set(r['bearing_id'] for r in known)),
                'calibration_records': len(cv_distances),
            }
        measurements[method] = results
    return measurements, details


def run(records, output_dir):
    output_dir.mkdir(parents=True,exist_ok=True)
    featurize(records)
    results = {}
    for subset in ('all','loadmatched'):
        for window in ('feat_2s','feat_10s'):
            key = f'{subset}_{window}'
            results[key] = evaluate(records,subset,window)
            block = results[key]
            print(key, '; '.join(f'{model}: {score["correct"]}/{score["n"]} macro-F1={score["macro_f1"]:.4f}'
                                for model,score in block['results'].items()))
    with (output_dir/'results.json').open('w',encoding='utf8') as f:
        json.dump(results,f,indent=2)
    with (output_dir/'predictions.csv').open('w',newline='',encoding='utf8') as f:
        writer = csv.DictWriter(f,fieldnames=['protocol','method','file','id','stage','truth','pred'])
        writer.writeheader()
        for key,block in results.items():
            for model,rows in block['predictions'].items():
                writer.writerows({'protocol': key, 'method': model, **r} for r in rows)
    with (output_dir/'verified_sources.csv').open('w',newline='',encoding='utf8') as f:
        writer=csv.DictWriter(f,fieldnames=['name','bearing_id','family','stage','sha256','metadata_rpm','metadata_load'])
        writer.writeheader()
        for r in records:
            writer.writerow({k:r[k] for k in writer.fieldnames})
    unknown, unknown_predictions = unknown_family_trials(records)
    with (output_dir/'unknown_family_trials.json').open('w',encoding='utf8') as f:
        json.dump(unknown,f,indent=2)
    with (output_dir/'unknown_predictions.csv').open('w',newline='',encoding='utf8') as f:
        writer = csv.DictWriter(f,fieldnames=['method','withheld_family','file','bearing_id',
                                               'stage','distance','threshold','rejected_as_unknown'])
        writer.writeheader()
        writer.writerows(unknown_predictions)
    print('Unknown-family holdout:', {m: sum(v['unknown_detected'] for v in row.values())
                                           for m,row in unknown.items()}, '/ 40')
    with (output_dir/'protocol.json').open('w',encoding='utf8') as f:
        json.dump({'dataset_doi': DOI, 'dataset_version': VERSION, 'fs': FS,
                   'mic_col_index_zero_based': SENSOR_COLUMN, 'group': 'physical_bearing_id',
                   'classes': CLASSES, 'source_recordings': len(records),
                   'feature_windows': ['first_2s','mean_of_five_nonoverlapping_2s'],
                   'nominal_rpm_order_feature': 1800,
                   'uses_rpm_or_load_metadata_as_features': False,
                   'model': 'StandardScaler + SVC(C=2,gamma=scale,class_weight=balanced)',
                   'scoring_unit': 'original source recording, not audio subwindow'},f,indent=2)
    return results


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive',type=Path,help='Optional official full ZIP already downloaded')
    parser.add_argument('--output',type=Path,default=Path('out'))
    args=parser.parse_args()
    sess,source_files=source_metadata()
    if args.archive:
        from zipfile import ZipFile
        if not args.archive.is_file():parser.error('Archive not found')
        with ZipFile(args.archive) as z:
            rows=load_recordings(z,source_files)
    else:
        from remotezip import RemoteZip
        # HTTP range requests fetch only the 60 raw .mat entries, not the
        # huge processed spectrogram ZIPs in the same composite archive.
        with RemoteZip(SOURCE,session=sess) as z:
            rows=load_recordings(z,source_files)
    print('SHA-256 verified',len(rows),'original MATLAB recordings')
    run(rows,args.output)

if __name__=='__main__':
    main()
