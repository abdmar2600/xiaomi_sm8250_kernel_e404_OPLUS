/* SPDX-License-Identifier: GPL-2.0 */
#ifndef _ALIOTH_BACKLIGHT_DIAG_H_
#define _ALIOTH_BACKLIGHT_DIAG_H_

#ifdef CONFIG_ALIOTH_BACKLIGHT_DIAG
void alioth_bl_diag(const char *event, int a, int b, int c, int d);
#else
static inline void alioth_bl_diag(const char *event, int a, int b, int c, int d)
{
}
#endif

#endif
