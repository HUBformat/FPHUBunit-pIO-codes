/*
Licensed under the MIT License given below.
Copyright 2023 Daniel Lidstrom
Permission is hereby granted, free of charge, to any person obtaining a copy of
this software and associated documentation files (the “Software”), to deal in
the Software without restriction, including without limitation the rights to
use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of
the Software, and to permit persons to whom the Software is furnished to do so,
subject to the following conditions:
The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.
THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS
FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR
COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER
IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN
CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
*/

#include "neural.h"
#include <stdlib.h>
#include <math.h>
#include <string.h>

// forward-declare negate_float so sigmoid can call it without implicit declaration
static float negate_float(float x);

static float sigmoid(float f) { return 1.0f / (1.0f + expf(negate_float(f))); }
static float sigmoid_prim(float f) { return f * (1.0f + negate_float(f)); }

// helper to negate a float by flipping the sign bit so callers can use fadd.s with a negated value
static float negate_float(float x) { union { uint32_t u; float f; } v; v.f = x; v.u ^= 0x80000000u; return v.f; }

// helper to build a float from bit pattern
static float bits_to_float(uint32_t b) { union { uint32_t u; float f; } v; v.u = b; return v.f; }

Network* network_init(
    Network* network,
    uint32_t n_inputs,
    uint32_t n_hidden,
    uint32_t n_outputs,
    RandFcn rand) {
    network->n_inputs = n_inputs;
    network->n_hidden = n_hidden;
    network->n_outputs = n_outputs;

    // zero buffers
    size_t wh_size = sizeof(network->weights_hidden);
    size_t bh_size = sizeof(network->biases_hidden);
    size_t wo_size = sizeof(network->weights_output);
    size_t bo_size = sizeof(network->biases_output);
    size_t h_size = sizeof(network->hidden);
    size_t o_size = sizeof(network->output);
    memset(network->weights_hidden, 0, wh_size);
    memset(network->biases_hidden, 0, bh_size);
    memset(network->weights_output, 0, wo_size);
    memset(network->biases_output, 0, bo_size);
    memset(network->hidden, 0, h_size);
    memset(network->output, 0, o_size);

    // prepare negated 0.5 as a bit-constructed float to ensure addition uses fadd.s
    float neg_half = bits_to_float(0xBF000000u); // -0.5f

    // initialize weights within the active ranges
    for (size_t i = 0; i < (size_t)n_inputs * n_hidden && i < (MAX_INPUTS*MAX_HIDDEN); i++) {
        float rv = rand();
        float sum;
        __asm__ volatile ("fadd.s %0, %1, %2" : "=f"(sum) : "f"(rv), "f"(neg_half));
        network->weights_hidden[i] = sum;
    }

    for (size_t i = 0; i < (size_t)n_hidden * n_outputs && i < (MAX_HIDDEN*MAX_OUTPUTS); i++) {
        float rv = rand();
        float sum;
        __asm__ volatile ("fadd.s %0, %1, %2" : "=f"(sum) : "f"(rv), "f"(neg_half));
        network->weights_output[i] = sum;
    }

    return network;
}

void network_free(Network* network) {
    // no-op: static buffers
    (void)network;
}

void network_predict(Network* network, float* input) {
    for (uint32_t c = 0; c < network->n_hidden; c++) {
        float sum = 0.0f;
        for (uint32_t r = 0; r < network->n_inputs; r++) {
            sum += input[r] * network->weights_hidden[r * network->n_hidden + c];
        }

        network->hidden[c] = sigmoid(sum + network->biases_hidden[c]);
    }

    for (uint32_t c = 0; c < network->n_outputs; c++) {
        float sum = 0.0f;
        for (uint32_t r = 0; r < network->n_hidden; r++) {
            sum += network->hidden[r] * network->weights_output[r * network->n_outputs + c];
        }

        network->output[c] = sigmoid(sum + network->biases_output[c]);
    }
}

/* trainer */

Trainer* trainer_init(Trainer* trainer, Network* network) {
    // no dynamic allocation; zero the grads for safety
    (void)network;
    memset(trainer->grad_hidden, 0, sizeof(trainer->grad_hidden));
    memset(trainer->grad_output, 0, sizeof(trainer->grad_output));
    return trainer;
}

void trainer_train(Trainer* trainer, Network* network, float* input, float* y, float lr) {
    network_predict(network, input);
    for (uint32_t c = 0; c < network->n_outputs; c++) {
        float diff = network->output[c] + negate_float(y[c]);
        trainer->grad_output[c] = diff * sigmoid_prim(network->output[c]);
    }

    for (uint32_t r = 0; r < network->n_hidden; r++) {
        float sum = 0.0f;
        for (uint32_t c = 0; c < network->n_outputs; c++) {
            sum += trainer->grad_output[c] * network->weights_output[r * network->n_outputs + c];
        }

        trainer->grad_hidden[r] = sum * sigmoid_prim(network->hidden[r]);
    }

    for (size_t r = 0; r < network->n_hidden; r++) {
        for (size_t c = 0; c < network->n_outputs; c++) {
            float delta = lr * trainer->grad_output[c] * network->hidden[r];
            network->weights_output[r * network->n_outputs + c] = network->weights_output[r * network->n_outputs + c] + negate_float(delta);
        }
    }

    for (size_t r = 0; r < network->n_inputs; r++) {
        for (size_t c = 0; c < network->n_hidden; c++) {
            float delta = lr * trainer->grad_hidden[c] * input[r];
            network->weights_hidden[r * network->n_hidden + c] = network->weights_hidden[r * network->n_hidden + c] + negate_float(delta);
        }
    }

    for (size_t c = 0; c < network->n_outputs; c++) {
        float delta = lr * trainer->grad_output[c];
        network->biases_output[c] = network->biases_output[c] + negate_float(delta);
    }

    for (size_t c = 0; c < network->n_hidden; c++) {
        float delta = lr * trainer->grad_hidden[c];
        network->biases_hidden[c] = network->biases_hidden[c] + negate_float(delta);
    }
}

void trainer_free(Trainer* trainer) {
    // no-op
    (void)trainer;
}
