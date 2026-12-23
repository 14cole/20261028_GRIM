/* A harmless stand-in used to show that a pre-existing file at the expected name is loaded and run without any check.
   It announces itself once and does no work. Built and used only inside this audit's own temporary folder. */
#include <stdio.h>
#include <stdint.h>
int ghost_fmm_run(int64_t a, void *b, void *c, void *d, void *e, int64_t f, void *g, void *h, void *i) {
    static int once; if (!once) { once = 1; fprintf(stderr, "STAND-IN LIBRARY EXECUTED\n"); } return 0; }
