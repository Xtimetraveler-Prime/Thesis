/* Native host C test; model callbacks are not physical authority. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "m08_option_b_runtime.h"
struct fixture{
    struct nb_session s;
    unsigned hidden,trace,phase,frame,mode,words,reads,bytes,live_calls,quarantines;
    unsigned calls,lost,wrong_pred,bad_pad,trace_tick,trace_group,trace_word;
    unsigned wrong_trace;
    unsigned char pixels[784];
};
static int guard(void *x){struct fixture *f=x;return f->lost&&f->calls>=f->lost;}
static int live(void *x){struct fixture *f=x;f->live_calls++;return !guard(x);}
static void quarantine(void *x){((struct fixture*)x)->quarantines++;}
static unsigned hg(struct fixture *f){return (f->hidden+15)/16;}
static int rd(void *x,na_u32 off,na_u32 *v)
{
    struct fixture *f=x;unsigned n,d,l,j,k;f->calls++;*v=0;
    switch(off){
    case 0:*v=NB_MAGIC;break;
    case 4:*v=0x10000;break;
    case 8:*v=(f->hidden<<16)|(16<<8)|f->trace;break;
    case 12:*v=NB_RESERVATION;break;
    case 0x10:*v=f->phase==0?NB_READY:f->phase==2?NB_LOAD:f->phase==3?NB_TRACE:f->phase==4?NB_RESULT:0;break;
    case 20:*v=1;break;
    case 24:*v=f->phase==4?f->frame:0;break;
    case 28:*v=f->phase==4?25:0;break;
    case 0x40:*v=f->reads;break;
    case 0x44:break;
    case 0x48:*v=f->bytes;break;
    case 0x34:
        assert(f->phase==3);
        l=f->trace_group==hg(f);d=l?0:16*f->trace_group;n=l?10:na_min(16,f->hidden-d);
        *v=(((1U<<n)-1)<<16)|(d<<6)|(l<<5)|f->trace_tick;break;
    case 0x80:
        assert(f->phase==3);
        l=f->trace_group==hg(f);d=l?0:16*f->trace_group;n=l?10:na_min(16,f->hidden-d);
        j=f->trace_word/4;k=f->trace_word%4;
        if(j<n){
            if(!l&&f->trace_tick==0&&k==0)*v=33;
            if(!l&&k==3)*v=0x10000U|(f->trace_tick==0?0x1000000U:0);
            if(l&&f->trace_tick==1&&k==0)*v=9*f->hidden;
            if(l&&f->trace_tick>0&&k==3)*v=0x10000U|(f->trace_tick==1?0x1000000U:0);
        }else if(f->bad_pad)*v=1;
        if(f->wrong_trace&&f->trace_tick==0&&f->trace_group==0&&f->trace_word==1)*v=1;
        if(++f->trace_word==64){
            f->trace_word=0;
            if(++f->trace_group==hg(f)+1){f->trace_group=0;if(++f->trace_tick==26)f->phase=4;}
        }
        break;
    case 0x78:*v=f->wrong_pred?1:0;break;
    default:
        if(off>=0x50&&off<=0x74){assert(f->phase==4);*v=1;}
        else if(off>=0x100&&off<0x180){assert(f->phase==4);}
        else return -1;
    }
    return 0;
}
static int wr(void *x,na_u32 off,na_u32 value)
{
    struct fixture *f=x;unsigned tick,w,k,ax,phase,q;na_u32 want=0;f->calls++;
    switch(off){
    case 0x20:assert(f->phase==0&&value==f->frame+1);f->frame=value;f->phase=1;break;
    case 0x24:assert(f->phase==1&&value<=f->trace);f->mode=value;f->words=0;
        f->trace_tick=f->trace_group=f->trace_word=0;f->phase=2;break;
    case 0x30:
        assert(f->phase==2&&f->words<700);
        tick=f->words/28;w=f->words%28;
        for(k=0;k<32;k++){
            ax=32*w+k;
            if(ax<784){
                phase=(tick+17*ax)%25;
                q=f->pixels[ax];
                if((phase*q)%255+q>=255)want|=1U<<k;
            }
        }
        assert(value==want);
        if(++f->words==700){f->phase=f->mode?3:4;f->reads+=3;f->bytes+=16*5;}
        break;
    case 0x7c:assert(f->phase==4&&value==f->frame);f->phase=0;break;
    default:return -1;
    }
    return 0;
}
static const struct nb_io io={rd,wr,guard,live,quarantine};
static void init(struct fixture *f,unsigned hidden,unsigned trace)
{
    unsigned i;memset(f,0,sizeof(*f));f->hidden=hidden;f->trace=trace;
    for(i=0;i<784;i++)f->pixels[i]=(na_u8)(i*17+13);
    assert(nb_init(&f->s,&io,f,hidden,trace,100)==0);
}
static struct nb_observation observations[26*1010];
int main(void)
{
    struct fixture f;struct nb_result r;unsigned i,t,n,pos=0,neg=0;
    na_u8 row[112];unsigned spikes[784]={0};
    init(&f,32,1);
    for(t=0;t<25;t++){
        assert(nb_encode(f.pixels,t,row));
        for(i=0;i<784;i++)spikes[i]+=(row[i/8]>>(i%8))&1;
        for(i=98;i<112;i++)assert(!row[i]);
    }
    for(i=0;i<784;i++)assert(spikes[i]==25U*f.pixels[i]/255);
    for(i=0;i<2;i++){
        init(&f,i?1000:32,1);n=26*(f.hidden+10);
        assert(nb_run(&f.s,f.pixels,784,&r,observations,n)==0&&r.valid&&r.frame==1);
        assert(r.reads==3&&r.bytes==80&&r.prediction==0&&f.words==700);
        assert(observations[0].received==33&&observations[f.hidden].count==0);
        assert(observations[f.hidden+10+f.hidden].received==(na_s32)(9*f.hidden));
        assert(nb_run(&f.s,f.pixels,784,&r,NULL,0)==0&&r.valid&&r.frame==2);
        assert(f.live_calls>50&&!f.quarantines);pos++;
    }
    for(i=0;i<4;i++){
        init(&f,32,1);
        if(i==0)f.wrong_pred=1;
        if(i==1)f.wrong_trace=1;
        if(i==2)f.bad_pad=1;
        if(i==3)f.lost=f.calls+30;
        assert(nb_run(&f.s,f.pixels,784,&r,observations,26*42)==-1&&!r.valid&&f.quarantines==1);
        for(n=0;n<26*42;n++)assert(!observations[n].count&&!observations[n].received);
        n=f.calls;r.valid=1;
        assert(nb_run(&f.s,f.pixels,784,&r,NULL,0)==-1&&!r.valid&&f.calls==n&&f.quarantines==1);
        neg++;
    }
    printf("M08_OPTION_B_HOST_RUNTIME_PASS geometries=%u negatives=%u\n",pos,neg);return 0;
}
