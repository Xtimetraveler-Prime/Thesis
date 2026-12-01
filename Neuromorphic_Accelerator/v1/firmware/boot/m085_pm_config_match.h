/* SPDX-License-Identifier: MIT
 * Initial PMU configuration only. Bound access before the first external read.
 * The caller must pass the separately reviewed immutable local object to the
 * vendor parser, never the external address checked here.
 */
#ifndef M085_PM_CONFIG_MATCH_H
#define M085_PM_CONFIG_MATCH_H
#include <stdint.h>
#define M085_CONFIG_WORDS 443U
#define M085_CONFIG_LO 0xfffc0000U
#define M085_CONFIG_HI 0xfffe9e00U
static inline int m085_config_match(uint32_t address, const uint32_t *expected,
                                    uint32_t (*read_word)(uint32_t))
{
    uint32_t i;
    if ((address & 3U) || address < M085_CONFIG_LO ||
        address > M085_CONFIG_HI - 4U * M085_CONFIG_WORDS)
        return 0;
    for (i = 0U; i < M085_CONFIG_WORDS; ++i)
        if (read_word(address + 4U * i) != expected[i])
            return 0;
    return 1;
}
#endif
