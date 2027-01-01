"""Find independent incident directions for a compact volume integral equation."""
from __future__ import annotations

import math

import numpy as np
from scipy.linalg import qr,solve_triangular
from scipy.sparse.linalg import LinearOperator

from .topology import check


def degree(radius,tol):
    """Taylor remainder on a real phase interval centered at zero."""
    tail = 1.
    for p in range(10):
        tail *= radius/(p+1.)
        if tail<tol*.005:
            return p


def plan(item,k,looks,budget,*,images=True):
    """Limit storage by the largest eligible batch and full, six-vector grid."""
    if item['volume_iteration']['first']!='gmres':
        return
    shape = item['shape']
    count = min(256,item.get('angular_plan',{}).get('estimated_looks',looks))
    radius = .5*k*item['cell_m']*np.linalg.norm(np.array(shape)-1)
    if count<8 or degree(radius,2.e-7) is None:
        return
    # No batch larger than the planned one can allocate a temporary
    # basis, including extra directions from an angular fallback.
    space = min(256*1024**2,budget//12,budget-item['estimated_bytes'])
    col = 96*math.prod(shape)
    matrix = 1024**2+32*count*(12*math.comb(12,3)+count)
    rank = min(48,count*3//4,(space-matrix-4*col)//(2*col))
    if rank<3:
        return
    reserve = matrix+col*(2*rank+4)
    # Retain both polarizations of A u only when this fits in the
    # same allowance. Do not reduce the number of independent waves.
    image_limit = min(rank,(space-reserve)//(2*col)) if images else 0
    if image_limit<3:
        image_limit = 0
    reserve += 2*col*image_limit
    item['estimated_bytes'] += reserve
    item['direction_basis'] = dict(rank_limit=int(rank),direction_limit=int(count),
                                   image_limit=int(image_limit),reserved_bytes=int(reserve),batches=[])


def plan_last(item,budget):
    """Reserve one GMRES input and its true, unpreconditioned product."""
    if item['volume_iteration']['first']!='gmres':
        return
    reserved = item.get('direction_basis',{}).get('reserved_bytes',0)
    extra = int(2*96*math.prod(item['shape']))
    if (reserved+extra<=min(256*1024**2,budget//12)
            and item['estimated_bytes']+extra<=budget):
        item['estimated_bytes'] += extra
        item['last_product'] = dict(bytes=extra,calls=0,checks=0,hits=0,tight=0)


class LastProduct:
    """Keep the last application of A within a single GMRES call.

    The iteration may mutate its work arrays, so retain both vectors
    by value. No product can pass between calls, retry attempts,
    equations, operators or grids.
    """
    def __init__(self,size,stats):
        self.before = np.empty(size,complex)
        self.after = np.empty(size,complex)
        self.active = self.valid = False
        self.stats = stats

    def begin(self,tight):
        self.stats['calls'] += 1
        self.stats['tight'] += int(tight)
        self.active,self.valid = True,False

    def record(self,x,y):
        if self.active:
            np.copyto(self.before,x.reshape(-1))
            np.copyto(self.after,y.reshape(-1))
            self.valid = True

    def take(self,u):
        self.active = False
        if self.valid:
            self.valid = False
            self.stats['checks'] += 1
            if np.array_equal(u,self.before):
                self.stats['hits'] += 1
                return self.after


def tighten_after(info):
    """Tightening is useful only if many combined starts need repair."""
    batches = info['direction_basis']['batches']
    rank = sum(b['rank'] for b in batches)
    return rank>0 and sum(b['solves'] for b in batches)>=rank


class ImageMismatch(ArithmeticError):
    """Discard the sweep if the empirical roundoff check ever fails."""


def _margin(chi,conv,rank):
    """Roundoff allowance per unit of weighted current norm.

    Bound the material and convolution operators by their largest
    entries and block sizes. FFT padding and extraction have norm one.
    The multiplier for roundoff is empirical, checked during the solve.
    """
    peak = max(np.max(abs(part)) for part in conv.spectrum)
    field = conv.components*peak
    if conv.mean_update is not None:
        field += len(chi)*np.linalg.norm(conv.mean_update)
    bound = 1.+3.*np.max(abs(chi))*field
    steps = 16.+rank+math.log2(math.prod(conv.shape))
    return float(256*np.finfo(float).eps*steps*bound)


def _coefficients(r,pol,magnetic,p):
    """One column per direction, containing both polarizations.

    The spatial monomials, powers of jk and inverse factorials do
    not affect exact column dependencies. Scale the distinct entries
    of each symmetric tensor power of r to give it unit norm.
    """
    q = pol
    if magnetic:
        q = np.concatenate((q,np.cross(q,r[:,None])),axis=2)
    q = q.reshape(len(r),-1)
    powers = r[:,None,:]**np.arange(p+1)[None,:,None]
    basis = []
    for n in range(p+1):
        for i in range(n+1):
            for j in range(n-i+1):
                h = n-i-j
                weight = math.sqrt(math.comb(n,i)*math.comb(n-i,j))
                basis.append(weight*powers[:,i,0]*powers[:,j,1]*powers[:,h,2])
    a = q[:,:,None]*np.stack(basis,axis=1)[:,None,:]
    return a.reshape(len(r),-1).T


class Directions:
    """Use solved polarizations only for initial guesses at this frequency."""
    def __init__(self,order,mix,size,stats,*,source=None):
        self.order = order
        self.inverse = np.argsort(order)
        self.mix = mix
        self.rank = stats['rank']
        self.stats = stats
        self.values = (np.empty((2,self.rank,size),complex)
                       if source is None else source.values)
        self.images = None
        self.offer = None
        if source is not None and source.images is not None:
            self.images,self.norms,self.margin = source.images,source.norms,source.margin

    def prepare_images(self,chi,conv,limit):
        if self.rank and self.rank<=limit:
            self.margin = _margin(chi,conv,self.rank)
            if not 0.<self.margin<1.:
                return
            self.images = np.empty_like(self.values)
            self.norms = np.empty((2,self.rank))
        if self.images is not None:
            self.seen = [0,0]
            self.stats.update(eligible=0,direct_checks=0,roundoff_ratio=0.,
                              image_bytes=int(self.images.nbytes))

    def destination(self,i,j):
        if self.images is not None and i<self.rank:
            return self.images[j,i]

    def test(self,i,j,a,seed,rhs,norm,tol):
        """Use linear combinations only for this batch's own guesses."""
        offer,self.offer = self.offer,None
        if self.images is None or offer is not seed:
            return first_product(a,seed,rhs,norm,tol,save=self.destination(i,j))
        c = self.mix[:,i-self.rank]
        image = c@self.images[j]
        margin = self.margin*float(abs(c)@self.norms[j])
        scale = max(norm,1.e-100)
        estimate = (float(np.linalg.norm(image-rhs))+margin)/scale
        eligible = estimate<.95*tol
        if eligible:
            self.stats['eligible'] += 1
            self.seen[j] += 1
            if (self.seen[j]-1)%16:
                return None,estimate
        # Check the first and every sixteenth eligible prediction per
        # polarization and every candidate too close to the tolerance.
        full = a.matvec(seed)
        gap = float(np.linalg.norm(full-image))
        self.stats['direct_checks'] += 1
        ratio = gap/max(margin,1.e-100)
        self.stats['roundoff_ratio'] = max(self.stats['roundoff_ratio'],ratio)
        if not ratio<=1.:
            raise ImageMismatch("The direct FFT exceeded the residual roundoff allowance")
        operator,error = first_product(a,seed,rhs,norm,tol,image=full)
        if eligible and operator is not None:
            raise ImageMismatch("A predicted residual failed its direct FFT check")
        return operator,error

    @staticmethod
    def phase(r,k,d,center):
        return np.exp(1j*k*(r@center))*np.prod(np.sinc(k*d*r/(2*np.pi)),axis=1)

    @classmethod
    def select(cls,points,magnetic,k,d,r,pol,tol,info,cancel):
        limits = info['direction_basis']
        if not 8<=len(r)<=limits['direction_limit']:
            return
        lo,hi = points.min(axis=0),points.max(axis=0)
        p = degree(.5*k*np.linalg.norm(hi-lo),tol)
        if p is None:
            return
        check(cancel)
        design = _coefficients(r,pol,magnetic,p)
        tri,index = qr(design,pivoting=True,mode='r',check_finite=False,overwrite_a=True)
        check(cancel)
        diag = abs(np.diag(tri))
        rank = int(np.count_nonzero(diag>diag[0]*1.e-12))
        if rank==0 or rank>limits['rank_limit'] or 4*rank>3*len(r):
            return
        mix = solve_triangular(tri[:rank,:rank],tri[:rank,rank:],check_finite=False)
        s = r[index]
        # Restore the true translation and Cartesian cell average.
        center = (lo+hi)*.5
        phase = cls.phase(s,k,d,center)
        if np.min(abs(phase))<.1:
            return
        mix = mix*(phase[None,rank:]/phase[:rank,None])
        gain = float(np.sum(abs(mix),axis=0).max())
        if not gain<=16.:
            return
        stats = dict(degree=p,looks=len(s),rank=rank,gain=gain,installed=0,
                     rejected=0,solves=0,cold_retries=0)
        limits['batches'].append(stats)
        size = len(points)*(6 if magnetic else 3)
        batch = cls(index,np.asfortranarray(mix),size,stats)
        # The one anchor kept by this grid need not retain the cell
        # coordinates or anything that refers back to the convolution.
        batch.pivots = r[index[:rank]],pol[index[:rank]]
        batch.center = center
        batch.magnetic = magnetic
        batch.k,batch.d = k,d
        return batch

    def reuse(self,r,pol,limits,cancel):
        """Represent additional directions at this frequency and on this grid."""
        if not 0<len(r)<=limits['direction_limit']:
            return
        check(cancel)
        a,b = self.pivots
        p = self.stats['degree']
        pivots = _coefficients(a,b,self.magnetic,p)
        target = _coefficients(r,pol,self.magnetic,p)
        q,u = qr(pivots,mode='economic',check_finite=False)
        check(cancel)
        mix = solve_triangular(u,q.T@target,check_finite=False)
        if not np.max(np.linalg.norm(pivots@mix-target,axis=0))<=1.e-10:
            return
        phase = self.phase(r,self.k,self.d,self.center)
        old = self.phase(a,self.k,self.d,self.center)
        if np.min(abs(phase))<.1:
            return
        mix = mix*(phase[None,:]/old[:,None])
        gain = float(np.sum(abs(mix),axis=0).max())
        if not gain<=16.:
            return
        stats = dict(degree=p,looks=len(r),rank=0,reused=self.rank,gain=gain,
                     installed=0,rejected=0,solves=0,cold_retries=0)
        limits['batches'].append(stats)
        return type(self)(np.arange(len(r)),np.asfortranarray(mix),None,stats,source=self)

    def guess(self,i,j,norm):
        self.offer = None
        if i<self.rank:
            return
        x = self.mix[:,i-self.rank]@self.values[j]
        if not 0.<np.linalg.norm(x)<=4.*norm:
            self.stats['rejected'] += 1
            return
        self.stats['installed'] += 1
        if self.images is not None:
            self.offer = x
        return x

    def save(self,i,j,u):
        if i<self.rank:
            self.values[j,i] = u
            if self.images is not None:
                self.norms[j,i] = np.linalg.norm(u)


def partition(direct,r,pol,limit,cancel):
    """Spread each bounded batch over the full angular extent."""
    if len(r)<=limit:
        return direct(r,pol)
    groups = (len(r)+limit-1)//limit
    result = np.empty((len(r),4),complex)
    iterations,err = 0,0.
    for i in range(groups):
        check(cancel)
        part = slice(i,None,groups)
        result[part],steps,residual = direct(r[part],pol[part])
        iterations,err = max(steps,iterations),max(residual,err)
    return result,iterations,err


def first_product(a,seed,rhs,rhs_norm,tol,*,image=None,save=None):
    """Check the actual equation once before entering GMRES.

    If necessary give GMRES the product it will need for the initial
    residual. Match the entire vector. Never reuse a product for a
    changed iterate or for a different direction.
    """
    if image is None:
        image = a.matvec(seed)
    error = float(np.linalg.norm(image-rhs)/max(rhs_norm,1.e-100))
    if np.isfinite(error) and error<=tol:
        if save is not None:
            save[:] = image
        return None,error
    def product(x):
        nonlocal image
        if image is not None:
            saved,image = image,None
            if np.array_equal(x,seed):
                return saved
        return a.matvec(x)
    return LinearOperator(a.shape,matvec=product,dtype=complex),error
