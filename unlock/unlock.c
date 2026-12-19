/*
 * Key-sequence unlock for Bafang M600 firmware CRX10NC4818i132046.7 and
 * M500 firmware CRX10NC4813i142015.8 (same code base; build.sh passes the
 * per-firmware addresses as -D options, see targets below).
 *
 * Boot state (locked): speed limit = the value configured over CAN,
 *                      throttle fades out from CFG.thr_cap (default and maximum 4.0 km/h).
 * Unlocked:            pedal assist and throttle run to CFG.unlocked_limit
 *                      (default 99.0 km/h, a safety cap against wheel spin).
 * Toggle:              enter the code stored in CFG (u = one level up, d = one
 *                      level down; default uuuudddduuuudddd) one press at a
 *                      time, with no pause of CFG.idle_frames (default 30 =
 *                      3 s) or more between presses. Start from a level that
 *                      leaves room for the code's up and down runs (default
 *                      code on a 0-5 display: level 0 or 1).
 *
 * All addresses below were found by reversing these builds (see the write-up).
 * Nothing here has been tested on hardware.
 *
 * New family (2.0, -DNF; M560 F801 1.5, M510 FC 3.0 F803 82.4, GD32F303): the same
 * code and toggle, other hooks (see the NF section at the end). Limits and speeds are
 * in 0.01 km/h there; CFG keeps 0.1 km/h.
 */
#include <stdint.h>

/* Third slot of a 3-slot object pool at 0x200024D4 (0x28 bytes each, allocator
 * 0x9EFC). Only two objects are ever created, so this slot is zeroed by the
 * startup code and never touched by the firmware. */
#ifndef VARS_ADDR
#define VARS_ADDR 0x20002524u
#endif

struct vars {
    uint8_t unlocked;      /* 0 = locked (boot), 1 = unlocked */
    uint8_t count;         /* presses in hist since the last reset (max 16) */
    uint8_t last;          /* last level index seen, 0xFF = unknown/walk */
    uint8_t idle;          /* 0x6300 frames since the level last changed */
    uint8_t thr_override;  /* set while the throttle path runs the speed taper */
    uint8_t pad;
    uint16_t hist;         /* last presses, newest in bit 0: 1 = up, 0 = down */
};
#define V (*(volatile struct vars *)VARS_ADDR)

/* Patched by bafangpatch.py. Must stay at the start of the blob. */
struct cfg {
    uint32_t magic;        /* "ULK3" (v2 adds unlocked_limit, v3 the u/d code) */
    uint16_t thr_cap;      /* throttle speed limit when locked, 0.1 km/h */
    uint8_t  code_len;     /* presses in the code, 4..16 */
    uint8_t  idle_frames;  /* sequence resets after this many frames without a press */
    uint16_t unlocked_limit; /* speed limit when unlocked, 0.1 km/h (max 3000) */
    uint16_t code_bits;    /* the code, last press in bit 0: 1 = up, 0 = down */
};
__attribute__((section(".cfg"), used))
const volatile struct cfg CFG = { 0x334B4C55u, 50, 16, 30, 990, 0xF0F0 };  /* uuuudddduuuudddd */

#ifndef NF
typedef int (*taper_fn)(void *ride, int demand, int mode);
#ifndef TAPER_FN
#define TAPER_FN 0x151A1                /* M600 46.7; M500 15.8: 0x15459 */
#endif
#define ORIG_TAPER ((taper_fn)TAPER_FN)  /* speed taper, Thumb */
#endif

/* 0x6300 byte 1 codes per level, as the display sends them (tables in the
 * display firmware at 0x08019ACC / 0x08019AD0 / 0x08019AD6). */
static const uint8_t lv3[] = { 0x00, 0x0C, 0x02, 0x03 };
static const uint8_t lv5[] = { 0x00, 0x0B, 0x0D, 0x15, 0x17, 0x03 };
static const uint8_t lv9[] = { 0x00, 0x01, 0x0B, 0x0C, 0x0D, 0x02, 0x15, 0x16, 0x17, 0x03 };

static unsigned level_index(unsigned code, unsigned gears)
{
    const uint8_t *t;
    unsigned n;
    switch (gears) {
    case 3: t = lv3; n = sizeof lv3; break;
    case 5: t = lv5; n = sizeof lv5; break;
    case 9: t = lv9; n = sizeof lv9; break;
    default: return 0xFF;
    }
    for (unsigned i = 0; i < n; i++)
        if (t[i] == code)
            return i;
    return 0xFF;            /* walk (0x06) or unknown */
}

/* Called for every 0x6300 frame from the display (about every 100 ms).
 * Each change of exactly one level is a press (up or down). The last presses
 * are kept in V.hist; when the newest CFG.code_len presses equal the code, the
 * unlock state toggles. A pause, walk mode, or a jump of more than one level
 * starts over. */
void seq_feed(unsigned code, unsigned byte0)
{
    unsigned n = level_index(code & 0xFF, byte0 & 0x0F);
    unsigned last = V.last;

    if (n == last) {
        if (V.idle < CFG.idle_frames)
            V.idle++;
        else
            V.count = 0;
        return;
    }

    V.idle = 0;
    V.last = n;

    int d = (int)n - (int)last;
    if (n == 0xFF || last == 0xFF || (d != 1 && d != -1)) {
        V.count = 0;
        return;
    }

    unsigned len = CFG.code_len;
    unsigned mask = (1u << len) - 1;
    unsigned h = ((unsigned)V.hist << 1) | (d == 1);
    unsigned c = V.count < 16 ? V.count + 1 : 16;
    if (c >= len && (h & mask) == CFG.code_bits) {
        V.unlocked ^= 1;
        c = 0;
    }
    V.hist = (uint16_t)h;
    V.count = (uint8_t)c;
}

#ifndef NF
/* Replaces the speed-limit getter at 0x995A (only caller: the speed taper). */
uint32_t speed_limit_get(const uint8_t *spd)
{
    uint32_t lim = *(const volatile uint16_t *)(spd + 0x4A);
    if (V.unlocked)
        return CFG.unlocked_limit;   /* the taper math is signed 16-bit: keep it well below 3276 */
    if (V.thr_override && lim > CFG.thr_cap)
        lim = CFG.thr_cap;
    return lim;
}

/* Replaces the speed-taper call in the throttle ride mode (0x14E34). */
int thr_taper(void *ride, int demand, int mode)
{
    V.thr_override = V.unlocked ? 0 : 1;
    int r = ORIG_TAPER(ride, demand, mode);
    V.thr_override = 0;
    return r;
}

/* Locked: above the end of the throttle fade, ignore the throttle so pedal
 * assist keeps working while the lever is held. speed in 0.1 km/h. */
int thr_allowed(int speed)
{
    return V.unlocked || speed < (int)CFG.thr_cap + 20;
}
#else /* NF */

/* New family. RAM is the same in both builds: the speed-limit struct (+0x26 pedal limit,
 * +0x28 throttle limit, set from the saved settings and by a BESST 0x3203 write), and the
 * wheel speed and throttle demand the drive-mode choice reads (it compares that speed with
 * the walk limit and the throttle's minimum start speed; the taper gets a copy of it). */
#define LIM_PEDAL (*(volatile uint16_t *)(LIMITS_ADDR + 0x26))
#define LIM_THR   (*(volatile uint16_t *)(LIMITS_ADDR + 0x28))
#define SPEED     (*(volatile uint16_t *)SPEED_ADDR)
#define THR_DEMAND (*(volatile uint16_t *)THR_ADDR)

typedef uint32_t (*fn4)(uint32_t, uint32_t, uint32_t, uint32_t);
#define ORIG_INIT  ((fn4)INIT_FN)       /* main's first call: hardware and settings set-up */
#define ORIG_TAPER ((fn4)TAPER_FN)      /* speed taper: picks the limit for the drive mode */
#define ORIG_ARB   ((fn4)ARB_FN)        /* drive-mode choice: walk, throttle, pedal, idle */
#define ORIG_WRITE ((fn4)WRITE_FN)      /* copies a received write frame into its service buffer */

/* Replaces main's first call. RAM above the stack is not cleared at start-up, so the
 * state starts locked here, on every reset. */
uint32_t nf_boot(uint32_t a, uint32_t b, uint32_t c, uint32_t d)
{
    volatile uint32_t *v = (volatile uint32_t *)VARS_ADDR;
    v[0] = 0;
    v[1] = 0;
    V.last = 0xFF;
    return ORIG_INIT(a, b, c, d);
}

/* Replaces the call of the write-frame copy in the receive dispatcher. In: a = the
 * dispatcher's frame context; at +5 a pointer to the frame: code (16 bits), two bytes,
 * the data length, then the data. A display level frame (0x6300) feeds the toggle. */
uint32_t nf_write(uint32_t a, uint32_t b, uint32_t c, uint32_t d)
{
    const volatile uint8_t *x = (const volatile uint8_t *)a;
    const volatile uint8_t *f = (const volatile uint8_t *)(x[5] | x[6] << 8 | x[7] << 16
                                                           | (uint32_t)x[8] << 24);
    unsigned code = f[0] | f[1] << 8, n = f[4], b0 = f[5], b1 = f[6];
    uint32_t r = ORIG_WRITE(a, b, c, d);
    if (code == 0x6300 && n >= 2)
        seq_feed(b1, b0);
    return r;
}

/* Replaces the call of the speed taper (every 10 ms). Unlocked: pedal and throttle run to
 * CFG.unlocked_limit (each level's speed % still applies). Locked: the throttle runs to at
 * most CFG.thr_cap. The saved limits are put back right after, so BESST and the settings
 * never see the change (the receive path runs in the same loop, never during the taper). */
uint32_t nf_taper(uint32_t a, uint32_t b, uint32_t c, uint32_t d)
{
    uint16_t p = LIM_PEDAL, t = LIM_THR;
    unsigned cap = CFG.thr_cap * 10u;
    if (V.unlocked) {
        LIM_PEDAL = (uint16_t)(CFG.unlocked_limit * 10u);
        LIM_THR = (uint16_t)(CFG.unlocked_limit * 10u);
    } else if (t > cap) {
        LIM_THR = (uint16_t)cap;
    }
    uint32_t r = ORIG_TAPER(a, b, c, d);
    LIM_PEDAL = p;
    LIM_THR = t;
    return r;
}

/* Replaces the call of the drive-mode choice (every 1 ms). Locked, from 2 km/h above
 * CFG.thr_cap: the throttle is hidden from it, so pedal assist keeps working while the
 * lever is held and the throttle gives nothing from there (EU start-up assistance). */
uint32_t nf_arbiter(uint32_t a, uint32_t b, uint32_t c, uint32_t d)
{
    if (V.unlocked || SPEED < CFG.thr_cap * 10u + 200u)
        return ORIG_ARB(a, b, c, d);
    uint16_t t = THR_DEMAND;
    THR_DEMAND = 0;
    uint32_t r = ORIG_ARB(a, b, c, d);
    THR_DEMAND = t;
    return r;
}
#endif /* NF */
