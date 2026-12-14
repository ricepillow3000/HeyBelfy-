#define BELFY_BRAIN_C
#include <math.h>

#include "belfy_brain.h"

int belfy_pick(const float obs[BELFY_INPUTS], float scores[BELFY_MOVES])
{
    float buf[2][BELFY_WIDEST];
    const float *x = obs;
    int l, i, j, best = 0, w = 0, b = 0;
    for (l = 0; l < BELFY_LAYERS; l++) {
        int n = belfy_sizes[l], m = belfy_sizes[l + 1];
        float *y = l == BELFY_LAYERS - 1 ? scores : buf[l & 1];
        for (i = 0; i < m; i++) {
            float sum = 0.0f;
            for (j = 0; j < n; j++)
                sum += belfy_w[w + i * n + j] * x[j];
#ifdef BELFY_INT8
            sum *= belfy_scale[b + i];
#endif
            sum += belfy_b[b + i];
            y[i] = l == BELFY_LAYERS - 1 ? sum : tanhf(sum);
        }
        w += n * m;
        b += m;
        x = y;
    }
    for (i = 1; i < BELFY_MOVES; i++)
        if (scores[i] > scores[best])
            best = i;
    return best;
}
