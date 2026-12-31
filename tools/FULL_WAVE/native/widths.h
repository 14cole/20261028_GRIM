/* Instantiate one quadrature and attenuation case at both widths. */
#define BATCH FOUR
#define LANES 4
#define ISA "avx2,fma"
#define VSQRT _mm256_sqrt_pd
#define VMIN _mm256_min_pd
#define VFMA _mm256_fmadd_pd
#define SET1 _mm256_set1_pd
#include "batch.h"
#undef FOUR

#define BATCH EIGHT
#define LANES 8
#define ISA "avx512f,evex512,avx2,fma"
#define VSQRT _mm512_sqrt_pd
#define VMIN _mm512_min_pd
#define VFMA _mm512_fmadd_pd
#define SET1 _mm512_set1_pd
#include "batch.h"
#undef EIGHT
