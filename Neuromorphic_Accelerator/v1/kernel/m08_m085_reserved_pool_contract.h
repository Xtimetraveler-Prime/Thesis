/* SPDX-License-Identifier: MIT */
#ifndef M08_M085_RESERVED_POOL_CONTRACT_H
#define M08_M085_RESERVED_POOL_CONTRACT_H
#include "m08_m085_dma_contract.h"

/* Proposed first experiment: exactly one 64 KiB boot-reserved pool, allocated
 * as a whole, with only seven 256-byte slots reachable by accelerator.
 * The caller supplies an independently reviewed device BUS address. Never
 * calculate it from a CPU physical address here. */
#define M085_POOL_BYTES 65536ULL
static inline int m085_pool_bus_valid(m085_u64 expected_bus, m085_u64 actual_bus,
                                     m085_u64 bytes, m085_u64 generation)
{
    return bytes == M085_POOL_BYTES &&
           !(expected_bus & (M085_POOL_BYTES - 1ULL)) &&
           actual_bus == expected_bus &&
           m085_dma_candidate_hp0_low_valid(actual_bus, bytes, generation);
}
static inline int m085_mmio_resource_valid(m085_u64 start, m085_u64 bytes)
{
    return start == 0xa4000000ULL && bytes == 0x1000ULL;
}
#endif
