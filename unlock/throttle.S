@ Throttle options (bafangpatch.py --throttle-start-pct and --throttle-with-pedal).
@
@ Stock: the lever sets how fast the motor tries to turn (its voltage command) at the
@ level's full current cap, and any lever past its start switches pedal assist off.
@ Pedal assist does the opposite: full voltage command, and the rider's effort sets
@ the current cap.
@
@ --throttle-start-pct: the lever's demand gets a head start. It climbs to START within
@ the first 1/16 of the lever's working range and from there to 100 % at full lever.
@
@ --throttle-with-pedal: while the lever is pressed and the rider pedals, the firmware's
@ own pedal-assist branch runs and lever_pedal picks its current cap. Every 10 ms the cap
@ moves so that the voltage on the motor follows the lever's demand, as with the lever
@ alone, but it never goes below pedal assist's own cap and never above the cap the lever
@ alone would get. So the motor gives whichever is stronger. When the pedals stop with the
@ lever still pressed, lever_throttle keeps doing that until the voltage command is down
@ at the lever's demand; then the stock throttle takes over. Lever alone and pedals alone
@ run as stock. The ride function sees no lever while the rider pedals, so on the M500 and M600 the
@ display's boost key works with lever and pedals too, as with the pedals alone (M510: lever_boost).
@
@ Position independent, one block for every old-family build: bafangpatch.py appends it
@ (4-byte aligned) after the unlock's blocks, points the calls listed at each entry here
@ and fills the words. It cuts the block where the build or the options need no more: at
@ END_START with --throttle-start-pct alone, at END_PEDAL on the M500 and M600, at END_M510 on
@ every M510 build but 03.6. State: RAM bytes VARS + 8 to VARS + 19, which the unlock does not
@ use and the start-up code zeroes. Build: sh build.sh throttle.
        .syntax unified
        .cpu cortex-m4
        .thumb
        .section .text.throttle,"ax",%progbits

        .equ S_DEMAND, 0                @ u16: lever demand with the head start, 0-4096 (0 = not in use)
        .equ S_CAP,    2                @ u16: the last current cap given with the lever in use, 0-4096, before
                                        @ the derates (boost's if that ran); 0 = the lever wasn't in use
        .equ S_RIDE,   4                @ u32: ride struct (pointers to the objects below)
        .equ S_BOTH,   8                @ u8:  1 = the cap is being moved (lever and pedals)
        .equ S_SEEN,   10               @ u16: the demand the ride function got, 0 = "no lever" (for 03.6)

        .equ R_CURRENT,  0x10           @ ride struct: current limiter, throttle and pedal objects
        .equ R_THROTTLE, 0x14
        .equ R_PEDAL,    0x24
        .equ R_OUT,      0x40           @ ride struct: the ride function's output block, and in there what
        .equ B_RAN,      0x20           @ it ran last: bit 0 walk, 1 throttle, 2 pedal assist, 3 boost
        .equ C_MEASURED, 0x14           @ current limiter: battery current (filtered) and the limit
        .equ C_LIMIT,    0x28           @ in effect, same counts
        .equ O_APPLIED,  0x8c           @ motor output: voltage on the motor after the current
        .equ O_RAMP,     0x9c           @ limiter, and the ramped voltage command, 0-4096

        .equ MARGIN, 32                 @ counts below the limit: the limiter is not at work
        .equ LOWEST, 32                 @ smallest cap while the lever is pressed: at a cap of 0 the
                                        @ firmware would stop the motor and start it up again

        .ascii  "THR1"                  @ how the patcher recognises a patched file

@ The lever's demand with the head start. With --throttle-start-pct alone this replaces
@ "bl <throttle active>" in the ride function; else lever_active calls it.
@ In: r0 = throttle object. Out: r0 = demand, 0-4096 (0 = lever not in use).
        .global lever_start
        .thumb_func
lever_start:
.Lstart:
        push    {r4, lr}
        ldr     r1, active_fn
        blx     r1                      @ stock, or the unlock's (0 while locked above its throttle limit)
        ldr     r1, start               @ demand * (4096 - start) / 4096 + start * min(demand, 256) / 256
        mov.w   r2, #256
        cmp     r0, r2
        it      lt
        movlt   r2, r0
        muls    r2, r1
        rsb.w   r1, r1, #4096
        muls    r1, r0
        lsrs    r1, r1, #12
        add.w   r0, r1, r2, lsr #8
        pop     {r4, pc}

        .balign 4
        .global POOL
POOL:
active_fn:         .word 0              @ throttle active: the stock function, or the unlock's
start:             .word 0              @ head start, 0-2048 of 4096
        .global END_START
END_START:

@ Replaces "bl <throttle active>" in the ride function (--throttle-with-pedal).
@ In: r0 = throttle object, r8 or r9 = ride struct. Out: r0 = lever demand, 0 = not in use,
@ also 0 while the rider pedals, so that the pedal-assist branch runs.
        .global lever_active_r8
        .thumb_func
lever_active_r8:
        mov     r3, r8
        b       1f
        .global lever_active_r9
        .thumb_func
lever_active_r9:
        mov     r3, r9
1:      push    {r3, r4, r5, lr}
        mov     r5, r3
        bl      .Lstart
        ldr     r4, state
        cbz     r0, 2f
        strh    r0, [r4, #S_DEMAND]
        str     r5, [r4, #S_RIDE]
        ldr     r1, [r5, #R_OUT]
        ldrh    r1, [r1, #B_RAN]
        lsls    r1, r1, #28
        ittt    mi                      @ boost ran last, its cap is 4096: go on from there
        movmi.w r1, #4096
        strhmi  r1, [r4, #S_CAP]
        strbmi  r1, [r4, #S_BOTH]       @ 0
        ldr     r2, pedal_off
        cbz     r2, 1f
        ldrb    r2, [r2]
        cbnz    r2, 3f                  @ M510: a setting has switched pedal assist off
1:      ldr     r0, [r5, #R_PEDAL]
        ldr     r1, pedal_fn
        blx     r1                      @ pedal assist's output, 0 = no assist now
        cmp     r0, #0
        ite     eq
        ldrheq  r0, [r4, #S_DEMAND]
        movne   r0, #0
3:      strh    r0, [r4, #S_SEEN]
        pop     {r3, r4, r5, pc}
2:      str     r0, [r4, #S_DEMAND]     @ lever not in use: clears S_CAP
        str     r0, [r4, #S_BOTH]       @ and S_SEEN too
        pop     {r3, r4, r5, pc}

@ Replaces "bl <speed taper>" in the throttle branch (lever, no pedalling).
@ In: r0 = this, r1 = current cap, r2 = 1. Out: r0 = current cap.
        .global lever_throttle
        .thumb_func
lever_throttle:
        push    {r3, r4, r5, r6, r7, lr}
        ldr     r3, throttle_taper_fn
        blx     r3
        ldr     r4, state
        ldrb    r1, [r4, #S_BOTH]
        cbz     r1, 1f                  @ stock
        ldrh    r7, [r4, #S_DEMAND]
        ldr     r2, output
        ldr     r2, [r2]
        ldr     r2, [r2, #O_RAMP]
        movs    r6, #0                  @ no lower bound: the pedals stopped
        cmp     r2, r7
        bgt     follow                  @ the command is still coming down from pedal assist's full (r2 > 0)
        strb    r6, [r4, #S_BOTH]
1:      b       4f

@ Replaces "bl <speed taper>" in the pedal-assist branch.
@ In: r0 = this, r1 = pedal assist's current cap, r2 = 0. Out: r0 = current cap.
        .global lever_pedal
        .thumb_func
lever_pedal:
        push    {r3, r4, r5, r6, r7, lr}
        mov     r5, r0
        ldr     r3, pedal_taper_fn
        blx     r3
        mov     r6, r0
        ldr     r4, state
        ldrh    r7, [r4, #S_DEMAND]
        cbnz    r7, 1f
        pop     {r3, r4, r5, r6, r7, pc}        @ lever not in use: stock
1:      mov.w   r1, #4096               @ the cap the lever alone would get: the level's throttle cap
        ldr     r3, cap_fn              @ (M510: 100 % on every level), the speed taper, the soft start
        cbz     r3, 1f
        ldr     r0, [r4, #S_RIDE]
        ldr     r0, [r0, #R_THROTTLE]
        blx     r3
        ldr     r1, cap_mul
        muls    r1, r0
        lsrs    r1, r1, #12
1:      movs    r2, #1
        mov     r0, r5
        ldr     r3, throttle_taper_fn
        blx     r3
        ldr     r3, soft_fn
        cbz     r3, 2f
        mov     r1, r0
        mov     r0, r5
        blx     r3
2:      cmp     r0, r6
        it      lt
        movlt   r0, r6
        ldrb    r2, [r4, #S_BOTH]
        movs    r1, #1
        strb    r1, [r4, #S_BOTH]

@ r0 = highest cap, r6 = lowest cap, r7 = lever demand, r2 = 0 on the first tick
follow: lsrs    r1, r7, #12
        bne     4f                      @ full lever: the highest cap
        ldrh    r1, [r4, #S_CAP]
        ldr     r3, [r4, #S_RIDE]
        ldr     r3, [r3, #R_CURRENT]
        ldr     r5, [r3, #C_LIMIT]
        cbnz    r2, 2f                  @ first tick: go on from the current the motor draws now, which is
        ldr     r2, [r3, #C_MEASURED]   @ measured / limit of the last cap (0, the lever wasn't in use:
        bic.w   r2, r2, r2, asr #31     @ from the lowest, which is pedal assist's own)
        cmp     r2, r5
        itt     lt
        mullt   r1, r2, r1
        udivlt  r1, r1, r5
2:      ldr     r3, [r3, #C_MEASURED]
        ldr     r2, output
        ldr     r2, [r2]
        ldr     r2, [r2, #O_APPLIED]
        subs    r2, r7, r2              @ step = (demand - voltage) * demand / 1024, at most 256; always
        cmn.w   r2, #1024               @ 256 down while the voltage is far above the demand (a lever
        ite     ge                      @ let go to just above its start)
        mulge   r2, r7, r2
        lsllt   r2, r2, #8
        ssat    r2, #9, r2, asr #10
        adds    r3, #MARGIN
        cmp     r3, r5
        it      lt                      @ less current than the limit allows: a higher cap would add
        andlt.w r2, r2, r2, asr #31     @ nothing now and overshoot later, so the cap can only go down
        adds    r1, r2
        cmp     r1, r6
        it      lt
        movlt   r1, r6
        cmp     r1, #LOWEST
        it      lt
        movlt   r1, #LOWEST
        cmp     r1, r0
        it      lt
        movlt   r0, r1                  @ 0 above the speed limit
4:      strh    r0, [r4, #S_CAP]
        pop     {r3, r4, r5, r6, r7, pc}

        .balign 4
        .global POOL2
POOL2:
state:             .word 0              @ VARS + 8
pedal_fn:          .word 0              @ pedal assist's output getter
pedal_off:         .word 0              @ M510: address of its "pedal assist off" byte, else 0
throttle_taper_fn: .word 0              @ speed taper of the throttle branch: stock, or the unlock's
pedal_taper_fn:    .word 0              @ speed taper of the pedal branch: stock
cap_fn:            .word 0              @ the level's throttle cap, 0 = 100 % on every level (M510)
cap_mul:           .word 0              @ what the throttle branch multiplies it by, of 4096
soft_fn:           .word 0              @ soft start of the throttle branch, 0 = it has none
output:            .word 0              @ RAM address of the pointer to the motor output object
        .global END_PEDAL
END_PEDAL:

@ M510 only: replaces "bl <speed>" in the boost check (boost runs from 25 km/h on). The M510's boost
@ commands 85 % of full voltage (the M500's and M600's 100 %), so at a fast cadence it gives less than
@ a strong lever. So there the lever keeps boost off, as stock: while it is in use the answer is 0.
@ In: r0 = speed object. Out: r0 = speed, 0.1 km/h.
        .global lever_boost
        .thumb_func
lever_boost:
        ldr.w   r1, state
        ldrh    r1, [r1, #S_DEMAND]
        cbnz    r1, 1f
        ldr     r1, speed_fn
        bx      r1
1:      movs    r0, #0
        bx      lr
        .balign 4
        .global POOL3
POOL3:
speed_fn:          .word 0              @ speed, stock
        .global END_M510
END_M510:

@ M510 03.6 only: replaces "bl <throttle active>" where the firmware picks how fast the
@ current limit may rise (slower while the throttle is in use) and where it starts the motor
@ (the current limiter starts closed with the throttle). In: r0 = throttle object. Out: 0 when the
@ ride function last got "no lever" (lever and pedals, or locked), so the motor starts and the limit
@ rises as with the pedals alone. (Walk assist never asks it: the answer from before stays.)
        .global lever_alone
        .thumb_func
lever_alone:
        ldr.w   r1, state
        ldrh    r1, [r1, #S_SEEN]
        cbz     r1, 1f
        ldr     r1, stock_active_fn
        bx      r1
1:      movs    r0, #0
        bx      lr
        .balign 4
        .global POOL4
POOL4:
stock_active_fn:   .word 0              @ throttle active, stock (this question is not the unlock's)
