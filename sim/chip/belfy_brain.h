#ifndef BELFY_BRAIN_H
#define BELFY_BRAIN_H

#include "belfy_weights.h"

#ifdef __cplusplus
extern "C" {
#endif

int belfy_pick(const float obs[BELFY_INPUTS], float scores[BELFY_MOVES]);

#ifdef __cplusplus
}
#endif

#endif
