/* SPDX-License-Identifier: MIT
 * Exact console-generated psu_init.c SHA256:
 * 81271586bfe2ac139b4160f7c9f9c706b62ac1ccb7f627a2d30a783ddbbbba5a
 * Fixed PS register checks after trusted FSBL, before NS Linux.
 * Not a protection lock, not live physical authorization, no PL CSR access.
 */
#ifndef M085_PS_ROUTE_READBACK_H
#define M085_PS_ROUTE_READBACK_H
#include <stdint.h>
struct m085_ps_check { uint32_t address, mask, expected; };
static const struct m085_ps_check m085_ps_route_checks[] = {
    {0xffd80000U,0x00000010U,0x00000010U}, /* PMU FW present */
    {0xff5e0078U,0x013f3f07U,0x01010a00U}, /* UART1 */
    {0xff5e00acU,0x01003f07U,0x01000a02U}, /* LPD bus */
    {0xff180090U,0x000000feU,0x000000c0U}, /* TX */
    {0xff180094U,0x000000feU,0x000000c0U}, /* RX */
    {0xff5e00c0U,0x013f3f07U,0x01010a00U}, /* PL0 */
    {0xfd1a0100U,0x00001f80U,0x00000000U}, /* AFI resets */
    {0xfd615000U,0x00000300U,0x00000200U}, /* HPM0 width */
    {0xfd380000U,0x00000003U,0x00000000U}, /* HP0 read width */
    {0xfd380014U,0x00000003U,0x00000000U}, /* HP0 write width */
};
#define M085_PS_ROUTE_COUNT (sizeof(m085_ps_route_checks)/sizeof(m085_ps_route_checks[0]))
#endif
