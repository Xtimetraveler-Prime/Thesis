/* SPDX-License-Identifier: MIT
 * Private controlled laboratory profile. Not an attestation of global
 * hardware protection. One cold boot, trusted static owner and debugger;
 * no release or rearm after any possible ARM. Safety shutdown may interrupt
 * a run; retain everything until cold power-off. No SMC mailbox proxy.
 */
#ifndef M085_TEST3_PROFILE_H
#define M085_TEST3_PROFILE_H
#include "m085_test3_lifetime.h"
#include "m085_bounded_provider.h"

struct m085_test3_profile {
    struct m085_t3_client client;
    unsigned boot_ready, arm_attempted;
};
static inline int m085_test3_permit(struct m085_test3_profile *s,
                                   unsigned core,unsigned op)
{
    if(!s->boot_ready || core!=0 || op<M085_FW_CLAIM || op>M085_FW_RELEASE)
        return 0;
    if(op==M085_FW_REVOKE || (op==M085_FW_RELEASE && s->arm_attempted))
        return 0;
    return 1;
}
static inline int m085_test3_arm_word(struct m085_test3_profile *s,uint32_t word)
{
    if(!s->boot_ready || !s->client.held || s->client.failed ||
       s->arm_attempted || word!=1U)return 0;
    s->arm_attempted=1;
    return 1;
}
#endif
