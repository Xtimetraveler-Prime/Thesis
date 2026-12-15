/* Host-only Test3 profile policy; no physical authority. */
#include <assert.h>
#include <stdio.h>
#include "m085_test3_profile.h"
int main(void)
{
    struct m085_test3_profile s={0};
    for(unsigned op=0;op<8;op++)assert(!m085_test3_permit(&s,0,op));
    s.boot_ready=1;
    for(unsigned op=0;op<8;op++){
        assert(!m085_test3_permit(&s,1,op));
        assert(m085_test3_permit(&s,0,op)==(op>=1&&op<=5&&op!=M085_FW_REVOKE));
    }
    assert(!m085_test3_arm_word(&s,1));
    s.client.held=1;
    assert(!m085_test3_arm_word(&s,0));
    assert(!m085_test3_arm_word(&s,2));
    assert(m085_test3_arm_word(&s,1));
    assert(!m085_test3_arm_word(&s,1));
    assert(!m085_test3_permit(&s,0,M085_FW_RELEASE));
    assert(!m085_test3_permit(&s,0,M085_FW_REVOKE));
    s=(struct m085_test3_profile){.boot_ready=1,.client={.held=1,.failed=1}};
    assert(!m085_test3_arm_word(&s,1));
    puts("M085_TEST3_PROFILE_PASS");
    return 0;
}
