#include <math.h>
#include <stdint.h>
#include <stdio.h>
#if defined(D_NEXYS_A7)
   #include <bsp_printf.h>
   #include <bsp_mem_map.h>
   #include <bsp_version.h>
#else
   PRE_COMPILED_MSG("no platform was defined")
#endif
#include <psp_api.h>


typedef union {
    float f;
    uint32_t i;
} float_uint_union;

// Global counter for mismatches in test_fp_op2_s_hex
static int fp_op2_mismatch_counter = 0;

// Enum for floating-point operations
typedef enum {
    // Two-operand operations
    FADD_S,     // rs1 + rs2
    FSUB_S,     // rs1 - rs2
    FMUL_S,     // rs1 * rs2
    FDIV_S,     // rs1 / rs2
    FSQRT_S,    // sqrt(rs1)
    FMIN_S,     // min(rs1, rs2)
    FMAX_S,     // max(rs1, rs2)
    
    // Three-operand fused operations
    FMADD_S,    // rs1 * rs2 + rs3
    FMSUB_S,    // rs1 * rs2 - rs3
    FNMSUB_S,   // -(rs1 * rs2) + rs3
    FNMADD_S    // -(rs1 * rs2) - rs3
} riscv_fp_op_t;

static inline float fsqrt_hw(float x) {
    float result;
    asm volatile ("fsqrt.s %0, %1" : "=f"(result) : "f"(x));
    return result;
}

static inline float fadd_hw(float x, float y) {
    float result;
    asm volatile ("fadd.s %0, %1, %2" : "=f"(result) : "f"(x), "f"(y));
    return result;
}

static inline float fsub_hw(float x, float y) {
    float result;
    asm volatile ("fsub.s %0, %1, %2" : "=f"(result) : "f"(x), "f"(y));
    return result;
}

static inline float fmul_hw(float x, float y) {
    float result;
    asm volatile ("fmul.s %0, %1, %2" : "=f"(result) : "f"(x), "f"(y));
    return result;
}

static inline float fdiv_hw(float x, float y) {
    float result;
    asm volatile ("fdiv.s %0, %1, %2" : "=f"(result) : "f"(x), "f"(y));
    return result;
}

// Generic version for 2-operand floating-point operations
int test_fp_op2_s_hex(int testnum, riscv_fp_op_t op, uint32_t expected_hex, 
                      uint32_t val1_hex, uint32_t val2_hex, int expected_flags) {
    
    float_uint_union u1, u2, result;
    u1.i = val1_hex;
    u2.i = val2_hex;
    
    // Perform operation based on enum value
    switch(op) {
        case FADD_S:
            result.f = fadd_hw(u1.f, u2.f);
            break;
        case FSUB_S:
            result.f = fsub_hw(u1.f, u2.f);
            break;
        case FMUL_S:
            result.f = fmul_hw(u1.f, u2.f);
            break;
        case FDIV_S:
            result.f = fdiv_hw(u1.f, u2.f);
            break;
        case FSQRT_S:
            result.f = fsqrt_hw(u1.f);
            break;
        case FMIN_S:
            result.f = fminf(u1.f, u2.f);
            break;
        case FMAX_S:
            result.f = fmaxf(u1.f, u2.f);
            break;
        default:
            return 0;
    }
    
    if (result.i != expected_hex) {
        fp_op2_mismatch_counter++;
        printfNexys("Mismatch %d: Test %d, Op %d, Expected 0x%08X, Got 0x%08X\n", 
                   fp_op2_mismatch_counter, testnum, op, expected_hex, result.i);
        return 0;
    }
    
    return 1;
}

// Generic version for 3-operand floating-point operations (fused multiply-add family)
int test_fp_op3_s_hex(int testnum, riscv_fp_op_t op, uint32_t expected_hex, 
                      uint32_t val1_hex, uint32_t val2_hex, uint32_t val3_hex, int expected_flags) {
    
    float_uint_union u1, u2, u3, result;
    u1.i = val1_hex;
    u2.i = val2_hex;
    u3.i = val3_hex;
    
    // Perform operation based on enum value
    switch(op) {
        case FMADD_S:
            // rs1 * rs2 + rs3
            result.f = fmaf(u1.f, u2.f, u3.f);
            break;
        case FMSUB_S:
            // rs1 * rs2 - rs3
            result.f = fmaf(u1.f, u2.f, -u3.f);
            break;
        case FNMSUB_S:
            // -(rs1 * rs2) + rs3
            result.f = fmaf(-u1.f, u2.f, u3.f);
            break;
        case FNMADD_S:
            // -(rs1 * rs2) - rs3
            result.f = fmaf(-u1.f, u2.f, -u3.f);
            break;
        default:
            return 0;
    }
    
    if (result.i != expected_hex) {
        return 0;
    }
    
    return 1;
}


int main() {
    // Auto-generated test calls from CSV files
return 0;
}