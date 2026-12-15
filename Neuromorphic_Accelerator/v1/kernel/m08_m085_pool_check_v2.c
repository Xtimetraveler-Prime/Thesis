// SPDX-License-Identifier: GPL-2.0-only
/* CPU-only, never exposed to PL. No MMIO or descriptor publication.
 * This cleanup must NOT be reused by an accelerator ownership driver. */
#include <linux/device.h>
#include <linux/dma-mapping.h>
#include <linux/dma-direct.h>
#include <linux/kernel.h>
#include <linux/module.h>
#include <linux/string.h>
#include <linux/of.h>
#include <linux/of_reserved_mem.h>
#include <linux/platform_device.h>
#include "m08_m085_reserved_pool_contract.h"

#define POOL_PHYS 0x7fef0000ULL
#define EXPECTED_BUS 0x7fef0000ULL
#define TAG "M085_POOL_V2"

static int stage(struct device *dev, const char *name, int rc)
{
    dev_info(dev, TAG " stage=%s rc=%d\n", name, rc);
    return rc;
}

/* Check all DT consumers, including disabled nodes, before attachment. */
static bool sole_consumer(struct device_node *owner, struct device_node *pool)
{
    struct device_node *node, *target;
    int i, count, seen = 0;

    for_each_node_with_property(node, "memory-region") {
        count = of_property_count_u32_elems(node, "memory-region");
        for (i = 0; i < count; i++) {
            target = of_parse_phandle(node, "memory-region", i);
            if (target == pool) {
                seen++;
                if (node != owner || seen != 1) {
                    of_node_put(target);
                    of_node_put(node);
                    return false;
                }
            }
            of_node_put(target);
        }
    }
    return seen == 1;
}

static int __init pool_probe(struct platform_device *pdev)
{
    struct device *dev = &pdev->dev;
    struct device_node *exact, *pool, *wanted;
    struct reserved_mem *rmem;
    struct resource *res;
    dma_addr_t handle, translated;
    u64 old_stream, old_coherent;
    u32 *cpu;
    unsigned int i;
    int ret, restore;
    bool attached = false;

    stage(dev, "begin", 0);
    exact = of_find_node_by_path("/axi/m085@a4000000");
    ret = of_machine_is_compatible("xlnx,zynqmp-sk-kv260-rev2") &&
        exact && exact == dev->of_node ? 0 : -ENODEV;
    of_node_put(exact);
    if (stage(dev, "identity", ret)) return ret;
    res = platform_get_resource(pdev, IORESOURCE_MEM, 0);
    ret = res && m085_mmio_resource_valid(res->start, resource_size(res)) &&
        !platform_get_resource(pdev, IORESOURCE_MEM, 1) ? 0 : -EINVAL;
    if (stage(dev, "resource", ret)) return ret;

    dev_info(dev, TAG " iommu=%u preattached=%u mask_pointer=%u range_map=%u bus_limit=%#llx\n",
        (unsigned int)device_iommu_mapped(dev), !!dev->dma_mem,
        !!dev->dma_mask, !!dev->dma_range_map,
        (unsigned long long)dev->bus_dma_limit);
    ret = !device_iommu_mapped(dev) && !dev->dma_mem && dev->dma_mask &&
        !of_property_read_bool(dev->of_node, "iommus") &&
        !of_property_read_bool(dev->of_node, "dma-coherent") &&
        of_property_count_u32_elems(dev->of_node, "memory-region") == 1 ? 0 : -EINVAL;
    if (stage(dev, "device_guard", ret)) return ret;

    pool = of_parse_phandle(dev->of_node, "memory-region", 0);
    wanted = of_find_node_by_path("/reserved-memory/m085-ddr-pool@7fef0000");
    rmem = pool ? of_reserved_mem_lookup(pool) : NULL;
    ret = pool && pool == wanted && rmem && rmem->base == POOL_PHYS &&
        rmem->size == M085_POOL_BYTES &&
        of_device_is_compatible(pool, "shared-dma-pool") &&
        of_property_read_bool(pool, "no-map") &&
        of_find_property(pool, "reg", NULL) &&
        !of_property_read_bool(pool, "reusable") &&
        !of_property_read_bool(pool, "linux,cma-default") &&
        !of_property_read_bool(pool, "linux,dma-default") &&
        sole_consumer(dev->of_node, pool) ? 0 : -EINVAL;
    of_node_put(wanted);
    of_node_put(pool);
    if (stage(dev, "pool_identity", ret)) return ret;

    translated = phys_to_dma(dev, (phys_addr_t)POOL_PHYS);
    dev_info(dev, TAG " direct_translation=%pad physical_base=0x7fef0000\n", &translated);
    ret = m085_pool_bus_valid(EXPECTED_BUS, (u64)translated, M085_POOL_BYTES, 1) &&
        (!dev->bus_dma_limit || dev->bus_dma_limit >= POOL_PHYS + M085_POOL_BYTES - 1)
        ? 0 : -ERANGE;
    if (stage(dev, "translation", ret)) return ret;

    old_stream = *dev->dma_mask;
    old_coherent = dev->coherent_dma_mask;
    dev_info(dev, TAG " prior_stream=%#llx prior_coherent=%#llx requested=0xffffffff\n",
        (unsigned long long)old_stream, (unsigned long long)old_coherent);
    /* Separate API calls expose the exact rejecting stage. No 31-bit mutation
     * or fallback. API mask is NOT the FPGA's fixed lower-2GiB aperture. */
    ret = dma_set_mask(dev, DMA_BIT_MASK(32));
    if (stage(dev, "stream_mask32", ret)) goto restore_masks;
    ret = dma_set_coherent_mask(dev, DMA_BIT_MASK(32));
    if (stage(dev, "coherent_mask32", ret)) goto restore_masks;
    ret = *dev->dma_mask == DMA_BIT_MASK(32) &&
        dev->coherent_dma_mask == DMA_BIT_MASK(32) ? 0 : -EIO;
    if (stage(dev, "mask_readback", ret)) goto restore_masks;

    ret = of_reserved_mem_device_init_by_idx(dev, dev->of_node, 0);
    if (stage(dev, "attach", ret)) goto restore_masks;
    attached = true;
    /* A per-device declared coherent pool handles allocation exclusively,
     * including NULL on exhaustion; never allocate without attachment. */
    ret = dev->dma_mem ? 0 : -ENODEV;
    if (stage(dev, "attachment", ret)) goto release;
    cpu = dma_alloc_coherent(dev, M085_POOL_BYTES, &handle, GFP_KERNEL);
    ret = cpu ? 0 : -ENOMEM;
    if (stage(dev, "allocate", ret)) goto release;
    dev_info(dev, TAG " observed_dma_handle=%pad physical_base=0x7fef0000 bytes=65536\n", &handle);
    ret = m085_pool_bus_valid(EXPECTED_BUS, (u64)handle, M085_POOL_BYTES, 1) ? 0 : -ERANGE;
    if (stage(dev, "handle", ret)) goto free_unshared;

    for (i = 0; i < M085_POOL_BYTES / sizeof(*cpu); i++)
        WRITE_ONCE(cpu[i], 0x5a5a0000U ^ i);
    dma_wmb();
    for (i = 0; i < M085_POOL_BYTES / sizeof(*cpu); i++) {
        if (READ_ONCE(cpu[i]) != (0x5a5a0000U ^ i)) {
            dev_err(dev, TAG " pattern_failure_index=%u\n", i);
            ret = -EIO;
            break;
        }
    }
    stage(dev, "pattern", ret);
    memset(cpu, 0, M085_POOL_BYTES);
    dma_wmb();
    for (i = 0; i < M085_POOL_BYTES / sizeof(*cpu); i++) {
        if (READ_ONCE(cpu[i]) != 0) {
            dev_err(dev, TAG " clear_failure_index=%u\n", i);
            ret = -EIO;
            break;
        }
    }
    stage(dev, "clear", ret);
free_unshared:
    dma_free_coherent(dev, M085_POOL_BYTES, cpu, handle);
    stage(dev, "free_never_exposed", 0);
release:
    if (attached) of_reserved_mem_device_release(dev);
    restore = dev->dma_mem ? -EIO : 0;
    stage(dev, "release", restore);
    if (!ret) ret = restore;
restore_masks:
    /* Restore the exact pre-probe masks on this idle, never-exposed device.
     * Use the DMA APIs, not raw pointer writes. Failed restore is failure. */
    restore = *dev->dma_mask == old_stream ? 0 : dma_set_mask(dev, old_stream);
    stage(dev, "restore_stream", restore);
    if (!ret) ret = restore;
    restore = dev->coherent_dma_mask == old_coherent ? 0 :
        dma_set_coherent_mask(dev, old_coherent);
    stage(dev, "restore_coherent", restore);
    if (!ret) ret = restore;
    if (!ret)
        dev_info(dev, TAG " PASS_CPU_ONLY_NEVER_EXPOSED_TO_PL words=16384\n");
    return stage(dev, "end", ret);
}

static const struct of_device_id matches[] = {
    { .compatible = "thesis,m08-m085-pool-check" }, { }
};
/* No automatic module alias; owner-only explicit insertion. */
static struct platform_driver driver = {
    .driver = { .name = "m08-m085-pool-check-v2", .of_match_table = matches,
                .suppress_bind_attrs = true },
};
static int __init start(void)
{
    int rc = platform_driver_probe(&driver, pool_probe);
    pr_info(TAG " registration_rc=%d\n", rc);
    return rc;
}
static void __exit stop(void)
{
    platform_driver_unregister(&driver);
    pr_info(TAG " unloaded\n");
}
module_init(start);
module_exit(stop);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("M08.5 v2 CPU-only pool check; never PL DMA");
