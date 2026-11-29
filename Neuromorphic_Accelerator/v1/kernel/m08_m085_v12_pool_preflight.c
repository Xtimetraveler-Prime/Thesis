// SPDX-License-Identifier: GPL-2.0-only
/*
 * V1.2 BUILD-ONLY candidate. Never install/load this module at this stage.
 * No enabled DT node, no GRANT/descriptor/MMIO writes. This preflight may
 * free only an allocation never exposed to PL. NOT a live workload driver.
 * A future single-use boot-reserved pool needs independent PS translation,
 * access protection, retained reset, lifetime and cold recovery review.
 */
#include <linux/device.h>
#include <linux/dma-mapping.h>
#include <linux/err.h>
#include <linux/io.h>
#include <linux/kernel.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/of_reserved_mem.h>
#include <linux/platform_device.h>
#include <linux/mm.h>
#include "m08_m085_reserved_pool_contract.h"

static int m085_v12_probe(struct platform_device *pdev)
{
    struct device *dev = &pdev->dev;
    struct device_node *pool;
    struct reserved_mem *rmem;
    struct resource *res;
    void __iomem *csr;
    void *cpu;
    dma_addr_t handle;
    u64 expected_bus;
    int ret;

    if (!dev->of_node)
        return -ENODEV;
    res = platform_get_resource(pdev, IORESOURCE_MEM, 0);
    if (!res || !m085_mmio_resource_valid(res->start, resource_size(res)) ||
        platform_get_resource(pdev, IORESOURCE_MEM, 1))
        return -ENODEV;
    if (of_property_count_u32_elems(dev->of_node, "memory-region") != 1 ||
        of_property_read_u64(dev->of_node, "thesis,reviewed-dma-bus-base",
                             &expected_bus))
        return -EINVAL;
    if (!m085_pool_bus_valid(expected_bus, expected_bus, M085_POOL_BYTES, 1) ||
        PAGE_SIZE > M085_POOL_BYTES || M085_POOL_BYTES % PAGE_SIZE)
        return -ERANGE;
    /* First candidate excludes SMMU; absence of this property does not
     * establish the actual domain or PS route. Review independently. */
    if (of_find_property(dev->of_node, "iommus", NULL) ||
        of_find_property(dev->of_node, "dma-coherent", NULL) ||
        device_iommu_mapped(dev))
        return -EINVAL;
    pool = of_parse_phandle(dev->of_node, "memory-region", 0);
    if (!pool)
        return -EINVAL;
    rmem = of_reserved_mem_lookup(pool);
    if (!rmem || !of_device_is_compatible(pool, "shared-dma-pool") ||
        !of_property_read_bool(pool, "no-map") ||
        of_property_read_bool(pool, "reusable") ||
        of_property_read_bool(pool, "linux,cma-default") ||
        of_property_read_bool(pool, "linux,dma-default") ||
        !of_find_property(pool, "reg", NULL) ||
        rmem->size != M085_POOL_BYTES ||
        (rmem->base & (M085_POOL_BYTES - 1ULL))) {
        of_node_put(pool);
        return -EINVAL;
    }
    of_node_put(pool);
    /* MMIO is strictly read-only, and only after exact translated resource
     * validation. A live binding requires a separately approved image. */
    csr = devm_platform_ioremap_resource(pdev, 0);
    if (IS_ERR(csr))
        return PTR_ERR(csr);
    if (readl(csr) != 0x4d303835U || readl(csr + 4) != 0x00010002U)
        return -ENODEV;
    ret = dma_set_mask_and_coherent(dev, DMA_BIT_MASK(31));
    if (ret)
        return ret;
    ret = of_reserved_mem_device_init_by_idx(dev, dev->of_node, 0);
    if (ret)
        return ret;
    cpu = dma_alloc_coherent(dev, M085_POOL_BYTES, &handle, GFP_KERNEL);
    if (!cpu) {
        ret = -ENOMEM;
        goto release_pool;
    }
    ret = m085_pool_bus_valid(expected_bus, (u64)handle, M085_POOL_BYTES, 1)
        ? 0 : -ERANGE;
    if (!ret)
        dev_info(dev, "M08.5 v1.2 preflight: whole pool handle checked; never exposed to PL\n");
    /* This source has no way to expose a descriptor. In any future live
     * driver, do not inherit this cleanup: retain allocation and mapping. */
    dma_free_coherent(dev, M085_POOL_BYTES, cpu, handle);
release_pool:
    of_reserved_mem_device_release(dev);
    return ret;
}

static const struct of_device_id m085_v12_match[] = {
    { .compatible = "thesis,m08-m085-v12-build-only" },
    { }
};
MODULE_DEVICE_TABLE(of, m085_v12_match);
static struct platform_driver m085_v12_driver __used = {
    .probe = m085_v12_probe,
    .driver = {
        .name = "m08-m085-v12-build-only",
        .of_match_table = m085_v12_match,
        .suppress_bind_attrs = true,
    },
};
/* Compile the complete probe and its referenced kernel symbols, but no
 * accidental insmod/modprobe can register the platform driver. A separate
 * reviewed source will be needed for any eventual binding. */
static int __init m085_build_only_init(void)
{
    pr_err("M08.5 build-only artifact: binding prohibited\n");
    return -EPERM;
}
module_init(m085_build_only_init);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("M08.5 v1.2 reserved pool preflight BUILD ONLY; no PL grant");
