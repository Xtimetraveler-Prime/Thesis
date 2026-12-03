/* SPDX-License-Identifier: MIT
 * Minimal AArch64 Linux PID1, output-only. No shell, no device command,
 * no arbitrary file reads, no SMC or MMIO. Not a deployed boot image.
 */
typedef unsigned long usize;
static long call5(long n,long a,long b,long c,long d,long e)
{
    register long x8 __asm__("x8")=n;
    register long x0 __asm__("x0")=a;
    register long x1 __asm__("x1")=b;
    register long x2 __asm__("x2")=c;
    register long x3 __asm__("x3")=d;
    register long x4 __asm__("x4")=e;
    __asm__ volatile("svc #0":"+r"(x0):"r"(x8),"r"(x1),"r"(x2),"r"(x3),"r"(x4):"memory","cc");
    return x0;
}
static long write_all(const char *p,usize n)
{
    while(n){
        long v=call5(64,1,(long)p,n,0,0);
        if(v==-4)continue;
        if(v<=0 || (usize)v>n)return -1;
        p+=v;n-=v;
    }
    return 0;
}
#define SAY(s) write_all(s,sizeof(s)-1)
#define CAPTURE_BYTES 66048U
static unsigned char capture[CAPTURE_BYTES];
static int capture_once(void)
{
    static const char digits[]="0123456789abcdef";
    char line[129];
    unsigned char extra;
    usize total=0;
    long n,fd=call5(56,-100,(long)"/sys/bus/platform/devices/a4000000.m085/commission_capture",0,0,0);
    if(fd<0)return -1;
    while(total<CAPTURE_BYTES){
        n=call5(63,fd,(long)(capture+total),CAPTURE_BYTES-total,0,0);
        if(n==-4)continue;
        if(n<=0 || (usize)n>CAPTURE_BYTES-total)goto fail;
        total+=n;
    }
    do {n=call5(63,fd,(long)&extra,1,0,0);} while(n==-4);
    if(n!=0)goto fail;
    call5(57,fd,0,0,0,0);
    if(SAY("M085_CAPTURE_BEGIN bytes=66048\n"))return -1;
    for(usize i=0;i<CAPTURE_BYTES;i+=64){
        for(usize j=0;j<64;j++){
            unsigned char v=capture[i+j];
            line[2*j]=digits[v>>4];line[2*j+1]=digits[v&15];
        }
        line[128]='\n';
        if(write_all(line,sizeof(line)))return -1;
    }
    return SAY("M085_CAPTURE_END\n")? -1:0;
fail:
    call5(57,fd,0,0,0,0);
    return -1;
}
void m085_init(void)
{
    SAY("M085_RESEARCH_INIT\n");
    if(call5(40,(long)"sysfs",(long)"/sys",(long)"sysfs",15,0))
        SAY("M085_SYSFS_MOUNT_FAILED\n");
    else if(capture_once())
        SAY("M085_CAPTURE_UNAVAILABLE\n");
    SAY("M085_INIT_IDLE_NO_COMMANDS\n");
    for(;;){
        const long delay[2]={60,0};
        call5(101,(long)delay,0,0,0,0);
    }
}
__asm__(".text\n.global _start\n.type _start,%function\n_start:\nbl m085_init\n1: b 1b\n");
