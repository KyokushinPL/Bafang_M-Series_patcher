@ Automatic throttle threshold (bafangpatch.py --throttle-threshold-v 0).
@
@ Stock: the lever's table in flash holds the voltage where the throttle starts, 1.1 to 1.3 V. A
@ released lever gives less (hall levers usually 0.8 to 0.9 V), so the first part of its way does
@ nothing. A lever that reads the start or more at switch-on is error 05: no help at all.
@
@ lever_auto runs just before the stock lever function, every 10 ms. It works on a copy of the table
@ in RAM, whose start is the stock one at switch-on. Once the lever has read less than the stock start
@ for SETTLE + WINDOW calls (1.5 s: let go), the start becomes the highest reading of the last second
@ plus MARGIN, but at least LOWEST and never above the stock start. The same again every further 1.5
@ s: down at once, but not below the first one since switch-on, and up by only one count (0.002 V).
@ While the lever reads the stock start or more it is pressed for certain, and the start stays. A
@ reading under the stock low limit (0.4 V: a broken wire) puts the stock start back until the lever
@ is measured again.
@
@ Why up so slowly, and also while the lever is pressed a little: between the new start and the stock
@ one the bike can't tell a light press from a lever that sticks, a contact that is good again or
@ noise. A press gets ahead of one count per 1.5 s at once. A reading that stays is given up again
@ after a while (0.1 V: a minute and a half), so none of these faults keeps the motor pushing. Not
@ given up: spikes further apart than a round (each gives its short push) and a lever that sticks so
@ high that some of its readings reach the stock start.
@
@ Why not below the first one: a bad contact can take some of the voltage away for a while. If the
@ start went down with it, the released lever would pass for a pressed one when the contact is good
@ again. LOWEST is there for the same fault right at switch-on: it is what a usual lever with the
@ lowest released voltage (0.8 V) gets. (S_LEAST at LOWEST means "none yet", so after a first start
@ of just LOWEST a later round can store one count more, once: 0.002 V.)
@
@ The switch-on check (error 05), the filter, both wire-fault limits, full throttle (3.8 V) and the
@ lever's own function are stock and read the copy through the lever object.
@
@ Position independent, one block for every old-family build (the lever code is the same bytes on all
@ nineteen): bafangpatch.py appends it 4-byte aligned, points the only call of the lever function
@ here and fills the words. RAM: 48 bytes that nothing uses and the start-up code doesn't clear.
@ Every word is written (32 bits: this RAM has error correction) before it is first read, on the
@ first call after each switch-on: the lever object then still points to the table in flash.
@ Build: sh build.sh auto.
        .syntax unified
        .cpu cortex-m4
        .thumb
        .section .text.auto,"ax",%progbits

        .equ O_READING, 0x20            @ lever object: its filtered reading (the last call's),
        .equ O_TABLE,   0x28            @ its table

        .equ T_LOW,     0x04            @ table (nine words): the low wire-fault limit,
        .equ T_START,   0x0C            @ the start, the full point and full - start
        .equ T_FULL,    0x10
        .equ T_SPAN,    0x14
        .equ T_SIZE,    0x24
        .equ S_TICKS,   0x24            @ after the copy: calls of this round, less SETTLE,
        .equ S_HIGHEST, 0x28            @ the highest reading of its window
        .equ S_LEAST,   0x2C            @ and the first start measured since switch-on (LOWEST before)

        .equ SETTLE, 50                 @ calls: 0.5 s
        .equ WINDOW, 100                @ calls: 1 s
        .equ MARGIN, 28                 @ counts: 0.05 V
        .equ LOWEST, 474                @ counts: 0.85 V

        .ascii  "THRA"                  @ how the patcher recognises a patched file

@ Replaces "bl <lever>". In: r0 = lever object, r1 = raw reading, r2, r3 = status words (all for the
@ lever function, which it goes on to; that returns to the caller).
        .global lever_auto
        .thumb_func
lever_auto:
        push    {r0, r1, r2, r3, r4, r5, r6, lr}
        ldr     r4, ram
        ldr     r5, table
        ldr     r1, [r0, #O_TABLE]
        cmp     r1, r4
        beq     2f
        str     r4, [r0, #O_TABLE]      @ first call since switch-on
        movs    r1, #T_SIZE - 4
1:      ldr     r2, [r5, r1]
        str     r2, [r4, r1]
        subs    r1, #4
        bpl     1b
        mov.w   r2, #LOWEST
        str     r2, [r4, #S_LEAST]
        b       5f
2:      ldr     r1, [r0, #O_READING]
        ldr     r2, [r4, #T_LOW]
        cmp     r1, r2
        blt     3f                      @ a broken wire
        ldr     r6, [r5, #T_START]      @ the stock start
        cmp     r1, r6
        bge     5f                      @ pressed
        ldrd    r2, r3, [r4, #S_TICKS]
        adds    r2, #1
        bmi     6f                      @ settling
        cmp     r1, r3
        it      gt
        movgt   r3, r1
        cmp     r2, #WINDOW
        blt     6f
        adds    r3, #MARGIN             @ the round is over: the new start
        ldr     r1, [r4, #S_LEAST]
        cmp     r3, r1
        it      lt
        movlt   r3, r1
        ldr     r2, [r4, #T_START]      @ the start now
        cmp     r2, r6
        bne     8f
        cmp     r3, r6
        bge     3f                      @ the lever rests too high: the stock start stays
8:      cmp     r3, r2
        it      gt
        addgt   r3, r2, #1              @ up: one count at a time
        cmp.w   r1, #LOWEST
        bne     4f
        str     r3, [r4, #S_LEAST]      @ the first one
        b       4f
3:      ldr     r3, [r5, #T_START]      @ the stock start
4:      str     r3, [r4, #T_START]
        ldr     r1, [r4, #T_FULL]
        subs    r1, r3
        str     r1, [r4, #T_SPAN]
5:      mvn     r2, #SETTLE - 1         @ a new round: -SETTLE
        movs    r3, #0
6:      strd    r2, r3, [r4, #S_TICKS]
        pop.w   {r0, r1, r2, r3, r4, r5, r6, lr}
        ldr.w   pc, lever

        .balign 4
        .global POOL
POOL:
ram:               .word 0              @ RAM for the copy and the three words after it
table:             .word 0              @ the lever's table in flash
lever:             .word 0              @ the stock lever function
        .global END
END:
