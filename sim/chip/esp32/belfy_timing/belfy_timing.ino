#include "belfy_brain.h"
#include "belfy_check.h"
#include "esp_timer.h"

static volatile int sink;

static void say(const char *line)
{
    Serial.println(line);
}

static double microseconds_per_pass(int (*pick)(const float *, float *))
{
    float scores[BELFY_MOVES];
    int64_t start = esp_timer_get_time();
    for (int i = 0; i < 1000; i++)
        sink = sink + pick(belfy_probe_look(i % belfy_probe_count()), scores);
    return (esp_timer_get_time() - start) / 1000.0;
}

void setup()
{
    Serial.begin(115200);
    int bad = belfy_check_all(say);
    Serial.printf("float: %.1f us per pass\n", microseconds_per_pass(belfy_pick));
    Serial.printf("int8: %.1f us per pass\n", microseconds_per_pass(belfy_pick_int8));
    Serial.printf("cpu %lu MHz, free heap %lu bytes\n", (unsigned long)getCpuFrequencyMhz(), (unsigned long)ESP.getFreeHeap());
    if (bad == 0)
        Serial.println("ALL PASS");
    else
        Serial.printf("%d FAILED\n", bad);
}

void loop() {}
