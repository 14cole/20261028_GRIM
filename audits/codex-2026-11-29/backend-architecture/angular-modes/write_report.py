"""Write tables using complete field comparisons from summarize.py."""
from pathlib import Path
import json

root = Path(__file__).resolve().parent
rows={(s['case'], s['route']):s for s in json.loads((root/'results/summary.json').read_text())}
grids=['small_sector','small_full','large_sector','large_full','wide_sector','wide_full']
names={'small':'2 GHz, 384','large':'10 GHz, 1,152','wide':'15 GHz ×4 width, 1,536'}
routes=('off','auto','on','modal')
def case_name(case):
    tag,angles=case.split('_')
    return names[tag]+(', 181' if angles=='sector' else ', 360')

r=['# Checked incident-angle Fourier modes for a declared monostatic sweep','',
'GHOST can reconstruct the complete current at every requested incidence from a smaller set of modal current solutions. In a normal job its existing pivoted QR already solves a similar number on a full circle and often fewer on a half circle. The original equation and field projection still consume time per angle. These experiments support comparing or refining the existing angle-selection policy before introducing another solver mode.','',
'## Conditions','',
'The outline is an asymmetric lossy dielectric, relative permittivity 2.8−0.075i and relative permeability 1. Geometry coordinates are in metres. The 2 and 10 GHz fixtures share the same CAD outline and have 192 and 576 specified P1 panels, respectively. The 15 GHz fixture enlarges both coordinates fourfold and has 768 specified P1 panels. The first 576-panel attempt on this larger shape was refused by the current material-wavelength safety floor. Every completed run used the public 2-D monostatic driver, actual Dense operator, double-precision CPU LU, normal incident load and field projection, condition estimation and strict discrete quality gates. Both polarizations participated. These comparisons test the same discretization across methods. They do not establish convergence to the continuum solution.','',
'Each run started a fresh interpreter pinned to CPU 4 with a one-thread BLAS on an AMD EPYC 7763 Linux VM. Each normal comparison ran three times in rotated route order. Timing begins just before parsing the in-memory geometry and ends with the populated result. Interpreter launch, writing raw measurement artifacts, desktop rendering and exports are outside this interval. Other studies shared the machine on different pinned CPUs, so use the ranges in the JSON when interpreting percent-level time differences.','',
'## What changed inside the experiment','',
'At fixed frequency and polarization the dense discrete equation is A X = B. For an incident direction θ, GHOST normally assembles the physical load b(θ) and solves for its current, either directly or through existing QR compression. Our off-tree hook sampled the unmodified load builder on a uniform full circle, Fourier-transformed every row, retained contiguous modes −K…K, then solved A Xₘ = Bₘ with the usual DenseFactor. The current for each requested illumination was reconstructed as ∑ₘ Xₘ exp(i m θ), and passed to the normal matched far-field projection. Requested physical incident loads and their projection reuse remained intact. The two physical matrices are still assembled, factored and applied sequentially within the ordinary job.','',
'The proposal sampled 2 ceil(kR + 8 max(1,kR)^(1/3) + 16) + 1 directions, with R the maximum node radius measured from the fixture origin. The smallest symmetric cutoff leaving at most 2e−15 of the row-scaled Fourier-coefficient norm outside the retained band was used. This discrete Fourier transform and numerical cutoff provide no analytic bound on aliasing. The prototype formed each actual requested b, checked its reconstruction within 1e−12 relative 2-norm, explicitly multiplied the original full matrix by the reconstructed current, and checked relative equation residual ≤1e−8 plus both physical and equilibrated backward errors ≤1e−12 for each angle. Failed angles were recomputed directly and checked again. The delivered complex amplitudes at every angle were independently compared to a separate direct job.','',
'## Counts and timing','',
'Half circles include both endpoints, −90…90° at 1° increments (181 angles). Full circles are 0…359° (360 angles). Entries are median seconds over both polarizations; column counts are per polarization. In each table the direct and forced QR references use the shipping implementation with RHS compression set to off and on, respectively. Automatic uses the shipping per-batch choice.','',
'| Fixture, unknowns per polarization, angles | Direct / Auto / QR / Fourier solved columns | Direct stage | Auto stage | QR stage | Fourier stage |',
'|---|---:|---:|---:|---:|---:|']
for c in grids:
    if not all((c,route) in rows for route in routes): continue
    vals=[rows[c,route] for route in routes]
    count=' / '.join(str(v['solved_columns_per_pol'][0][0]) for v in vals)
    r.append('| '+case_name(c)+' | '+count+' | '+' | '.join(f"{v['median']['rhs_plus_sweep_s']:.3f}" for v in vals)+' |')
r+=['','Stage includes the actual requested load assemblies, basis training, LU RHS solves, reconstruction and all checks. Projection, A assembly, LU construction and metadata are included below in the whole job.','',
'| Fixture, unknowns per polarization, angles | Direct whole job | Auto whole job | QR whole job | Fourier whole job | Worst Fourier field difference / direct channel peak |',
'|---|---:|---:|---:|---:|---:|']
for c in grids:
    if not all((c,route) in rows for route in routes): continue
    vals=[rows[c,route] for route in routes]
    r.append('| '+case_name(c)+' | '+' | '.join(f"{v['median']['wall_s']:.3f}" for v in vals)+f" | {vals[-1]['max_field_over_peak']:.2e} |")
r+=['','| Fourier candidate | Training angles / solved modes per polarization | kR | Load sampling + Fourier transform | Modal LU solves and checks | Reconstruct currents | Independent physical-RHS and matrix checks | Extra retained modal arrays per active polarization |',
    '|---|---:|---:|---:|---:|---:|---:|---:|']
for c in grids:
    if (c,'modal') not in rows: continue
    v=rows[c,'modal']; m=v['median']; s=json.loads((root/f'results/{c}_modal_0.json').read_text())['channels'][0]
    r.append(f"| {case_name(c)} | {s['training_angles']} / {s['kept_columns']} | {v['kR']:.1f} | {m['training_rhs_s']+m['dft_and_selection_s']:.3f} | {m['modal_solve_s']:.3f} | {m['reconstruction_s']:.3f} | {m['checks_s']:.3f} | {s['retained_array_bytes']/2**20:.2f} MiB |")
r+=['','At 15 GHz the larger outline required 313 modes with the conservative coefficient-tail rule. Both sector and circle took longer than the current automatic choice, even though the 360-angle job reduced triangular-solve columns. The sector needed fewer exact physical right-hand sides than the number of modes. A separate per-angle truncation check tested whether a looser cutoff could save the sector: a centered band of 181 modes (|m|≤90) failed every sector RHS at the 1e−12 threshold, with a worst error of 21.36%. Even 281 modes failed every requested load (worst 2.08e−11). At 291 modes all loads passed (worst 3.12e−13); these alternative cutoffs were inspected on physical loads only. The three-rotation timing and current/field checks above used 313 modes. A future preflight should skip global modes when training and final ranks cannot justify their construction and verification costs.','',
'Stage medians and independently calculated component medians need not add exactly. Retained arrays count modal coefficients, solved currents and indices. They exclude construction, check and factor workspace and do not represent peak process RSS.','',
'## Failure control and applicability','',
'A deliberately underresolved nine-mode angular representation was tested on the 10 GHz full circle. Only the nine actual training directions passed. All 351 other requested directions per polarization failed the checks and were solved directly. Before fallback the largest relative RHS mismatch and equation residual were both 1.64. The final fields agreed within 3.03e−15 of the direct channel peak. The guarded job took 4.21 s, versus 3.40 s median for Direct. This is one control run; every pre-fallback physical-angle check is archived.','',
'At 10 GHz the full-circle modal and QR stages reached broadly similar times and ranks. QR learned a substantially smaller basis on the half-circle problem. At 2 GHz, modal costs and savings were measured in hundredths of a second while whole-job times overlapped. Global angular rank depends on electrical size and the expansion centre. A translated object can introduce a large known incident phase. The study used the given origin and did not correct for translation. A six-metre span has enclosing radius at least 3 m; at 15 GHz even that best possible centre gives kR at least 943. A plane wave typically needs orders through about kR, plus a tail, around such a circle. That is an angular bandwidth estimate, not a measurement of the effective operator rank of a particular shape. The Jacobi–Anger expansion gives the cylindrical harmonics of an incident plane wave. [NIST Digital Library of Mathematical Functions, §10.12](https://dlmf.nist.gov/10.12)','',
'The single-geometry family, Linux Dense CPU route, fixed mesh and one thread restrict what can be inferred. Compressed, meshes with coatings and disjoint regions, multi-threaded desktops, and Windows have not been measured here. Finite-precision modal residuals cannot be substituted for full per-angle matrix checks on the basis of this study.','',
'## Reproduce','',
'Use main commit 0ebf02758a37f65237cc5fbadea7dda5f31b1892 and a GHOST Python environment (measurements used NumPy 2.3.5 and SciPy 1.17.0). From this folder run the following commands.','',
'```sh','CPU=4 ./run.sh /path/to/checkout','CPU=4 ./wide.sh /path/to/checkout','CPU=4 ./cutoffs.sh /path/to/checkout','python summarize.py','python write_report.py','```','',
'The JSON files preserve individual process timings and rank decisions. Each NPZ contains the full per-angle public output for both polarizations; proposed modal cases also include per-angle pre-fallback physical, equilibrated and relative residuals, accepted flags and RHS differences. The aggregate compares complex amplitudes, as well as the maximum dB difference.']
(root/'REPORT.md').write_text('\n'.join(r)+'\n')
