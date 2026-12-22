#include <math.h>
#include <stdio.h>

#include "belfy_brain.h"
#include "belfy_check.h"
#include "belfy_probe.h"

#define TOLERANCE 1e-4f

static int check(const char *name, int (*pick)(const float *, float *), const int *moves, const float *scores, void (*out)(const char *line))
{
    char line[96];
    int i, k, bad = 0;
    for (i = 0; i < PROBE_LOOKS; i++) {
        float got[BELFY_MOVES], worst = 0.0f;
        int move = pick(probe_obs[i], got), ok = move == moves[i];
        for (k = 0; k < BELFY_MOVES; k++) {
            float gap = fabsf(got[k] - scores[i * BELFY_MOVES + k]);
            if (!(gap <= TOLERANCE))
                ok = 0;
            if (gap > worst)
                worst = gap;
        }
        snprintf(line, sizeof line, "%s look %d %s (move %d, pc move %d, worst score gap %.1e)", name, i, ok ? "PASS" : "FAIL", move, moves[i], (double)worst);
        out(line);
        bad += !ok;
    }
    return bad;
}

int belfy_check_all(void (*out)(const char *line))
{
    return check("float", belfy_pick, probe_float_move, &probe_float_scores[0][0], out)
         + check("int8", belfy_pick_int8, probe_int8_move, &probe_int8_scores[0][0], out);
}

int belfy_probe_count(void)
{
    return PROBE_LOOKS;
}

const float *belfy_probe_look(int i)
{
    return probe_obs[i];
}
