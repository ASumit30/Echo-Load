"""Research-only calibration functions. No model fitting on calibration or test labels."""
import math
import numpy as np


def vector(x):
    a=np.asarray(x,dtype=float)
    if a.ndim!=1 or not len(a) or not np.isfinite(a).all():
        raise ValueError('expected nonempty finite score vector')
    return a


def frozen(ref,x):
    r=np.sort(vector(ref)); x=vector(x)
    return -np.log((1+len(r)-np.searchsorted(r,x))/(len(r)+1))


def robust_log(ref,x):
    """Robust location/scale of log(1+distance); no upper bound."""
    r=vector(ref);x=vector(x)
    if np.any(r<0) or np.any(x<0): raise ValueError('negative distance')
    r=np.log1p(r); med=np.median(r)
    scale=max(1.4826*np.median(abs(r-med)),0.05)
    return (np.log1p(x)-med)/scale


def extended_rank(ref,x):
    """Retain frozen scores below ceiling; extend above reference maximum."""
    r=np.sort(vector(ref));x=vector(x)
    scale=max(1.4826*np.median(abs(r-np.median(r))),0.01)
    return frozen(r,x)+np.maximum(x-r[-1],0)/scale


def conformal_cutoff(cal,alpha):
    """Nonrandomized split-conformal upper threshold; assumes exchangeability."""
    c=np.sort(vector(cal));
    if not 0<alpha<1: raise ValueError('alpha must be in (0,1)')
    k=math.ceil((len(c)+1)*(1-alpha)-1e-12)
    return float(c[k-1]) if k<=len(c) else math.inf


def p_values(cal,x):
    c=np.sort(vector(cal));x=vector(x)
    return (1+len(c)-np.searchsorted(c,x,side='left'))/(len(c)+1)
