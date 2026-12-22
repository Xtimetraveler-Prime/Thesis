/* Portable C exercise of projected runtime, not real MMIO. */
#define main original_runtime_main
#include "m08_option_b_runtime_test.c"
#undef main
#include "m08_option_b_profile.h"

struct model {
    struct fixture f;
    unsigned log[1024],n,reads,acks,fault,version;
    na_u64 now;
};
static void note(struct model *m,unsigned v)
{
    assert(m->n<sizeof(m->log)/sizeof(m->log[0]));
    m->log[m->n++]=v;
}
static void words(struct model *m,na_u32 *w)
{
    unsigned i,g=26*(hg(&m->f)+1),l=25*hg(&m->f)+m->f.hidden;
    memset(w,0,31*sizeof(*w));
    w[1]=20;w[2]=25;w[3]=1;w[4]=g/26;w[6]=g;
    w[10]=l;w[14]=w[15]=w[16]=g;
    w[19]=w[21]=w[23]=w[27]=l;
    w[28]=25;w[29]=m->f.hidden;w[30]=26;
    if(m->f.hidden==1000){w[11]=l;w[25]=w[26]=l+g;}
    for(i=1;i<19;i++)w[0]+=w[i];
}
static int model_read(void *x,na_u32 off,na_u32 *v)
{
    struct model *m=x;
    na_u32 w[31];
    note(m,off);
    if(off==4){m->f.calls++;*v=m->version;return 0;}
    if(off>=0x180&&off<0x200){
        assert(m->f.phase==4 && !(off&3));
        m->reads++;m->f.calls++;
        if(m->fault==3&&m->reads==7)return -1;
        if(off==0x180){
            assert(m->reads==1||m->reads==33);
            *v=m->f.frame;
            if((m->fault==1&&m->reads==1)||(m->fault==2&&m->reads==33))(*v)++;
        }else{
            assert(off==0x184+4*(m->reads-2));
            words(m,w);
            if(m->fault==4)w[0]++;
            *v=w[(off-0x184)/4];
        }
        return 0;
    }
    return rd(&m->f,off,v);
}
static int model_write(void *x,na_u32 off,na_u32 v)
{
    struct model *m=x;
    unsigned l=25*hg(&m->f)+m->f.hidden;
    int rc;
    note(m,0x1000+off);
    if(off==0x7c){assert(!m->reads||m->reads==33);m->acks++;}
    rc=wr(&m->f,off,v);
    if(!rc&&off==0x30&&m->f.words==700){
        /* Replace the old fixture's arbitrary 3 AR/5 beats with the
         * independently prescribed 25 external and H prior events. */
        m->f.reads+=l-3;m->f.bytes+=16*(l-5);
    }
    return rc;
}
static int model_guard(void *x)
{
    struct model *m=x;
    return (m->fault==5&&m->reads>=7)||guard(&m->f);
}
static int model_live(void *x)
{
    struct model *m=x;
    note(m,0x2000);
    return !(m->fault==6&&m->reads==33)&&live(&m->f);
}
static void model_quarantine(void *x){quarantine(&((struct model*)x)->f);}
static const struct nb_io mio={model_read,model_write,model_guard,model_live,model_quarantine};
static na_u64 now(void *x)
{
    struct model *m=x;
    if(m->reads&&m->fault==7)return 1;
    if(m->reads&&m->fault==8)return m->now+NB_SERVICE_LIMIT_NS+1;
    return ++m->now;
}
static void deadline(void *x){(void)x;}
static const struct nb_meter meter={now,deadline};
static int setup(struct model *m,unsigned hidden,unsigned version)
{
    memset(m,0,sizeof(*m));
    m->version=version;m->f.hidden=hidden;m->f.trace=1;m->f.pixels[0]=255;m->now=100;
    return nb_init(&m->f.s,&mio,m,hidden,1,100);
}
static void reset_log(struct model *m){m->n=m->reads=m->acks=0;}
static na_u64 get64(const na_u8 *p){return (na_u64)na_get(p)|((na_u64)na_get(p+4)<<32);}
int main(void)
{
    struct model a,b;
    struct nb_result r;
    na_u8 out[NBP_FRAME_BYTES],prefix[68];
    unsigned hidden,g,i,j,k,n,oldcalls;
    na_u64 sum;
    assert(NBP_FRAME_BYTES==344&&NBP_TIMING_BYTES==212);
    for(g=0;g<2;g++){
        hidden=g?1000:32;
        assert(!setup(&a,hidden,0x20000)&&!setup(&b,hidden,0x20000));
        for(i=0;i<2;i++){
            reset_log(&a);reset_log(&b);
            assert(!nb_run(&a.f.s,a.f.pixels,784,&r,NULL,0)&&nb_live(&a.f.s));
            assert(!nbp_timed_frame(&b.f.s,b.f.pixels,i,out,sizeof(out),&meter,&b));
            memset(prefix,0,sizeof(prefix));
            na_put(prefix,r.frame);na_put(prefix+4,r.prediction);
            for(j=0;j<10;j++)na_put(prefix+8+4*j,r.counts[j]);
            na_put(prefix+48,1);na_put(prefix+52,r.reads);na_put(prefix+60,r.bytes);
            assert(!memcmp(prefix,out,sizeof(prefix)));
            assert(b.reads==33&&b.acks==1&&a.acks==1);
            assert(a.f.live_calls==b.f.live_calls&&b.n==a.n+33);
            for(j=0,k=0;j<b.n;j++){
                if(b.log[j]>=0x180&&b.log[j]<0x200)continue;
                assert(k<a.n&&b.log[j]==a.log[k++]);
            }
            assert(k==a.n&&na_get(out+212)==0x20000&&na_get(out+216)==i+1);
            sum=0;for(j=0;j<10;j++)sum+=get64(out+84+8*j);
            assert(sum==get64(out+76)-get64(out+68));
            assert(na_get(out+164+4*NBP_LIVE)==32&&na_get(out+164+4*NBP_SNAPSHOT)==1);
        }
        for(k=1;k<=8;k++){
            assert(!setup(&b,hidden,0x20000));reset_log(&b);b.fault=k;
            memset(out,0xff,sizeof(out));
            assert(nbp_timed_frame(&b.f.s,b.f.pixels,0,out,sizeof(out),&meter,&b)==-1);
            assert(!b.acks&&b.f.s.frame==0&&b.f.quarantines==1);
            for(j=0;j<sizeof(out);j++)assert(!out[j]);
            oldcalls=b.n;
            assert(nbp_timed_frame(&b.f.s,b.f.pixels,0,out,sizeof(out),&meter,&b)==-1);
            assert(b.n==oldcalls&&b.f.quarantines==1);
        }
        assert(setup(&b,hidden,0x10000)==-1&&b.f.quarantines==1&&!b.acks);
        assert(!setup(&b,hidden,0x20000));reset_log(&b);
        memset(out,0xff,sizeof(out));n=b.n;
        assert(nbp_timed_frame(&b.f.s,b.f.pixels,0,out,sizeof(out)-1,&meter,&b)==-1);
        assert(b.n==n&&b.f.quarantines==1&&!b.acks);
        for(j=0;j<sizeof(out);j++)assert(out[j]==0xff);
    }
    puts("M08_OPTION_B_GUARDED_OWNER_C_PASS geometries=2 frames=4 negatives=20");
    return 0;
}
