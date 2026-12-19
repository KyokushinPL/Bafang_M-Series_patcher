@ Speed-readout flash for the unlock (bafangpatch.py --unlock-speed-flash).
@
@ Replaces "bl <speed getter>" in the controller's 0x3201 broadcast (speed, current,
@ voltage, temperatures; sent every 280 ms). When the unlock state changes, the next
@ FRAMES broadcasts (about 1.5 s) carry the new active limit instead of the wheel speed,
@ so the display's speed readout shows it: CFG.unlocked_limit when unlocked, the
@ configured limit (speed object + 0x4A, the value the unlock's own getter and the
@ 0x3203 limit field use) when locked. Every other broadcast carries the real speed.
@
@ Position independent: bafangpatch.py appends it after the unlock blob (4-byte
@ aligned) and fills the three words at the end (POOL) for the build. State lives in
@ the unlock's spare RAM byte (VARS + 5, "pad" in unlock.c, zeroed at start-up like the
@ rest of VARS): bit 7 = the unlock state last seen here, bits 0-6 = flash frames left.
@ So power-up (locked, byte 0) shows nothing. Build: sh build.sh flash.
        .syntax unified
        .cpu cortex-m4
        .thumb
        .section .text.flash,"ax",%progbits

        .equ FRAMES, 5                  @ 5 x 280 ms = about 1.5 s

@ In: r0 = speed object (the argument of the stock getter). Out: r0 = 0.1 km/h.
        .global flash_speed
        .thumb_func
flash_speed:
        push    {r4, lr}
        mov     r4, r0
        ldr     r1, speed_fn
        blx     r1                      @ r0 = wheel speed, 0.1 km/h
        ldr     r2, vars
        ldrb    r3, [r2]                @ unlocked: 0 or 1
        ldrb    r1, [r2, #5]            @ flash state
        cmp.w   r3, r1, lsr #7
        beq     1f
        lsls    r1, r3, #7              @ state changed: remember it, start the flash
        adds    r1, #FRAMES
1:      tst.w   r1, #0x7f
        beq     3f
        subs    r1, #1
        strb    r1, [r2, #5]
        cbz     r3, 2f
        ldr     r0, cfg
        ldrh    r0, [r0, #8]            @ CFG.unlocked_limit
        pop     {r4, pc}
2:      ldrh    r0, [r4, #0x4a]         @ configured (locked) limit
        pop     {r4, pc}
3:      strb    r1, [r2, #5]
        pop     {r4, pc}

        .balign 4
        .global POOL
POOL:
vars:     .word 0                       @ VARS (unlock RAM)
cfg:      .word 0                       @ CFG (unlock blob start)
speed_fn: .word 0                       @ stock speed getter, Thumb bit set
