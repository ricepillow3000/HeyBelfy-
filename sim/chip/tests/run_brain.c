#include <stdio.h>

#include "belfy_brain.h"

int main(int argc, char **argv)
{
    float obs[BELFY_INPUTS], scores[BELFY_MOVES];
    FILE *f = argc > 1 ? fopen(argv[1], "rb") : NULL;
    if (!f) {
        fprintf(stderr, "usage: run_brain looks.bin (float32, %d numbers per look)\n", BELFY_INPUTS);
        return 1;
    }
    while (fread(obs, sizeof obs, 1, f) == 1) {
        int k, move = belfy_pick(obs, scores);
        printf("%d", move);
        for (k = 0; k < BELFY_MOVES; k++)
            printf(" %.9g", scores[k]);
        printf("\n");
    }
    fclose(f);
    return 0;
}
