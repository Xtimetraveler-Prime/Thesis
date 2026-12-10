# SPDX-License-Identifier: MIT
# Use in isolated application CUSTOM_PKG_PATH. No inherited Test4 service.
PLAT_INCLUDES += -I$(CUSTOM_PKG_PATH)
BL31_SOURCES += $(CUSTOM_PKG_PATH)/m08_application_custom_svc.c
BL31_SOURCES += $(CUSTOM_PKG_PATH)/m085_hp0_xmpu.c
