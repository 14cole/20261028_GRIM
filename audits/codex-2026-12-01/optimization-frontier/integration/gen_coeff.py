from pathlib import Path
from fractions import Fraction
from math import factorial
a = [Fraction(1, factorial(m)**2) for m in range(18)]
h = Fraction(0)
b = []
for m,c in enumerate(a):
    if m:
        h += Fraction(1,m)
    b.append(c*h)
body = '/* Generated Taylor coefficients. */\n'
for name, values in [('A', a), ('B', b)]:
    body += 'static const double '+name+'[18] = {\n' + ',\n'.join(float(v).hex() for v in values) + '};\n'
Path(__file__).with_name('coeff.h').write_text(body)
