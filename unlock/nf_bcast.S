@ Display feedback and limit blink for the new-family unlock (bafangpatch.py, M560 and
@ M510 FC 3.0; on by default / --unlock-speed-flash, off with --no-unlock-display).
@
@ Replaces "bl <frame builder>" in the controller's status broadcaster. The builder fills
@ the next frame due in the broadcast table (code, id, length, data) and returns 1 when it
@ is ready to go out. After it, only for a broadcast (id halfword 0x02F8: from the
@ controller to every unit):
@   0x3203 (speed limit, wheel size, circumference; every 3,960 ms), FEEDBACK set and
@       unlocked: the limit field carries CFG.unlocked_limit, so the display's Information >
@       Speed Limit page shows the active limit. Locked it keeps the bike's own limit.
@   0x3201 (wheel speed and status; every 247 ms), BLINK set: after each change of the
@       unlock state the next FRAMES frames carry the new active limit in the speed field
@       (unlocked: CFG.unlocked_limit; locked: the bike's own limit, limits + 0x26), so the
@       speed readout shows it for about 1.5 s. Every other frame carries the real speed.
@ A reply to a BESST read (another id) is never changed, nor the RAM the frames come from.
@
@ Position independent: bafangpatch.py appends it after the unlock blob and fills POOL.
@ State: the unlock's spare byte (VARS + 5, zeroed by nf_boot with the rest of VARS):
@ bit 7 = the unlock state last seen here, bits 0-6 = blink frames left. So power-up
@ (locked, byte 0) shows nothing. Build: sh build.sh nfbcast.
        .syntax unified
        .cpu cortex-m4
        .thumb
        .section .text.nfbcast,"ax",%progbits

        .equ FRAMES, 6                  @ 6 x 247 ms = about 1.5 s
        .equ FEEDBACK, 1                @ flags bits
        .equ BLINK, 2

@ In: r0 = the broadcaster (the stock builder's only argument). Out: the builder's r0.
        .global nf_bcast
        .thumb_func
nf_bcast:
        push    {r4, r5, r6, lr}
        mov     r4, r0
        ldr     r1, builder
        blx     r1                      @ r0 = 1: a frame is ready
        cbz     r0, 9f
        ldr.w   r1, [r4, #0x25]         @ the frame (an unaligned pointer, as the builder reads it)
        ldrh    r2, [r1, #2]
        cmp.w   r2, #0x2f8              @ a broadcast
        bne     9f
        ldr     r4, vars
        ldrb    r3, [r4]                @ unlocked: 0 or 1
        ldr     r5, flags
        ldrh    r2, [r1]                @ code
        movw    r6, #0x3203
        cmp     r2, r6
        beq     4f
        subs    r6, #2                  @ 0x3201
        cmp     r2, r6
        bne     9f
        tst     r5, #BLINK
        beq     9f
        ldrb    r6, [r4, #5]            @ blink state
        cmp.w   r3, r6, lsr #7
        beq     1f
        lsls    r6, r3, #7              @ the state changed: remember it, start the blink
        adds    r6, #FRAMES
1:      tst     r6, #0x7f
        beq     2f
        subs    r6, #1
        strb    r6, [r4, #5]
        cbnz    r3, 5f
        ldr     r2, limits
        ldrh    r2, [r2, #0x26]         @ locked: the bike's own limit, 0.01 km/h
        b       6f
2:      strb    r6, [r4, #5]
        b       9f
4:      tst     r5, #FEEDBACK
        beq     9f
        cbz     r3, 9f
5:      ldr     r2, cfg
        ldrh    r2, [r2, #8]            @ CFG.unlocked_limit, 0.1 km/h
        movs    r6, #10
        muls    r2, r6, r2
6:      strb    r2, [r1, #5]            @ the first data halfword, a byte at a time (odd address)
        lsrs    r2, r2, #8
        strb    r2, [r1, #6]
9:      pop     {r4, r5, r6, pc}

        .balign 4
        .global POOL
POOL:
vars:     .word 0                       @ VARS (unlock RAM)
cfg:      .word 0                       @ CFG (unlock blob start)
limits:   .word 0                       @ speed-limit struct (+0x26 the bike's own limit)
builder:  .word 0                       @ stock frame builder, Thumb bit set
flags:    .word 0                       @ FEEDBACK | BLINK
