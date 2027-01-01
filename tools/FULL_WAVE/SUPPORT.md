# Which problems should I run?

Read this table before a new class of target. The exterior is air.
All methods assume linear, local, time-harmonic, passive reciprocal
media. An unqualified "metal" is a perfect electric conductor (PEC).

**Checked** means the cited examples met the 3 dB limit on every
sample through 40 dB below the reference peak. **Mixed** means some
examples missed that limit or lacked an independent control. **Trial**
means the model is experimental. **Refused** means change the input
or use another formulation. The links give individual exceptions,
weaker looks and the commands or test code. These labels apply to
the examples. There is no per-look bound for an arbitrary new target.

| Shape or material | Status and method | Evidence, risks and reasons to stop |
|:---|:---|:---|
| Closed metal, including disconnected or nested shells | Checked on the reference bodies. Combined-field surface currents. | [Sphere, can, spindle and disk](results/FAMILY.md), [nested and separated spheres](results/CHALLENGE.md). Weak can and spindle samples exceed 3 dB. The algorithm removes shielded metal. |
| Metal solids that touch over a patch or penetrate one another | Mixed. Tested on box unions and fin contacts. Recover and remesh one exterior. | [Contacts and crossing fins](results/CHALLENGE.md) use finer, independently constructed exteriors. Give the parts resolvable area in common. Separate labels help identify the original solids. [Interleaved triangles](results/ORDERING.md) can also work for exact paired faces or planar patches with identical rims. On a [sealed assembly](results/EXTERIOR.md) survey missed a weak cross-polar sample by 3.11 dB without an alert. Standard agreed with the finer dense control to 0.072 dB. |
| Metal solids sharing only a line or point, self-intersections, gaps in an undeclared closed shell | Refused if no unique closed exterior can be recovered. | [Three examples](results/CHALLENGE.md). Model the bond, specify a real gap or explicitly mark a sheet. |
| Repeated noncircular sectors with meridian mirrors | Trial. Opt in to `dihedral` for a repeated, labeled surface. The usual surface methods remain available. | [Sector tests](results/LOBES.md) compare dense and angular currents. Both share the discretization. A failed geometry, current or matrix symmetry test stops this option. |
| Open metal and resistive sheets | Checked for selected sheets. Electric field equation with a surface current jump. | [Open can and plate](results/CHALLENGE.md), [flange](results/FLANGE.md). An open rim is allowed. Overlapping sheet area is ambiguous and refused. |
| Fins or sheets joined to solids, crossing sheets, multiple faces on a line | Checked on the circular flange, mixed for other junctions. Imprint cuts, remove buried faces and conserve flux at the seam. | [Bonded metal and loaded flange](results/FLANGE.md), [junction tests](checks/test_boundary.py). Contact means an ideal bond. A finite gap must be drawn. |
| Narrow gaps | Checked for pairs of spheres. Local sizing, motion limits and special near integrals. | [Four materials down to a 0.25 mm gap](results/GAPS.md). The search samples the surface. Inspect the measured clearance. A skin that intersects after remeshing is refused. |
| Deep open ducts, sharp edges and tips | Checked on the round duct and spindle, mixed for general profiles. Grade elements near features. | [Duct](results/MERIDIANS.md), [spindle](results/FAMILY.md), [sharp nose](results/LARGE_PEC.md), [cone and ogive](results/TIPS.md). At 2.4 GHz an ogive missed by 3.2145 dB with plain tip handling. Cavities and multiple reflections need separate convergence checks. |
| Aircraft, open or closed curved ducts in complex bodies | Mixed. The single-grid defaults failed every higher-frequency PRIME case against the published calculation. | [Austin aircraft](results/PRIME.md). Six of nine runs had no alert. The maximum error against computation reached 8.471 dB through the floor and 32.186 dB below it. [Two-grid audit](results/PRIME_AUDIT.md). At 7 GHz, 6 resin returns through the floor missed by over 3 dB on the finer grid. The pointwise check missed 5. Verify shape fidelity as well as solver resolution. |
| Thin closed fins and small details on large bodies | Mixed. Keep both faces, local rim grading and full interaction across the thickness. | [Two controls on the finned body](results/CURRENT.md), [edge sensitivity](results/EDGES.md), [held-out rim cases](results/RIMS.md). Weak returns can miss by more than 3 dB. A lost detail in the original CAD mesh cannot be recreated. |
| Uniform or partial impedance, including GHOST tables | Checked on selected skins. Independent electric and magnetic currents, with magnetic current ending at the PEC seam. | [Opaque and reactive cylinders](results/MERIDIANS.md), [coating comparison](results/COATING.md), [tables](checks/test_materials.py). Strong surface waves, low loss and nearly matched walls require refinement. Supply joined opaque skins. |
| Spatial or directional sheet or wall impedance | Mixed. Checked on disks and drums. The coarse polygonal flange missed 3 dB. Integrate a tangential tensor on each panel. | [Graded laws](results/DIRECTIONAL.md). The polygonal flange missed by 3.36 dB against a circular reference. Use circular smoothing only where physically intended. Singular finite laws, active resistance and incomplete grids are refused. |
| Any number of uniform isotropic dielectric and magnetic regions with complex ε and μ | Checked for selected spheres, cylinders and layers. Coupled transmission equations in each named region. | [Independent meridians](results/MERIDIANS.md) and [gaps](results/GAPS.md). Equal media cancel. High contrast costs resolution, weak contrast loses digits by subtraction. Memory and mesh limits apply. |
| Dielectrics and magnets close to air | Checked on spheres. Mixed for other pure transmission bodies. Subtract the leakage of a second problem with air throughout. | [Near-air surfaces and volumes](results/CONTRAST.md). Keep the same interface basis, including at junctions. Refuse compressed or mixed-precision factors for this correction. A near match of ε and μ can make backscatter especially sensitive. |
| Different materials touching each other or metal, including multiway edges | Checked on the divided shell. Mixed where only a mesh control exists. Share one labeled interface per contact. | [Divided shell](results/MERIDIANS.md), [two-material cylinder](results/PARTITION.md), [contact recovery](checks/test_contacts.py). Every material must close consistently around each edge. Conflicting occupants of a volume are refused. |
| Film at an interface, sheet inside a host, impedance under a physical layer | Checked on radial examples. Assign a host on each side and separate patches where hosts change. | [Embedded sheets](results/EMBEDDED.md), [wall and shell](results/WALL.md). A wrongly labeled host or a sheet coincident with a PEC wall is refused. Use a wall impedance for the latter. |
| Coatings in layers with partial coverage, terminations or changes in depth | Checked for selected caps and shells. Mixed for complex edge offsets. Resolve interfaces including side walls. | [Physical layers](results/MERIDIANS.md), [stack tests](checks/test_stacks.py), [long miters](results/MITER.md), [flat caps](results/BEVEL.md), [strong fin sensitivity](results/MESH_LAYER.md). The 2 mm rocket coating changed by over 10 dB between grids when the miter limit was relaxed. Choosing the bicone termination changed some looks by more than 13 dB. Inverted, folded or ambiguous automatic offsets are refused. Explicit interfaces can represent other edge shapes. |
| Uniform physical layers on one closed PEC body | Trial alternative. Give `prism_intervals` for a conforming interior coupled to outgoing surface currents. | [Periodic prisms](results/PLANE.md) and [sphere comparison](results/PRISM_API.md). Does not support partial, beveled or variable layers. Compare with the ordinary transmission solver, including phase. |
| Spatially varying or directional bulk materials | Trial. Checked on a family of transformed spheres. FFT volume integral equation on a Cartesian grid with electric and magnetic polarization. | [Variable tensor series](results/TENSORS.md), [partition convergence](results/PARTITION.md), [thin spatial bands](results/SUBCELL.md). Use tabulated profiles to avoid hiding a narrow layer between samples. The mapped spheres met the target at standard resolution. Coarse grids had errors over 6 dB despite small residuals. Use the surface formulation for uniform media. |
| Graded material against metal | Trial. Couple a dense conductor solve to the volume iteration. | [Sphere and pair controls](results/HYBRID.md). Thin regions, metal cells straddling a gap, incompatible resolutions or excessive coupling storage can stop the run. |
| Graded material with films, sheets or impedance walls | Trial. Coupled surface and volume currents with an explicit warning. | [Radial counterexamples](results/CELLS.md). Strongly reactive sheets and high contrast inside an embedded sheet model are refused. Low linear residuals occurred even in failed trials. |
| Nonpositive real ε or μ in a scalar solid or layer | Trial with loss, direct frequencies and a warning. | [Independent sphere controls](results/NEGATIVE.md). Near cancellation can defeat refinement. Refuse vanishing loss, extreme planar modes, sheets, impedance and prism coupling. |
| Active, nonreciprocal, nonlocal or angle-dependent constitutive laws, nonpositive real principal values on volume grids | Refused or outside the input model. | [Property checks](fullwave/materials.py), [tensor checks](fullwave/spatial.py), [volume limits](fullwave/volume.py). A scalar skin law cannot substitute for a general material layer. |
| Very low frequency, excessive electrical size or unresolved geometry | Refused when scale, meshing, conditioning or resource checks fail. | [Resonance sweep](results/PROBES.md), [large PEC](results/LARGE_PEC.md), [large impedance](results/LARGE_SKIN.md). The unscaled edge basis has a low-frequency limit. Survival of the resource check does not certify accuracy. |
| Many monostatic looks and frequencies, fixed-transmitter bistatic cuts | Checked against direct solutions on the same mesh. All four complex channels. | [Angle checks](results/ANGLES.md), [joint sweeps](results/SPECTRUM.md), [material bands](results/MATERIAL_SWEEPS.md), [two coarse mesh failures](results/BAND_DETAIL.md). Frequency interpolation is opt-in on closed PEC and eligible scalar surfaces. Check [material loss near poles](results/POLES.md). Solve suspected resonances directly. Repeat a fixed-transmitter job to change the transmitter. |

## Before accepting a result

1. Run the [plan](README.md#first-run). Review units, mesh changes,
   material sides, warnings, scratch allowance and available RAM.
2. Use `--verify` to obtain the finer fields and a signed change at
   **every** sample. [Review the two grids](README.md#review-every-sample)
   with `python -m fullwave.review output.grim --csv changes.csv`.
   Check the phase and report absolute leakage at mathematical zeros.
3. Use `--strict` for jobs that should emit no file when alerts remain.
   A warning-free pair of meshes can share a systematic error. An
   independent measurement, analytic series or different formulation
   remains the strongest test.
4. If a compatible independent field is available, add
   `--require-agreement control.grim` to enforce the two magnitude
   criteria at every frequency before publication. Check for matching
   geometry, phase origin and physical units first. The file format
   alone cannot establish independence.
