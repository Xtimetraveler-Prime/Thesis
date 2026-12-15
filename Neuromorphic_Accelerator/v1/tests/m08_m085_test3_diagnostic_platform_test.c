/* Compile the actual diagnostic platform with fake MMIO and mailbox. */
#include <assert.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#define NOTICE(...) printf(__VA_ARGS__)
#define ERROR(...) printf(__VA_ARGS__)
static unsigned writes,mode,calls;
static uint32_t mmio_read_32(uint32_t a){(void)a;return 0;}
static void mmio_write_32(uint32_t a,uint32_t v){assert(a==0xa4001000U && v==1);writes++;}
static void dsbsy(void){}
#include "m085_test3_diagnostic_platform.h"
unsigned int plat_my_core_pos(void){return 0;}
int m085_test3_diagnostic_exchange_fixed(const uint32_t req[7],uint32_t res[7]){
    calls++;
    assert(req[0]==0 && req[1]==M085_T3_MAGIC && req[4]==~req[3] && !req[5] && !req[6]);
    res[0]=0;res[1]=req[1];res[2]=req[2];res[3]=req[3];res[4]=1;res[5]=res[6]=0;
    if(req[2]==M085_T3_SEAL)return 0;
    if(req[2]==M085_T3_LIVE){
        res[0]=1;res[4]=2;res[5]=3;res[6]=mode==4?6:5;
        return mode==5?-1:0;
    }
    assert(t3.client.failed && t3_diagnostic_attempted && req[3]==t3.client.sequence);
    if(req[2]==M085_T3_DIAG0){
        res[0]=2;res[4]=0x03000000;res[5]=mode==3?0xdead0000:0xfd030000;res[6]=4;
        if(mode==1)res[3]++;
        if(mode==6)return -1;
    }else{
        assert(req[2]==M085_T3_DIAG1);
        res[0]=2;res[4]=0xabcdef01;res[5]=0x12345678;res[6]=0;
        if(mode==2)res[2]=M085_T3_DIAG0;
        if(mode==7)return -1;
    }
    return 0;
}
int main(void){
    for(mode=0;mode<8;mode++){
        t3=(struct m085_test3_profile){.boot_ready=1};t3_diagnostic_attempted=0;calls=writes=0;
        assert(t3_provider.platform->acquire_lifetime(0)==0 && calls==1);
        assert(t3_provider.platform->write_command(0,1)==0 && writes==1);
        assert(t3_provider.platform->lifetime_live(0)==0 && t3.client.failed);
        unsigned expected=mode==4||mode==5?2:mode==1||mode==6?3:4;
        assert(calls==expected);
        assert(t3_provider.platform->lifetime_live(0)==0 && calls==expected);
        assert(t3_provider.platform->write_command(0,1)!=0 && writes==1);
        assert(t3_provider.platform->acquire_lifetime(0)!=0 && calls==expected);
    }
    puts("M085_DIAGNOSTIC_PLATFORM_PASS");
    return 0;
}
