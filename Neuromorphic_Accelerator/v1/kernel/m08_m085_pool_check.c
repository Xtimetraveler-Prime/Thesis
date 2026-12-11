// SPDX-License-Identifier: GPL-2.0-only
/* Physical CPU-side allocation proof only: no accelerator MMIO, no PL
 * descriptor, no GRANT, no AXI traffic from the PL. Never use this cleanup
 * in a future driver that exposes an allocation to the accelerator. */
#include <linux/device.h>
#include <linux/dma-mapping.h>
#include <linux/kernel.h>
#include <linux/module.h>
#include <linux/string.h>
#include <linux/of.h>
#include <linux/of_reserved_mem.h>
#include <linux/platform_device.h>
#include "m08_m085_reserved_pool_contract.h"
#define POOL_PHYS 0x7fef0000ULL
#define EXPECTED_BUS 0x7fef0000ULL
static int __init pool_probe(struct platform_device *pdev)
{
    struct device *dev = &pdev->dev;
    struct device_node *exact, *pool, *wanted;
    struct reserved_mem *rmem;
    struct resource *res;
    dma_addr_t handle;
    u32 *cpu;
    unsigned int i;
    int ret;
    if (!of_machine_is_compatible("xlnx,zynqmp-sk-kv260-rev2"))
        return -ENODEV;
    exact = of_find_node_by_path("/axi/m085@a4000000");
    ret = exact && exact == dev->of_node ? 0 : -ENODEV;
    of_node_put(exact);
    if (ret) return ret;
    res = platform_get_resource(pdev, IORESOURCE_MEM, 0);
    if (!res || !m085_mmio_resource_valid(res->start,resource_size(res)) ||
        platform_get_resource(pdev, IORESOURCE_MEM, 1) ||
        device_iommu_mapped(dev) || dev->dma_mem ||
        of_property_read_bool(dev->of_node,"iommus") ||
        of_property_read_bool(dev->of_node,"dma-coherent") ||
        of_property_count_u32_elems(dev->of_node,"memory-region") != 1)
        return -EINVAL;
    pool = of_parse_phandle(dev->of_node,"memory-region",0);
    wanted = of_find_node_by_path("/reserved-memory/m085-ddr-pool@7fef0000");
    rmem = pool ? of_reserved_mem_lookup(pool) : NULL;
    ret = pool && pool == wanted && rmem && rmem->base == POOL_PHYS &&
        rmem->size == M085_POOL_BYTES &&
        of_device_is_compatible(pool,"shared-dma-pool") &&
        of_property_read_bool(pool,"no-map") &&
        of_find_property(pool,"reg",NULL) &&
        !of_property_read_bool(pool,"reusable") &&
        !of_property_read_bool(pool,"linux,cma-default") &&
        !of_property_read_bool(pool,"linux,dma-default") ? 0 : -EINVAL;
    of_node_put(wanted);
    of_node_put(pool);
    if (ret) return ret;
    ret = dma_set_mask_and_coherent(dev,DMA_BIT_MASK(31));
    if (ret) return ret;
    ret = of_reserved_mem_device_init_by_idx(dev,dev->of_node,0);
    if (ret) return ret;
    if (!dev->dma_mem) { ret=-ENODEV; goto release; }
    cpu = dma_alloc_coherent(dev,M085_POOL_BYTES,&handle,GFP_KERNEL);
    if (!cpu) { ret=-ENOMEM; goto release; }
    dev_info(dev,"M085_POOL_CHECK observed_dma_handle=%pad physical_base=0x7fef0000 bytes=65536\n",&handle);
    ret = -ERANGE;
    if (!m085_pool_bus_valid(EXPECTED_BUS,(u64)handle,M085_POOL_BYTES,1))
        goto free_unshared;
    /* CPU-only patterns over all 64 KiB. No PL-visible pointer/descriptor. */
    for (i=0;i<M085_POOL_BYTES/sizeof(*cpu);i++)
        WRITE_ONCE(cpu[i],0x5a5a0000U ^ i);
    dma_wmb();
    for (i=0;i<M085_POOL_BYTES/sizeof(*cpu);i++) {
        if (READ_ONCE(cpu[i])!=(0x5a5a0000U ^ i)) {
            ret=-EIO; goto free_unshared;
        }
    }
    ret=0;
free_unshared:
    /* Clear CPU test data before releasing this never-exposed allocation. */
    memset(cpu,0,M085_POOL_BYTES);
    dma_free_coherent(dev,M085_POOL_BYTES,cpu,handle);
release:
    of_reserved_mem_device_release(dev);
    if (!ret)
        dev_info(dev,"M085_POOL_CHECK_PASS_CPU_ONLY_NEVER_EXPOSED_TO_PL\n");
    return ret;
}
static const struct of_device_id matches[] = {
    { .compatible = "thesis,m08-m085-pool-check" }, { }
};
/* No MODULE_DEVICE_TABLE alias: explicit owner insmod only. */
static struct platform_driver driver = {
    .driver = { .name="m08-m085-pool-check", .of_match_table=matches,
                .suppress_bind_attrs=true },
};
static int __init start(void)
{
    return platform_driver_probe(&driver,pool_probe);
}
static void __exit stop(void)
{
    platform_driver_unregister(&driver);
}
module_init(start);
module_exit(stop);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("M08.5 CPU-only reserved pool address check; no PL traffic");
