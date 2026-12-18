@ Register-level glue for the unlock patch. See unlock.c.
        .syntax unified
        .cpu cortex-m4
        .thumb
        .section .text.shims,"ax",%progbits

#ifndef VARS_ADDR
#define VARS_ADDR 0x20002524            /* M600 46.7, M500 15.8, M500 43.9 */
#endif
        .equ VARS, VARS_ADDR

@ Per-firmware addresses (Thumb bit set); build.sh passes them with -D.
#ifndef LEVEL_MAPPER
#define LEVEL_MAPPER 0x8099             /* M600 46.7; M500 15.8: 0x8143 */
#endif
#ifndef THR_ACTIVE_FN
#define THR_ACTIVE_FN 0xab31            /* M600 46.7; M500 15.8: 0xae99 */
#endif
#ifndef SPEED_GET_FN
#define SPEED_GET_FN 0x9953             /* M600 46.7; M500 15.8: 0x9a53 */
#endif
@ Register that holds the ride struct at the throttle-active call: r9 on M600/M500,
@ r8 on M510 (this + 0x30 there).
#ifndef RIDE_REG
#define RIDE_REG r9
#endif

@ Replaces "bl 0x8098" at 0x8192 in the 0x6300 handler.
@ In: r0 = level code (frame byte 1), r4 = CAN frame (data at +0xB).
@ Out: whatever 0x8098 returns (mapped level).
        .global hook_level
        .thumb_func
hook_level:
        push    {r0, lr}
        ldrb    r1, [r4, #0xb]          @ frame byte 0: gear count in bits 0-3
        bl      seq_feed
        pop     {r0, lr}
        ldr     r12, =LEVEL_MAPPER      @ original level-code mapper
        bx      r12

@ Replaces "bl 0xab30" at 0x14DE0 in the ride state machine.
@ In: r0 = throttle object, RIDE_REG = ride struct (+8 = speed object).
@ Out: throttle value, or 0 when the throttle must be ignored.
        .global thr_active
        .thumb_func
thr_active:
        push    {r4, lr}
        ldr     r1, =THR_ACTIVE_FN      @ original "throttle active" method
        blx     r1
        movs    r4, r0
        beq     1f
        ldr     r0, [RIDE_REG, #8]      @ speed object
        ldr     r1, =SPEED_GET_FN       @ get speed (0.1 km/h)
        blx     r1
        bl      thr_allowed
        cmp     r0, #0
        it      eq
        moveq   r4, #0
1:      movs    r0, r4
        pop     {r4, pc}

@ Called from 0x6CC2 in the periodic 0x3203 broadcast.
@ In: r0 = speed settings object (+0xA = limit, 0.1 km/h).
@ Out: r2 = active limit in 0.01 km/h (the configured limit, or CFG.unlocked_limit
@ when unlocked), so the display's speed-limit screen shows the state.
@ Must keep r0, r1, r4.
        .global fb_limit
        .thumb_func
fb_limit:
        ldr     r3, =VARS
        ldrb    r3, [r3]
        cbz     r3, 1f
        ldr     r2, =CFG
        ldrh    r2, [r2, #8]            @ CFG.unlocked_limit
        b       2f
1:      ldrh    r2, [r0, #0xa]
2:      movs    r3, #10
        muls    r2, r3, r2
        bx      lr

        .ltorg
