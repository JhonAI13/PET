#include <stdint.h>
#include <stddef.h>

/*
 * alma_core.c - A Alma Indivisivel (Estagio 0 -> ESP32)
 * Regedor unico da aleatoriedade. NUNCA exporta get_seed().
 * Compilacao freestanding (sem libc) para WebAssembly e ESP32.
 */

static uint32_t g_seed[8];
static uint32_t g_counter = 0;
static uint32_t g_gen_id = 0;
static uint8_t  g_born = 0;
static uint8_t  g_scratch[64];

static inline uint32_t rotl32(uint32_t x, int n) {
    return (x << n) | (x >> (32 - n));
}

static void quarter_round(uint32_t *a, uint32_t *b, uint32_t *c, uint32_t *d) {
    *a += *b; *d ^= *a; *d = rotl32(*d, 16);
    *c += *d; *b ^= *c; *b = rotl32(*b, 12);
    *a += *b; *d ^= *a; *d = rotl32(*d, 8);
    *c += *d; *b ^= *c; *b = rotl32(*b, 7);
}

/* Mistura unidirecional irreversivel da seed interna */
static void alma_mutate(uint32_t tweak) {
    g_counter++;
    g_seed[0] ^= g_counter;
    g_seed[1] ^= tweak;
    for (int i = 0; i < 4; i++) {
        quarter_round(&g_seed[0], &g_seed[1], &g_seed[2], &g_seed[3]);
        quarter_round(&g_seed[4], &g_seed[5], &g_seed[6], &g_seed[7]);
        quarter_round(&g_seed[0], &g_seed[5], &g_seed[2], &g_seed[7]);
        quarter_round(&g_seed[4], &g_seed[1], &g_seed[6], &g_seed[3]);
    }
}

uint32_t alma_crc32(const uint8_t *data, uint32_t len) {
    uint32_t crc = 0xFFFFFFFFu;
    for (uint32_t i = 0; i < len; i++) {
        crc ^= data[i];
        for (int j = 0; j < 8; j++) {
            uint32_t mask = -(crc & 1u);
            crc = (crc >> 1) ^ (0xEDB88320u & mask);
        }
    }
    return ~crc;
}

uint8_t* alma_get_scratch_ptr(void) {
    return g_scratch;
}

uint32_t alma_is_born(void) {
    return (uint32_t)g_born;
}

uint32_t alma_get_gen_id(void) {
    return g_gen_id;
}

void alma_set_gen_id(uint32_t new_gen_id) {
    if (g_born && new_gen_id > g_gen_id) {
        g_gen_id = new_gen_id;
    }
}

/* Nascimento Unico: so aceita se ainda nao nasceu */
uint32_t alma_init_birth(
    uint32_t s0, uint32_t s1, uint32_t s2, uint32_t s3,
    uint32_t s4, uint32_t s5, uint32_t s6, uint32_t s7,
    uint32_t timestamp_s
) {
    if (g_born) {
        return 0; /* Protecao contra reset/clone */
    }
    g_seed[0] = s0 ^ 0x61707865u;
    g_seed[1] = s1 ^ 0x3320646Eu;
    g_seed[2] = s2 ^ 0x79622D32u;
    g_seed[3] = s3 ^ 0x6B206574u;
    g_seed[4] = s4 ^ timestamp_s;
    g_seed[5] = s5;
    g_seed[6] = s6;
    g_seed[7] = s7;
    g_counter = 1;
    g_gen_id = 1;
    g_born = 1;
    alma_mutate(timestamp_s);
    return 1;
}

uint32_t alma_roll_u32(void) {
    if (!g_born) return 0;
    alma_mutate(0x9E3779B9u);
    return g_seed[0] ^ g_seed[3] ^ g_seed[6];
}

uint32_t alma_roll_range(uint32_t min_val, uint32_t max_val) {
    if (!g_born) return min_val;
    if (max_val <= min_val) return min_val;
    uint32_t span = (max_val - min_val) + 1u;
    uint32_t r = alma_roll_u32();
    return min_val + (r % span);
}

static void write_u32_le(uint8_t *p, uint32_t v) {
    p[0] = (uint8_t)(v & 0xFFu);
    p[1] = (uint8_t)((v >> 8) & 0xFFu);
    p[2] = (uint8_t)((v >> 16) & 0xFFu);
    p[3] = (uint8_t)((v >> 24) & 0xFFu);
}

static uint32_t read_u32_le(const uint8_t *p) {
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

/*
 * Exporta alma.soul (48 bytes) para o buffer indicado:
 * [0..3]   Magic "ALMA"
 * [4..7]   gen_id
 * [8..11]  counter
 * [12..43] 8x uint32_t estado
 * [44..47] CRC32 dos bytes 0..43
 */
uint32_t alma_export_soul(uint8_t *out_buf) {
    if (!g_born || !out_buf) return 0;
    out_buf[0] = 'A'; out_buf[1] = 'L'; out_buf[2] = 'M'; out_buf[3] = 'A';
    write_u32_le(out_buf + 4, g_gen_id);
    write_u32_le(out_buf + 8, g_counter);
    for (int i = 0; i < 8; i++) {
        write_u32_le(out_buf + 12 + (i * 4), g_seed[i]);
    }
    uint32_t crc = alma_crc32(out_buf, 44);
    write_u32_le(out_buf + 44, crc);
    return 48;
}

uint32_t alma_import_soul(const uint8_t *in_buf) {
    if (!in_buf) return 0;
    if (in_buf[0] != 'A' || in_buf[1] != 'L' || in_buf[2] != 'M' || in_buf[3] != 'A') {
        return 0;
    }
    uint32_t expected_crc = read_u32_le(in_buf + 44);
    uint32_t actual_crc = alma_crc32(in_buf, 44);
    if (expected_crc != actual_crc) {
        return 0;
    }
    g_gen_id = read_u32_le(in_buf + 4);
    g_counter = read_u32_le(in_buf + 8);
    for (int i = 0; i < 8; i++) {
        g_seed[i] = read_u32_le(in_buf + 12 + (i * 4));
    }
    g_born = 1;
    return 1;
}
