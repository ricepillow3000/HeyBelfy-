#ifndef BELFY_CHECK_H
#define BELFY_CHECK_H

#ifdef __cplusplus
extern "C" {
#endif

int belfy_pick_int8(const float *obs, float *scores);
int belfy_check_all(void (*out)(const char *line));
int belfy_probe_count(void);
const float *belfy_probe_look(int i);

#ifdef __cplusplus
}
#endif

#endif
