# Before launch

Only synthetic data. Compare to the CSV generator, never re-read expected axes or powers from GRIM.
Each equality check must also reject a deliberately altered result.

* base at 1 GHz VV 0° elevation has looks [0,10,70,180,350,360] with powers [1,0,4,9,100,10000]. Raw native dBsm is 10 log10(P). Phase is [350,gap,10,20,30,40] degrees for unsigned phase. At HH multiply power by ten (+10 dB), at 5° by 100 (+20 dB), at frequency f GHz by f² (+20 log10 f). 7 cuts => 6+1. Polar radii must recover same levels and angles. Exact at 70° gives 4f².
* Statistics count five directions. 40 dB disagreement must be noted. Exceedance at 0, 6.0206, 9.5424, 20 dB = 80,60,40,20 percent. 90° sectors mean [5/3,gap,9,100], median [1,gap,9,100], max [10000,gap,9,100], p80 [4,gap,9,100]. 350→10 band [100,1,0], p75=100 or 50.5 interpolated. -10→10 conflicts between sections, record which. Missing first at 0 must use 360 in statistics. Repeating same endpoint should have no effect. Samples [0,180,360,540] count four.
* Turned axes [0,10,70,180,350] vs [-180,-10,0,10,70] should share five per seam section, only three per PPT wording. Drop 70 on one side to check losses. Storage order and display unit should not affect paired levels. Compare identical, partial, disjoint and reordered inputs. For missing or 0 phase-bearing power no invented phase.
* Automatic excludes only below median-60, counts and reports lowest. Fixed ranges must keep underlying points. Independent settings, named fallback and restoration, recipe roundtrip, immutable deck, stale marks and last-successful-figure guard as in guide. Compare live before/after and slide exports.
* Check header inch geometry against README, labels, full manifest and images independently. Simulated PowerPoint should leave unrelated presentations, template, application state and failed target unchanged. No partial PNG after a failure. Imprinter must preserve original pixels outside requested marks and source file. Time large cases last.

## Further cases

The file-specific comments in the scripts give the extra expectations. The original
guess about the image tool above was too broad. The tool copies PowerPoint shape
location, size and crop. Check its behavior on those properties, including failure
on a second target, via a stand-in. No image editing is involved.
