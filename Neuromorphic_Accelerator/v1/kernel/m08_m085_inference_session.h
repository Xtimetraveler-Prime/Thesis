/* SPDX-License-Identifier: MIT
 * M08.5 fixed ABI v1.2 inference orchestration, portable source only.
 * NOT a driver, mapping, authorization or physical drain mechanism.
 * No MMIO adapter, allocation, module registration or user API here.
 * A future adapter must own the exact device and whole DMA allocation,
 * order CPU stores/loads with DMA barriers, prove protected control and
 * retain all ownership/mappings across every post-exposure outcome.
 */
#ifndef M08_M085_INFERENCE_SESSION_H
#define M08_M085_INFERENCE_SESSION_H
#include "m08_m085_reserved_pool_contract.h"
#ifdef __KERNEL__
typedef u32 m085_u32;
#else
typedef uint32_t m085_u32;
#endif

#define M085_OBSERVED_BUS 0x7fef0000ULL
#define M085_CAP 0x4d303835U
#define M085_ABI 0x00010002U
#define M085_COMMANDS 75U
#define M085_CAPTURES 25U
#define M085_POLL_LIMIT 10000U

enum m085_session_state {
    M085_NEW = 0, M085_PREPARING, M085_EXPOSED, M085_RETAIN_SUCCESS,
    M085_RETAIN_FAULT, M085_PREEXPOSURE_FAULT
};

struct m085_session {
    enum m085_session_state state;
    unsigned int ever_shared, commands, captures;
};

/* The callbacks do not certify their own authority. They are an interface to
 * a future, separately approved adapter; this header has no production one.
 * read/write return 0 on success, nonzero on error; write means one exact
 * full-width ordered CSR operation. prepare copies only original input pages
 * before any exposure. set_tick changes only word 63 of the specified page.
 * capture copies the whole 256-byte slot after verified SAVE, never writes.
 * pause may sleep; adapter must enforce a wall-clock deadline as well.
 */
struct m085_session_ops {
    int (*read)(void *, unsigned int, m085_u32 *);
    int (*write)(void *, unsigned int, m085_u32);
    int (*prepare)(void *);
    int (*set_tick)(void *, unsigned int, unsigned int);
    int (*capture)(void *, unsigned int, unsigned int, unsigned int);
    int (*pause)(void *);
};

static inline int m085_fail(struct m085_session *s)
{
    s->state = s->ever_shared ? M085_RETAIN_FAULT : M085_PREEXPOSURE_FAULT;
    return -1;
}

static inline int m085_live(m085_u32 status)
{
    /* phase RUN=2, granted bit7, stop bit6 clear, no seal/poison. */
    return status == 0x82U;
}

static inline int m085_wait_grant(const struct m085_session_ops *o, void *ctx)
{
    unsigned int i;
    m085_u32 v;
    for (i = 0; i < M085_POLL_LIMIT; i++) {
        if (o->read(ctx, 0x08, &v)) return -1;
        if (m085_live(v)) return 0;
        /* GRANT_PENDING=1, stop asserted; reject all unexpected states. */
        if (v != 0x41U || o->pause(ctx)) return -1;
    }
    return -1;
}

static inline int m085_work(struct m085_session *s,
                            const struct m085_session_ops *o, void *ctx,
                            unsigned int slot, unsigned int tick, unsigned int op)
{
    unsigned int i;
    m085_u32 status, count, work;
    if (s->state != M085_EXPOSED || !m085_dma_slot_valid(slot, tick) ||
        op < 1 || op > 3 || s->commands >= M085_COMMANDS)
        return -1;
    if (o->read(ctx, 0x08, &status) || !m085_live(status) ||
        o->read(ctx, 0x34, &count) || count != s->commands ||
        o->read(ctx, 0x30, &work) || (work & 5U) ||
        (s->commands == 0 ? work != 0 :
         work != ((((s->commands - 1U) % 3U + 1U) << 6) | 2U)))
        return -1;
    if (o->write(ctx, 0x24, slot) || o->write(ctx, 0x28, tick) ||
        o->write(ctx, 0x2c, op))
        return -1; /* never retry a possibly accepted command */
    for (i = 0; i < M085_POLL_LIMIT; i++) {
        if (o->read(ctx, 0x08, &status) || !m085_live(status) ||
            o->read(ctx, 0x30, &work) || (work & ~0xc3U) ||
            o->read(ctx, 0x34, &count))
            return -1;
        if (count == s->commands + 1U &&
            work == ((op << 6) | 2U)) {
            s->commands++;
            return 0;
        }
        /* Independent CSR reads can straddle completion; accept only the
         * exact next counter and never declare completion on stale DONE. */
        if ((count != s->commands && count != s->commands + 1U) ||
            o->pause(ctx))
            return -1;
    }
    return -1;
}

static inline int m085_triplet(struct m085_session *s,
                               const struct m085_session_ops *o, void *ctx,
                               unsigned int slot, unsigned int tick)
{
    if (o->set_tick(ctx, slot, tick) ||
        m085_work(s, o, ctx, slot, tick, 1) ||
        /* Existing ABI dispatch consumes the loaded header's epoch;
         * the accepted source test explicitly writes tick=0 on dispatch. */
        m085_work(s, o, ctx, slot, 0, 2) ||
        m085_work(s, o, ctx, slot, tick, 3) ||
        o->capture(ctx, s->captures, slot, tick))
        return -1;
    s->captures++;
    return 0;
}

/* One-shot computation only. No release path exists. A second call cannot
 * regrant or recover. All failure paths after first descriptor write retain
 * the entire powered-session allocation, even when GRANT never completed.
 * Caller must not invoke this until an independent physical gate is satisfied.
 */
static inline int m085_inference_once(struct m085_session *s,
                                      const struct m085_session_ops *o,
                                      void *ctx, m085_u64 handle,
                                      m085_u64 bytes, m085_u64 generation)
{
    m085_u32 v;
    unsigned int tick, slot;
    if (!s || s->state != M085_NEW || s->ever_shared || s->commands || s->captures)
        return -1;
    s->state = M085_PREPARING;
    if (!o || !o->read || !o->write || !o->prepare || !o->set_tick ||
        !o->capture || !o->pause || generation != 1 ||
        !m085_pool_bus_valid(M085_OBSERVED_BUS, handle, bytes, generation))
        return m085_fail(s);
    if (o->read(ctx, 0x00, &v) || v != M085_CAP ||
        o->read(ctx, 0x04, &v) || v != M085_ABI ||
        o->read(ctx, 0x08, &v) || v != 0x40U ||
        o->read(ctx, 0x0c, &v) || v != 0x0eU ||
        o->read(ctx, 0x34, &v) || v != 0 ||
        o->read(ctx, 0x30, &v) || v != 0 ||
        o->prepare(ctx))
        return m085_fail(s);

    /* Irreversible BEFORE any descriptor publication, even a failed write. */
    s->ever_shared = 1;
    s->state = M085_EXPOSED;
    if (o->write(ctx, 0x10, (m085_u32)handle) ||
        o->write(ctx, 0x14, (m085_u32)(handle >> 32)) ||
        o->write(ctx, 0x18, (m085_u32)bytes) ||
        o->write(ctx, 0x1c, (m085_u32)generation) ||
        o->write(ctx, 0x20, 1) || m085_wait_grant(o, ctx) ||
        m085_triplet(s, o, ctx, 6, 0))
        return m085_fail(s);
    for (tick = 0; tick < 4; tick++)
        for (slot = 0; slot < 6; slot++)
            if (m085_triplet(s, o, ctx, slot, tick))
                return m085_fail(s);
    if (s->commands != M085_COMMANDS || s->captures != M085_CAPTURES)
        return m085_fail(s);
    /* STOP embargoes new work. ABI v1.2 cannot prove post-grant drain;
     * even successful STOP is not a seal and never authorizes free. */
    if (o->write(ctx, 0x20, 2))
        return m085_fail(s);
    s->state = M085_RETAIN_SUCCESS;
    return 0;
}
#endif
