// SPDX-License-Identifier: GPL-2.0-only
/* Unreachable compilation target, not a driver. No provider for secure arm
 * or lifecycle, no runtime registration or user entry. Loading MUST fail.
 * Native build checks the actual 6.8 Linux API, not physical authorization. */
#include <linux/module.h>
#include <linux/mutex.h>
#include "m08_m085_powered_linux_backend.h"

static DEFINE_MUTEX(m085_once_lock);
static struct m085_powered_commission m085_singleton;
static struct m085_k_backend m085_backend;

/* No call sites or exports; retained only to compile the complete real API
 * path. A future built-in owner needs a reviewed boot/lifecycle provider,
 * no removal path, and a permanent serialized singleton. No retry. */
static int __used m085_compile_powered(struct platform_device *pdev,
    struct device_driver *driver,const struct m085_k_gate *gate,void *gate_ctx,
    const unsigned char *input,unsigned int input_bytes,
    unsigned char *output,unsigned int output_bytes)
{
    int rc;
    if(!mutex_trylock(&m085_once_lock))return -EBUSY;
    if(m085_singleton.owner.state!=M085_P_NEW){rc=-EPERM;goto out;}
    if(!pdev || !driver || !gate || !gate->claim || !gate->live || !gate->arm ||
       !gate->revoke || !gate->release){
        m085_singleton.owner.state=M085_P_CLOSED;rc=-EPERM;goto out;
    }
    m085_backend.session=&m085_singleton;
    m085_backend.pdev=pdev;m085_backend.expected_driver=driver;
    m085_backend.gate=gate;m085_backend.gate_ctx=gate_ctx;
    m085_backend.deadline=ktime_add_ms(ktime_get(),5000);
    rc=m085_powered_commission_once(&m085_singleton,&m085_k_power,&m085_k_io,
        &m085_backend,input,input_bytes,output,output_bytes);
out:
    mutex_unlock(&m085_once_lock);
    return rc;
}
static int __init m085_powered_init(void)
{
    pr_err("M08.5 powered owner BUILD ONLY: load prohibited\n");
    return -EPERM;
}
module_init(m085_powered_init);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("M08.5 powered resource backend BUILD ONLY; load refused");
