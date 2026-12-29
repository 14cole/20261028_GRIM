"""Second Mie evaluation with fractional-order Bessel functions at high precision."""
import csv,mpmath as mp
from mie_ref import mie
def evaluate(freq,nterms,precision):
 with mp.workdps(precision):
  k=2*mp.pi*mp.mpf(freq)/mp.mpf('.299792458')
  x=k/20
  def value(n):
   s=mp.sqrt(mp.pi*x/2)
   a=s*mp.besselj(n+mp.mpf('.5'),x)
   return a,a-1j*s*mp.bessely(n+mp.mpf('.5'),x)
  a,b=value(0);ans=0
  for n in range(1,nterms+1):
   p,h=value(n)
   ans+=(-1)**n*(2*n+1)*((a-n*p/x)/(b-n*h/x)-p/h)
   a,b=p,h
  return 1j*ans/(2*k)
def run():
 with open('mie_tail.csv') as f:freq=[r['GHz'] for r in csv.DictReader(f)]
 with open('mie_precision.csv','w') as f,mp.workdps(70):
  w=csv.writer(f);w.writerow('GHz fine_dBsm ref35_at40_to55_at70_m difference_from_scipy_m scipy_minus_fine_dB'.split())
  for text in freq:
   a,b=evaluate(text,35,40),evaluate(text,55,70);c=mie(.05,float(text))
   w.writerow([text,float(10*mp.log10(4*mp.pi*abs(b)**2)),float(abs(b-a)),float(abs(c-b)),float(20*mp.log10(abs(c/b)))])
if __name__=='__main__':run()
