#if defined(D_NEXYS_A7)
   #include <bsp_printf.h>
   #include <bsp_mem_map.h>
   #include <bsp_version.h>
#else
   PRE_COMPILED_MSG("no platform was defined")
#endif
#include <psp_api.h>
#include <math.h>
#include <stdlib.h>
#include <stdint.h>

#define DEGREE 10
#define NUM_TRIALS 1000
#define MIN_COEF 100.0f
#define MAX_COEF 100.0f
#define MIN_EVAL 10.0f
#define MAX_EVAL 10.0f

float horner_float(const float* coeffs, int n, float x) {
    float result = 0.0f;
    for (int i = 0; i < n; ++i) {
        result = result * x + coeffs[i];
    }
    return result;
}

static uint32_t prng_state = 0;

void seed_prng(uint32_t s) {
    prng_state = s ? s : 0xDEADBEEF;
}

static uint32_t xorshift32(void) {
    uint32_t x = prng_state;
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    prng_state = x;
    return x;
}

static float bits_to_float(uint32_t b) {
    union { uint32_t u; float f; } v;
    v.u = b;
    return v.f;
}

static float negate_float(float x) {
    union { uint32_t u; float f; } v;
    v.f = x;
    v.u ^= 0x80000000u; // flip sign bit
    return v.f;
}

float rand_float(float min, float max) {
    uint32_t r = xorshift32();
    uint32_t mant = r >> 9;           // keep top 23 bits for mantissa
    uint32_t bits = (127u << 23) | mant; // exponent = 127 to get 1.xxx range
    float one_based = bits_to_float(bits);          // 1.xxx in [1.0,2.0)
    float minus_one = bits_to_float(0xBF800000u);   // -1.0f constructed from bits
    float f = one_based + minus_one;                // yields [0.0,1.0) via addition
    float range = max + negate_float(min);          // compute max + (-min) via sign flip
    return min + f * range;                         // additions and mul only
}

int main() {
    uartInit();
    seed_prng(1);

    float last_result = 0.0f;

    for (int trial = 0; trial < NUM_TRIALS; ++trial) {
        float coeffs[DEGREE + 1];
        for (int i = 0; i <= DEGREE; ++i) {
            coeffs[i] = rand_float(negate_float(MIN_COEF), MAX_COEF);
        }
        float eval_point = rand_float(negate_float(MIN_EVAL), MAX_EVAL);
        float result_float = horner_float(coeffs, DEGREE + 1, eval_point);
        last_result = result_float;
        // Optionally accumulate error or other metrics if needed
    }
    printfNexys("Last float result: %.6f\n", last_result);
    return 0;
}