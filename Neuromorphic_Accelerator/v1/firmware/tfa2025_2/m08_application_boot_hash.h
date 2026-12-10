/* SPDX-License-Identifier: MIT
 * Fixed-length boot payload SHA256, no dynamic allocation. Used before NS
 * execution, not a secure boot signature or measurement of PL configuration.
 */
#ifndef M08_APPLICATION_BOOT_HASH_H
#define M08_APPLICATION_BOOT_HASH_H
#include <stdint.h>
#include <stddef.h>
struct nps_sha {uint32_t h[8];uint64_t bytes;unsigned used;uint8_t block[64];};
static inline uint32_t nps_rotr(uint32_t x,unsigned n){return (x>>n)|(x<<(32-n));}
static inline void nps_sha_block(struct nps_sha *s)
{
    static const uint32_t k[64]={
        0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
        0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
        0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
        0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
        0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
        0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
        0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
        0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2};
    uint32_t w[64],a,b,c,d,e,f,g,h,t1,t2,x,y;
    unsigned i;
    for(i=0;i<16;i++){
        const uint8_t *p=s->block+4*i;
        w[i]=((uint32_t)p[0]<<24)|((uint32_t)p[1]<<16)|((uint32_t)p[2]<<8)|p[3];
    }
    for(i=16;i<64;i++){
        x=w[i-15];y=w[i-2];
        w[i]=w[i-16]+(nps_rotr(x,7)^nps_rotr(x,18)^(x>>3))+w[i-7]+
            (nps_rotr(y,17)^nps_rotr(y,19)^(y>>10));
    }
    a=s->h[0];b=s->h[1];c=s->h[2];d=s->h[3];e=s->h[4];f=s->h[5];g=s->h[6];h=s->h[7];
    for(i=0;i<64;i++){
        t1=h+(nps_rotr(e,6)^nps_rotr(e,11)^nps_rotr(e,25))+((e&f)^(~e&g))+k[i]+w[i];
        t2=(nps_rotr(a,2)^nps_rotr(a,13)^nps_rotr(a,22))+((a&b)^(a&c)^(b&c));
        h=g;g=f;f=e;e=d+t1;d=c;c=b;b=a;a=t1+t2;
    }
    s->h[0]+=a;s->h[1]+=b;s->h[2]+=c;s->h[3]+=d;s->h[4]+=e;s->h[5]+=f;s->h[6]+=g;s->h[7]+=h;
}
static inline void nps_sha256(const uint8_t *data,size_t bytes,uint8_t out[32])
{
    struct nps_sha s={{0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,
                        0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19},0,0,{0}};
    unsigned i,j;
    uint64_t bits=(uint64_t)bytes*8U;
    while(bytes--){
        s.block[s.used++]=*data++;
        if(s.used==64){nps_sha_block(&s);s.used=0;}
    }
    s.block[s.used++]=0x80;
    if(s.used>56){while(s.used<64)s.block[s.used++]=0;nps_sha_block(&s);s.used=0;}
    while(s.used<56)s.block[s.used++]=0;
    for(i=0;i<8;i++)s.block[56+i]=(uint8_t)(bits>>(56-8*i));
    nps_sha_block(&s);
    for(i=0;i<8;i++)for(j=0;j<4;j++)out[4*i+j]=(uint8_t)(s.h[i]>>(24-8*j));
}
struct nps_boot_payload {uint64_t base;uint32_t bytes;uint8_t sha[32];};
#define NPS_BOOT_COUNT 4U
/* Exact reviewed volatile boot layout. Map page-rounded spans, hash exact
 * file bytes; padding outside the file must not become executable input.
 * Native review checks actual Image runtime extent and load ranges. */
static inline int nps_boot_shape(const struct nps_boot_payload *p)
{
    static const uint64_t base[]={0x02000000,0x06000000,0x06200000,0x08000000};
    static const uint32_t max[]={0x04000000,0x00200000,0x01e00000,0x00100000};
    unsigned i,j,n;
    if(!p)return 0;
    for(i=0;i<NPS_BOOT_COUNT;i++){
        if(p[i].base!=base[i] || !p[i].bytes || p[i].bytes>max[i])return 0;
        n=0;for(j=0;j<32;j++)n|=p[i].sha[j];
        if(!n)return 0;
    }
    return 1;
}
static inline int nps_boot_verify(const struct nps_boot_payload *p,
                                  const uint8_t *(*map)(void *,uint64_t,uint32_t),void *ctx)
{
    unsigned i,j,diff;
    uint8_t actual[32];
    if(!map || !nps_boot_shape(p))return 0;
    for(i=0;i<NPS_BOOT_COUNT;i++){
        const uint8_t *data=map(ctx,p[i].base,p[i].bytes);
        if(!data)return 0;
        nps_sha256(data,p[i].bytes,actual);
        diff=0;for(j=0;j<32;j++)diff|=actual[j]^p[i].sha[j];
        if(diff)return 0;
    }
    return 1;
}
#endif
