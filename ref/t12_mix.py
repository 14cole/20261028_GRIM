"""Use Guide material template. Equal parts, Wiener parallel."""
from pathlib import Path
for name,cols in [('host','3.2,-0.15,1,0'),('filler','7.2,-0.75,3,-0.4'),('expected','5.2,-0.45,2,-0.2')]:
    Path(f'cases/t12_{name}.csv').write_text('frequency_hz,eps_real,eps_imag,mu_real,mu_imag\n'+''.join(f'{f*10**9},{cols}\n' for f in (8,10,12)))
