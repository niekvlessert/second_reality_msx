/*
 * ZX0 v2.2 optimal compressor helper.
 * Original algorithm copyright (c) 2021 Einar Saukas.
 * BSD 3-Clause licensed. This amalgamated command-line helper is used by
 * FTM2KSP/NSF2KSP only during package creation; the KSP decoder is unchanged.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

#define INITIAL_OFFSET 1
#define FALSE 0
#define TRUE 1
#define MAX_OFFSET_ZX0 32640

typedef struct block_t {
    struct block_t *chain;
    struct block_t *ghost_chain;
    int bits;
    int index;
    int offset;
    int references;
} BLOCK;

#define QTY_BLOCKS 10000
static BLOCK *ghost_root = NULL;
static BLOCK *dead_array = NULL;
static int dead_array_size = 0;

static BLOCK *allocate_block(int bits, int index, int offset, BLOCK *chain) {
    BLOCK *ptr;
    if (ghost_root) {
        ptr = ghost_root;
        ghost_root = ptr->ghost_chain;
        if (ptr->chain && !--ptr->chain->references) {
            ptr->chain->ghost_chain = ghost_root;
            ghost_root = ptr->chain;
        }
    } else {
        if (!dead_array_size) {
            dead_array = (BLOCK *)malloc(QTY_BLOCKS * sizeof(BLOCK));
            if (!dead_array) { fprintf(stderr, "ZX0: insufficient memory\n"); exit(1); }
            dead_array_size = QTY_BLOCKS;
        }
        ptr = &dead_array[--dead_array_size];
    }
    ptr->bits = bits;
    ptr->index = index;
    ptr->offset = offset;
    if (chain) chain->references++;
    ptr->chain = chain;
    ptr->references = 0;
    return ptr;
}

static void assign_block(BLOCK **ptr, BLOCK *chain) {
    chain->references++;
    if (*ptr && !--(*ptr)->references) {
        (*ptr)->ghost_chain = ghost_root;
        ghost_root = *ptr;
    }
    *ptr = chain;
}

static int offset_ceiling(int index, int offset_limit) {
    return index > offset_limit ? offset_limit : index < INITIAL_OFFSET ? INITIAL_OFFSET : index;
}

static int elias_gamma_bits(int value) {
    int bits = 1;
    while (value >>= 1) bits += 2;
    return bits;
}

static BLOCK *optimize(const unsigned char *input_data, int input_size, int skip, int offset_limit) {
    BLOCK **last_literal;
    BLOCK **last_match;
    BLOCK **optimal;
    int *match_length;
    int *best_length;
    int best_length_size, bits, index, offset, length, bits2;
    int max_offset = offset_ceiling(input_size - 1, offset_limit);

    last_literal = (BLOCK **)calloc((size_t)max_offset + 1, sizeof(BLOCK *));
    last_match = (BLOCK **)calloc((size_t)max_offset + 1, sizeof(BLOCK *));
    optimal = (BLOCK **)calloc((size_t)input_size, sizeof(BLOCK *));
    match_length = (int *)calloc((size_t)max_offset + 1, sizeof(int));
    best_length = (int *)malloc((size_t)input_size * sizeof(int));
    if (!last_literal || !last_match || !optimal || !match_length || !best_length) {
        fprintf(stderr, "ZX0: insufficient memory\n"); exit(1);
    }
    if (input_size > 2) best_length[2] = 2;
    assign_block(&last_match[INITIAL_OFFSET], allocate_block(-1, skip - 1, INITIAL_OFFSET, NULL));

    for (index = skip; index < input_size; index++) {
        best_length_size = 2;
        max_offset = offset_ceiling(index, offset_limit);
        for (offset = 1; offset <= max_offset; offset++) {
            if (index != skip && index >= offset && input_data[index] == input_data[index - offset]) {
                if (last_literal[offset]) {
                    length = index - last_literal[offset]->index;
                    bits = last_literal[offset]->bits + 1 + elias_gamma_bits(length);
                    assign_block(&last_match[offset], allocate_block(bits, index, offset, last_literal[offset]));
                    if (!optimal[index] || optimal[index]->bits > bits) assign_block(&optimal[index], last_match[offset]);
                }
                if (++match_length[offset] > 1) {
                    if (best_length_size < match_length[offset]) {
                        bits = optimal[index - best_length[best_length_size]]->bits + elias_gamma_bits(best_length[best_length_size] - 1);
                        do {
                            best_length_size++;
                            bits2 = optimal[index - best_length_size]->bits + elias_gamma_bits(best_length_size - 1);
                            if (bits2 <= bits) {
                                best_length[best_length_size] = best_length_size;
                                bits = bits2;
                            } else {
                                best_length[best_length_size] = best_length[best_length_size - 1];
                            }
                        } while (best_length_size < match_length[offset]);
                    }
                    length = best_length[match_length[offset]];
                    bits = optimal[index - length]->bits + 8 + elias_gamma_bits((offset - 1) / 128 + 1) + elias_gamma_bits(length - 1);
                    if (!last_match[offset] || last_match[offset]->index != index || last_match[offset]->bits > bits) {
                        assign_block(&last_match[offset], allocate_block(bits, index, offset, optimal[index - length]));
                        if (!optimal[index] || optimal[index]->bits > bits) assign_block(&optimal[index], last_match[offset]);
                    }
                }
            } else {
                match_length[offset] = 0;
                if (last_match[offset]) {
                    length = index - last_match[offset]->index;
                    bits = last_match[offset]->bits + 1 + elias_gamma_bits(length) + length * 8;
                    assign_block(&last_literal[offset], allocate_block(bits, index, 0, last_match[offset]));
                    if (!optimal[index] || optimal[index]->bits > bits) assign_block(&optimal[index], last_literal[offset]);
                }
            }
        }
    }
    BLOCK *result = optimal[input_size - 1];
    free(last_literal); free(last_match); free(optimal); free(match_length); free(best_length);
    return result;
}

static unsigned char *output_data;
static int output_index, input_index, bit_index, bit_mask, diff_value, backtrack;

static void read_bytes(int n, int *delta) {
    input_index += n; diff_value += n; if (*delta < diff_value) *delta = diff_value;
}
static void write_byte(int value) { output_data[output_index++] = (unsigned char)value; diff_value--; }
static void write_bit(int value) {
    if (backtrack) {
        if (value) output_data[output_index - 1] |= 1;
        backtrack = FALSE;
    } else {
        if (!bit_mask) { bit_mask = 128; bit_index = output_index; write_byte(0); }
        if (value) output_data[bit_index] |= (unsigned char)bit_mask;
        bit_mask >>= 1;
    }
}
static void write_interlaced_elias_gamma(int value, int backwards_mode, int invert_mode) {
    int i;
    for (i = 2; i <= value; i <<= 1) ;
    i >>= 1;
    while (i >>= 1) {
        write_bit(backwards_mode);
        write_bit(invert_mode ? !(value & i) : (value & i));
    }
    write_bit(!backwards_mode);
}

static unsigned char *compress_optimal(BLOCK *optimal, const unsigned char *input_data, int input_size,
                                       int skip, int *output_size, int *delta) {
    BLOCK *prev, *next;
    int last_offset = INITIAL_OFFSET, length, i;
    *output_size = (optimal->bits + 25) / 8;
    output_data = (unsigned char *)malloc((size_t)*output_size);
    if (!output_data) { fprintf(stderr, "ZX0: insufficient memory\n"); exit(1); }
    prev = NULL;
    while (optimal) { next = optimal->chain; optimal->chain = prev; prev = optimal; optimal = next; }
    diff_value = *output_size - input_size + skip;
    *delta = 0; input_index = skip; output_index = 0; bit_mask = 0; backtrack = TRUE;
    for (optimal = prev->chain; optimal; prev = optimal, optimal = optimal->chain) {
        length = optimal->index - prev->index;
        if (!optimal->offset) {
            write_bit(0); write_interlaced_elias_gamma(length, FALSE, FALSE);
            for (i = 0; i < length; i++) { write_byte(input_data[input_index]); read_bytes(1, delta); }
        } else if (optimal->offset == last_offset) {
            write_bit(0); write_interlaced_elias_gamma(length, FALSE, FALSE); read_bytes(length, delta);
        } else {
            write_bit(1); write_interlaced_elias_gamma((optimal->offset - 1) / 128 + 1, FALSE, TRUE);
            write_byte((127 - (optimal->offset - 1) % 128) << 1);
            backtrack = TRUE; write_interlaced_elias_gamma(length - 1, FALSE, FALSE);
            read_bytes(length, delta); last_offset = optimal->offset;
        }
    }
    write_bit(1); write_interlaced_elias_gamma(256, FALSE, TRUE);
    *output_size = output_index;
    return output_data;
}

static unsigned char *read_stream(FILE *f, int *size) {
    size_t capacity = 8192, used = 0;
    unsigned char *data = (unsigned char *)malloc(capacity);
    if (!data) return NULL;
    for (;;) {
        if (used == capacity) {
            capacity *= 2;
            unsigned char *grown = (unsigned char *)realloc(data, capacity);
            if (!grown) { free(data); return NULL; }
            data = grown;
        }
        size_t got = fread(data + used, 1, capacity - used, f);
        used += got;
        if (got == 0) break;
    }
    if (ferror(f) || used == 0 || used > 0x7fffffffU) { free(data); return NULL; }
    *size = (int)used;
    return data;
}

static unsigned char *read_file(const char *name, int *size) {
    FILE *f = fopen(name, "rb");
    if (!f) return NULL;
    unsigned char *data = read_stream(f, size);
    fclose(f);
    return data;
}

int main(int argc, char **argv) {
    int input_size = 0, output_size = 0, delta = 0;
    unsigned char *input = NULL;
    FILE *out = NULL;
    if (argc == 1) {
        input = read_stream(stdin, &input_size);
        out = stdout;
    } else if (argc == 3) {
        input = read_file(argv[1], &input_size);
        out = fopen(argv[2], "wb");
    } else {
        fprintf(stderr, "usage: %s [input output]\n", argv[0]);
        return 2;
    }
    if (!input) { fprintf(stderr, "ZX0: cannot read input\n"); if (argc == 3 && out) fclose(out); return 1; }
    if (!out) { fprintf(stderr, "ZX0: cannot open output\n"); free(input); return 1; }
    BLOCK *optimal = optimize(input, input_size, 0, MAX_OFFSET_ZX0);
    if (!optimal) { fprintf(stderr, "ZX0: optimization failed\n"); free(input); if (argc == 3) fclose(out); return 1; }
    unsigned char *output = compress_optimal(optimal, input, input_size, 0, &output_size, &delta);
    if ((int)fwrite(output, 1, (size_t)output_size, out) != output_size) {
        fprintf(stderr, "ZX0: cannot write output\n"); free(input); free(output); if (argc == 3) fclose(out); return 1;
    }
    if (argc == 3) fclose(out);
    free(input); free(output); return 0;
}
