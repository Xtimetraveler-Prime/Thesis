// SPDX-License-Identifier: GPL-2.0-only
/* Dedicated built-in Option A owner, not a general accelerator driver.
 * No user command/mmap/module/unbind/release path. Native package review
 * must establish exact DT, kernel, boot, secure service and PL identity.
 */
#include <linux/arm-smccc.h>
#include <linux/init.h>
#include <linux/mutex.h>
#include <linux/platform_device.h>
#include <linux/of.h>
#include <linux/of_reserved_mem.h>
#include <linux/dma-mapping.h>
#include <linux/dma-direct.h>
#include <linux/dma-map-ops.h>
#include <linux/pm_runtime.h>
#include <linux/io.h>
#include <linux/ioport.h>
#include <linux/ktime.h>
#include <linux/sysfs.h>
#include "m08_application_native.h"
#include "m08_application_workload.h" /* generated, actual admitted model & pixels */

#ifndef CONFIG_ARM64
#error "AArch64 only"
#endif
#if defined(CONFIG_MODULES) || defined(CONFIG_OF_DYNAMIC) || defined(CONFIG_OF_OVERLAY) || defined(CONFIG_KEXEC) || defined(CONFIG_KEXEC_FILE) || defined(CONFIG_DEVMEM) || defined(CONFIG_DEVPORT) || defined(CONFIG_UIO) || defined(CONFIG_VFIO) || defined(CONFIG_FPGA) || defined(CONFIG_REMOTEPROC) || defined(CONFIG_BPF_SYSCALL) || defined(CONFIG_HOTPLUG_CPU) || defined(CONFIG_SUSPEND) || defined(CONFIG_HIBERNATION) || defined(CONFIG_CPU_IDLE) || defined(CONFIG_CPU_FREQ)
#error "dedicated static kernel required"
#endif
#define APP_BASE 0x7fe00000ULL
#define APP_BYTES 0x100000UL
#define APP_FID 0xc2002001UL
#define APP_CLAIM 1U
#define APP_LIVE 2U
#define APP_ARM 3U
#define APP_CSR 0xa4000000ULL
#define APP_NODE "/axi/npc1@a4000000"
#define APP_POOL "/reserved-memory/nps1-ddr@7fe00000"
#define APP_COMPAT "thesis,m08-npc1-static-owner"
#define APP_MAX_FRAMES 1024U
#define APP_WINDOW (256U*((APP_HIDDEN+10+APP_LANES-1)/APP_LANES)*((APP_LANES+6)/7+1))
#define APP_GROUPS ((APP_HIDDEN+10+APP_LANES-1)/APP_LANES)
#define APP_INGRESS (APP_GROUPS*((APP_LANES+6)/7))
/* Generated header uses immutable typed arrays, no pointers from userspace. */
static const struct na_model model={
    APP_HIDDEN,APP_LANES,APP_TRACE,app_input_weights,app_output_weights,
    ARRAY_SIZE(app_input_weights),ARRAY_SIZE(app_output_weights),
    app_records,sizeof(app_records)
};
static_assert(APP_FRAMES>=1 && APP_FRAMES<=APP_MAX_FRAMES);
static_assert(APP_TRACE<=1 && (!APP_TRACE || APP_FRAMES<=16));
static_assert(sizeof(app_pixels)==APP_FRAMES*784U);
static_assert(APP_WINDOW<=APP_BYTES);
static DEFINE_MUTEX(app_lock);
static struct platform_driver app_driver;
static struct na_session session;
static struct device *owner;
static struct device_node *owner_node;
static struct dma_coherent_mem *attachment;
static struct resource *region;
static void __iomem *csr;
static void *pool_cpu;
static dma_addr_t pool_bus;
static ktime_t deadline;
static bool attempted,armed,terminal,published,staged,acquired;
static unsigned staged_pages;
/* Private completed result snapshots, no live DDR exported. Capture wire
 * words are explicitly little-endian. A failed population is not published. */
#define APP_ROW_BYTES 12U
#define APP_FRAME_BYTES (17U*4U+APP_TRACE*26U*(APP_HIDDEN+10)*APP_ROW_BYTES)
static unsigned char capture[APP_FRAMES*APP_FRAME_BYTES];
static struct na_row trace_rows[APP_TRACE?26U*(APP_HIDDEN+10):1U];

static unsigned long app_smc(unsigned op,unsigned long a,unsigned long b)
{
    struct arm_smccc_res r;
    arm_smccc_smc(APP_FID,op,a,b,0,0,0,0,&r);
    return r.a0;
}
static bool sole_consumer(struct device_node *node,struct device_node *pool)
{
    struct device_node *n,*target;
    int i,count,seen=0;
    for_each_node_with_property(n,"memory-region"){
        count=of_property_count_u32_elems(n,"memory-region");
        if(count<=0){of_node_put(n);return false;}
        for(i=0;i<count;i++){
            target=of_parse_phandle(n,"memory-region",i);
            if(!target){of_node_put(n);return false;}
            if(target==pool && (++seen!=1 || n!=node)){
                of_node_put(target);of_node_put(n);return false;
            }
            of_node_put(target);
        }
    }
    return seen==1;
}
static bool app_device_valid(struct platform_device *pdev)
{
    struct device *d=&pdev->dev;
    struct device_node *exact,*pool,*wanted;
    struct reserved_mem *rmem;
    struct resource *res;
    bool ok;
    exact=of_find_node_by_path(APP_NODE);
    ok=exact && exact==d->of_node && of_device_is_available(exact) &&
       of_machine_is_compatible("xlnx,zynqmp-sk-kv260-rev2") &&
       of_device_is_compatible(exact,APP_COMPAT);
    of_node_put(exact);
    if(!ok || d->driver!=&app_driver.driver || !device_is_registered(d) ||
       !d->dma_mask || d->dma_mem || device_iommu_mapped(d) ||
       dev_is_dma_coherent(d) || d->dma_range_map || pm_runtime_enabled(d) ||
       of_property_read_bool(d->of_node,"iommus") ||
       of_property_read_bool(d->of_node,"dma-coherent") ||
       of_property_count_u32_elems(d->of_node,"memory-region")!=1)return false;
    res=platform_get_resource(pdev,IORESOURCE_MEM,0);
    if(!res || res->start!=APP_CSR || resource_size(res)!=0x1000 ||
       platform_get_resource(pdev,IORESOURCE_MEM,1))return false;
    pool=of_parse_phandle(d->of_node,"memory-region",0);
    wanted=of_find_node_by_path(APP_POOL);
    rmem=pool?of_reserved_mem_lookup(pool):NULL;
    ok=pool && pool==wanted && rmem && rmem->base==APP_BASE &&
       rmem->size==APP_BYTES && of_device_is_compatible(pool,"shared-dma-pool") &&
       of_property_read_bool(pool,"no-map") && of_find_property(pool,"reg",NULL) &&
       !of_property_read_bool(pool,"reusable") &&
       !of_property_read_bool(pool,"linux,cma-default") &&
       !of_property_read_bool(pool,"linux,dma-default") && sole_consumer(d->of_node,pool);
    of_node_put(wanted);of_node_put(pool);
    return ok && phys_to_dma(d,(phys_addr_t)APP_BASE)==APP_BASE &&
       phys_to_dma(d,(phys_addr_t)(APP_BASE+APP_BYTES-1))==APP_BASE+APP_BYTES-1 &&
       (!d->bus_dma_limit || d->bus_dma_limit>=APP_BASE+APP_BYTES-1);
}
static int app_expired(void *ctx)
{
    (void)ctx;
    return terminal || ktime_compare(ktime_get(),deadline)>=0;
}
static bool app_local_live(void)
{
    return !app_expired(NULL) && owner && owner->of_node==owner_node &&
        owner->driver==&app_driver.driver && device_is_registered(owner) &&
        !device_iommu_mapped(owner) && !owner->dma_range_map &&
        !dev_is_dma_coherent(owner) && !pm_runtime_enabled(owner) &&
        owner->dma_mask && *owner->dma_mask==DMA_BIT_MASK(32) &&
        owner->coherent_dma_mask==DMA_BIT_MASK(32) && attachment &&
        owner->dma_mem==attachment && pool_cpu && pool_bus==APP_BASE && csr;
}
/* Full secure health check at each ownership/command boundary. Polling
 * uses the local guard and hardware status; a later acquire rechecks
 * lifetime before any result bytes. Not atomic with an asynchronous
 * physical failure; supervised power-off remains mandatory. */
static bool app_live(void)
{
    return armed && app_local_live() && app_smc(APP_LIVE,0,0)==1UL && app_local_live();
}
static void app_quarantine(void *ctx)
{
    (void)ctx;terminal=true;published=false;acquired=false;
}
static int app_read(void *ctx,na_u32 off,na_u32 *v)
{
    (void)ctx;
    if(!armed || !app_local_live() || !v)return -EIO;
    switch(off){
    case 0:case 4:case 8:case 12:case 16:case 20:case 24:case 28:
    case 48:case 52:case 56:break;
    default:return -EIO;
    }
    *v=readl((u8 __iomem *)csr+off);
    return app_local_live()?0:-EIO;
}
static int app_write(void *ctx,na_u32 off,na_u32 v)
{
    (void)ctx;
    if(!published || !app_live())return -EIO;
    if(off==32 && v && !staged)staged=true;
    else if(off==36 && staged && (v==0 || ((v&~0x11fU)==0 && (v&0x100U) && (v&31U)<26))){
        staged=false;published=false;acquired=false;staged_pages=0;
    }else return -EIO;
    writel(v,(u8 __iomem *)csr+off);
    return app_local_live()?0:-EIO;
}
static int app_stage(void *ctx,na_u32 slot,const na_u8 *raw)
{
    (void)ctx;
    if(!armed || !app_local_live() || published || slot>=APP_INGRESS || !raw)return -EIO;
    memcpy((u8 *)pool_cpu+slot*256U,raw,256U);staged_pages++;return 0;
}
static int app_publish(void *ctx)
{
    (void)ctx;
    if(published || !staged_pages || !app_live())return -EIO;
    /* dma_alloc_coherent from exact no-map shared-dma-pool: no streaming
     * sync API on coherent allocation. Actual mapping must be audited. */
    dma_wmb();published=true;return 0;
}
static int app_acquire(void *ctx)
{
    (void)ctx;
    if(published || staged || acquired || !app_live())return -EIO;
    dma_rmb();acquired=true;return 0;
}
static int app_result(void *ctx,na_u32 slot,na_u8 *raw)
{
    (void)ctx;
    if(!acquired || !app_local_live() || !raw ||
       slot<APP_INGRESS || slot>=APP_INGRESS+APP_GROUPS)return -EIO;
    memcpy(raw,(u8 *)pool_cpu+slot*256U,256U);return 0;
}
static const struct na_io io={app_read,app_write,app_stage,app_publish,
    app_acquire,app_result,app_expired,app_quarantine};
static void app_capture(unsigned index,const struct na_result *r)
{
    unsigned i;
    u8 *p=capture+index*APP_FRAME_BYTES;
    na_put(p,r->frame);na_put(p+4,r->prediction);
    for(i=0;i<10;i++)na_put(p+8+4*i,r->counts[i]);
    na_put(p+48,r->commands);na_put(p+52,r->reads);na_put(p+56,r->writes);
    na_put(p+60,r->bytes);na_put(p+64,APP_TRACE);
    if(APP_TRACE)for(i=0;i<26U*(APP_HIDDEN+10);i++){
        na_put(p+68+12*i,trace_rows[i].count);na_put(p+72+12*i,trace_rows[i].spike);
        na_put(p+76+12*i,(u32)trace_rows[i].voltage);
    }
}
static bool capture_valid;
static ssize_t app_capture_read(struct file *file,struct kobject *kobj,
    struct bin_attribute *attr,char *buf,loff_t off,size_t count)
{
    ssize_t rc=-EIO;
    (void)file;(void)attr;
    if(off<0)return -EINVAL;
    mutex_lock(&app_lock);
    if(capture_valid && owner && kobj==&owner->kobj){
        if((u64)off>=sizeof(capture))rc=0;
        else{count=min_t(size_t,count,sizeof(capture)-(size_t)off);
            memcpy(buf,capture+(size_t)off,count);rc=count;}
    }
    mutex_unlock(&app_lock);return rc;
}
static struct bin_attribute capture_attr={
    .attr={.name="application_capture",.mode=0400},
    .size=sizeof(capture),.read=app_capture_read,
};
static int app_probe(struct platform_device *pdev)
{
    struct device *d=&pdev->dev;
    struct na_result r;
    unsigned i;
    int rc=-EIO;
    if(!mutex_trylock(&app_lock))return -EBUSY;
    if(attempted){mutex_unlock(&app_lock);return -EPERM;}
    attempted=true;
    if(!app_device_valid(pdev) || !na_model_valid(&model))goto done;
    /* A single static owner, actual allocation checked before ARM.
     * All resources retained on every path, including uncertain CLAIM. */
    owner=get_device(d);owner_node=of_node_get(d->of_node);
    if(!owner || !owner_node || app_smc(APP_CLAIM,0,0)!=0UL)goto done;
    region=request_mem_region(APP_CSR,0x1000,"npc1-static-owner");
    if(!region)goto done;
    csr=ioremap(APP_CSR,0x1000);
    if(!csr || dma_set_mask_and_coherent(d,DMA_BIT_MASK(32)) ||
       of_reserved_mem_device_init_by_idx(d,owner_node,0))goto done;
    attachment=d->dma_mem;
    if(!attachment)goto done;
    pool_cpu=dma_alloc_coherent(d,APP_BYTES,&pool_bus,GFP_KERNEL);
    if(!pool_cpu || pool_bus!=APP_BASE)goto done;
    /* No writes outside the exact reservation; untouched tail sentinel is
     * checked after the entire reviewed run, not a claim of global drain. */
    memset(pool_cpu,0xa5,APP_BYTES);dma_wmb();
    deadline=ktime_add_ms(ktime_get(),5000);
    if(!app_local_live() || app_smc(APP_ARM,pool_bus,APP_BYTES)!=0UL)goto done;
    armed=true;
    if(!app_live() || na_init(&session,&io,NULL,&model,1000000))goto done;
    for(i=0;i<APP_FRAMES;i++){
        /* Absolute per-image deadline; bounded total by immutable frame count.
         * SMC/MMIO exceptions or hangs require supervised power-off. */
        deadline=ktime_add_ms(ktime_get(),5000);
        if(na_run(&session,app_pixels+784U*i,784,&r,
             APP_TRACE?trace_rows:NULL,APP_TRACE?26U*(APP_HIDDEN+10):0) ||
           !r.valid || !app_live())goto done;
        app_capture(i,&r);
    }
    dma_rmb();
    for(i=APP_WINDOW;i<APP_BYTES;i++)
        if(((u8 *)pool_cpu)[i]!=0xa5)goto done;
    if(!app_live())goto done;
    rc=sysfs_create_bin_file(&d->kobj,&capture_attr);
    if(!rc)capture_valid=true;
done:
    if(rc){app_quarantine(NULL);memset(capture,0,sizeof(capture));}
    dev_info(d,"M08_APPLICATION_OWNER terminal rc=%d frames=%u capture=%u retained=1\n",
             rc,session.frame,capture_valid);
    /* No cleanup or retry. Return bound even on failure. */
    mutex_unlock(&app_lock);return 0;
}
static const struct of_device_id app_match[]={{.compatible=APP_COMPAT},{}};
static struct platform_driver app_driver={
    .probe=app_probe,.driver={.name="npc1-static-owner",.of_match_table=app_match,
        .suppress_bind_attrs=true,.probe_type=PROBE_FORCE_SYNCHRONOUS},
};
builtin_platform_driver(app_driver);
