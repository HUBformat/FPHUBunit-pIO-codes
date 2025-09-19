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

#if !defined(NEURAL_H)
#define NEURAL_H

#include <stdint.h>

// Fixed maximum sizes to avoid dynamic allocation on bare-metal
#define MAX_INPUTS 4
#define MAX_HIDDEN 16
#define MAX_OUTPUTS 16

typedef struct Network {
    float weights_hidden[MAX_INPUTS * MAX_HIDDEN];
    float biases_hidden[MAX_HIDDEN];
    float weights_output[MAX_HIDDEN * MAX_OUTPUTS];
    float biases_output[MAX_OUTPUTS];
    float hidden[MAX_HIDDEN];
    float output[MAX_OUTPUTS];
    uint32_t n_inputs;
    uint32_t n_hidden;
    uint32_t n_outputs;
} Network;

typedef float (*RandFcn)();
Network* network_init(
    Network* network,
    uint32_t n_inputs,
    uint32_t n_hidden,
    uint32_t n_outputs,
    RandFcn rand);
void network_free(Network* network);
void network_predict(Network* network, float* input);

typedef struct Trainer {
    float grad_hidden[MAX_HIDDEN];
    float grad_output[MAX_OUTPUTS];
} Trainer;

Trainer* trainer_init(Trainer* trainer, Network* network);
void trainer_train(Trainer* trainer, Network* network, float* input, float* output, float lr);
void trainer_free(Trainer* trainer);

#endif
