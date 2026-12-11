/* SPDX-License-Identifier: MIT */
#include <assert.h>
#include <stdio.h>
#include "m085_lifecycle_policy.h"
int main(void)
{
    unsigned checked=0;
    const uint32_t base[]={0x82000000U,0xc2000000U,0x84000000U,0xc4000000U};
    for(unsigned b=0;b<4;b++)for(unsigned i=0;i<65536;i++){
        uint32_t f=base[b]|i;
        int p=b<2&&(i==1||i==0xa03);
        int q=(b==2&&(i==0||i==4||i==10))||(b==3&&i==4);
        assert(m085_sip_pm_allowed(f)==p);
        assert(m085_psci_allowed(f)==q);
        assert(m085_psci_feature_allowed(f)==q);
        checked++;
    }
    assert(!m085_psci_feature_allowed(UINT64_C(0x184000000)));
    for(unsigned ns=0;ns<2;ns++)for(unsigned op=0;op<8;op++){
        assert(m085_custom_allowed(M085_CUSTOM_FID,ns,op,0)==(ns&&op>=1&&op<=5));
        assert(!m085_custom_allowed(0x82002000U,ns,op,0));
        assert(!m085_custom_allowed(M085_CUSTOM_FID,ns,op,1));
    }
    printf("M085_TFA_LIFECYCLE_POLICY_PASS encodings=%u\n",checked);
    return 0;
}
