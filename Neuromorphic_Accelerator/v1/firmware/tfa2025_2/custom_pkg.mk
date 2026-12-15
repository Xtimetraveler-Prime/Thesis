# SPDX-License-Identifier: MIT
# Pinned AMD TF-A CUSTOM_PKG_PATH hook; compilation only.
PLAT_INCLUDES += -I$(CUSTOM_PKG_PATH)
BL31_SOURCES += $(CUSTOM_PKG_PATH)/m085_custom_svc.c
BL31_SOURCES += $(CUSTOM_PKG_PATH)/m085_hp0_xmpu.c
