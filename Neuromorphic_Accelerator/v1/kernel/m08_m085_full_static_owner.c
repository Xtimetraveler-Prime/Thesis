// SPDX-License-Identifier: GPL-2.0-only
/* Static owner for dedicated review kernel. DT is disabled in this build.
 * No user command entry, remove/shutdown callback, exports or module path.
 * Even an enabled DT cannot substitute for successful EL3 CLAIM.
 */
#include <linux/arm-smccc.h>
#include <linux/init.h>
#include <linux/mutex.h>
#include <linux/platform_device.h>
#include <linux/sysfs.h>
#include "m08_m085_full_linux_backend.h"
#include "m08_m085_static_smc.h"
#include "m08_m085_full_static_capture.h"
#include "m085_review_input.h"

#ifndef CONFIG_ARM64
#error "AArch64 SMCCC only"
#endif
#if defined(CONFIG_MODULES) || defined(CONFIG_OF_DYNAMIC) || defined(CONFIG_OF_OVERLAY) || defined(CONFIG_KEXEC) || defined(CONFIG_KEXEC_FILE) || defined(CONFIG_DEVMEM) || defined(CONFIG_DEVPORT)
#error "static owner review requires closed kernel mutation interfaces"
#endif
static DEFINE_MUTEX(m085_static_lock);
static struct m085_powered_commission m085_static_session;
static struct m085_k_backend m085_static_backend;
static struct device *m085_static_device;
static bool m085_static_attempted;
static unsigned char m085_static_capture[M085_COMMISSION_OUTPUT];
static bool m085_static_capture_published;
static ssize_t m085_capture_read(struct file *file,struct kobject *kobj,
        struct bin_attribute *attr,char *buf,loff_t off,size_t count)
{
    ssize_t rc=-EIO;
    (void)file;(void)attr;
    if(off<0)return -EINVAL;
    mutex_lock(&m085_static_lock);
    if(m085_static_capture_published && m085_static_device &&
       kobj==&m085_static_device->kobj &&
       m085_static_backend.held==M085_P_ALL &&
       m085_capture_ready(&m085_static_session,m085_static_capture))
        rc=m085_capture_copy(m085_static_capture,buf,(unsigned long long)off,count);
    mutex_unlock(&m085_static_lock);
    return rc;
}
static struct bin_attribute m085_capture_attr={
    .attr={.name="inference_capture",.mode=0400},
    .size=M085_COMMISSION_OUTPUT,.read=m085_capture_read,
};
static int m085_static_invoke(unsigned int op,unsigned long a,unsigned long b)
{
    struct arm_smccc_res res;
    if(!m085_smc_payload(op,a,b))return op==M085_SMC_LIVE?0:-1;
    arm_smccc_smc(M085_SMC_FID,op,a,b,0,0,0,0,&res);
    return m085_smc_result(op,res.a0);
}
static bool m085_static_matches(void *ctx,struct device *dev)
{
    return ctx==&m085_static_device && dev && dev==m085_static_device &&
           dev->of_node && of_device_is_available(dev->of_node) &&
           dev->driver==m085_static_backend.expected_driver &&
           device_is_registered(dev);
}
static int m085_static_claim(void *ctx,struct device *dev)
{
    return m085_static_matches(ctx,dev)?m085_static_invoke(M085_SMC_CLAIM,0,0):1;
}
static int m085_static_live(void *ctx,struct device *dev,bool armed)
{
    return m085_static_matches(ctx,dev)?m085_static_invoke(M085_SMC_LIVE,armed,0):0;
}
static int m085_static_arm(void *ctx,struct device *dev,dma_addr_t handle,size_t bytes)
{
    return m085_static_matches(ctx,dev)?m085_static_invoke(M085_SMC_ARM,handle,bytes):-1;
}
static int m085_static_revoke(void *ctx,struct device *dev)
{
    return m085_static_matches(ctx,dev)?m085_static_invoke(M085_SMC_REVOKE,0,0):-1;
}
static int m085_static_release(void *ctx,struct device *dev)
{
    return m085_static_matches(ctx,dev)?m085_static_invoke(M085_SMC_RELEASE,0,0):-1;
}
static const struct m085_k_gate m085_static_gate={
    m085_static_claim,m085_static_live,m085_static_arm,m085_static_revoke,m085_static_release
};
static struct platform_driver m085_static_driver;
static int m085_static_probe(struct platform_device *pdev)
{
    struct m085_power_identity identity={0};
    int rc;
    if(!mutex_trylock(&m085_static_lock))return -EBUSY;
    if(m085_static_attempted){mutex_unlock(&m085_static_lock);return -EPERM;}
    m085_static_attempted=true;
    m085_static_backend.session=&m085_static_session;
    m085_static_backend.pdev=pdev;
    m085_static_backend.expected_driver=&m085_static_driver.driver;
    m085_static_backend.gate=&m085_static_gate;
    m085_static_backend.gate_ctx=&m085_static_device;
    /* Pure identity checks BEFORE the irreversible firmware claim. */
    if(!m085_k_device_valid(&m085_static_backend,&identity)){
        mutex_unlock(&m085_static_lock);return -ENODEV;
    }
    m085_static_device=&pdev->dev;
    m085_static_backend.deadline=ktime_add_ms(ktime_get(),5000);
    rc=m085_powered_commission_once(&m085_static_session,&m085_k_power,&m085_k_io,
         &m085_static_backend,m085_review_input,sizeof(m085_review_input),
         m085_static_capture,sizeof(m085_static_capture));
    dev_info(&pdev->dev,"M085_FULL owner counters commands=%u captures=%u\n",
             m085_static_session.adapter.session.commands,m085_static_session.adapter.session.captures);
    dev_info(&pdev->dev,"M085 owner terminal rc=%d state=%d capture_valid=%u\n",
             rc,m085_static_session.owner.state,m085_static_session.adapter.output_valid);
    /* Publish only the private completed snapshot. No live DDR read or
     * SMC on file reads; export failure cannot trigger rollback/retry. */
    if(!rc && m085_static_backend.held==M085_P_ALL &&
       m085_capture_ready(&m085_static_session,m085_static_capture)){
        int err=sysfs_create_bin_file(&pdev->dev.kobj,&m085_capture_attr);
        if(err)dev_err(&pdev->dev,"M085 capture export failed: %d; retained\\n",err);
        else m085_static_capture_published=true;
    }
    /* Once entered, stay bound even on failure: driver-core probe cleanup
     * must not become an implicit release of possibly exposed resources. */
    mutex_unlock(&m085_static_lock);
    return 0;
}
static const struct of_device_id m085_static_match[]={
    {.compatible=M085_K_COMPAT},{}
};
static struct platform_driver m085_static_driver={
    .probe=m085_static_probe,
    .driver={.name="m085-static-owner",.of_match_table=m085_static_match,
             .suppress_bind_attrs=true,.probe_type=PROBE_FORCE_SYNCHRONOUS},
};
builtin_platform_driver(m085_static_driver);
