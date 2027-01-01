/* Repeat experiments with a different pitch for the unblocked
   Green operator. The standard wave library uses a common pitch. */
#include "../native/spectrum.c"

API int fw_spectrum_strip(int cells,int stride,int components,
                          const complex_pair *s,complex_pair *z){
    return apply_strip(cells,stride,components,s,z);
}
