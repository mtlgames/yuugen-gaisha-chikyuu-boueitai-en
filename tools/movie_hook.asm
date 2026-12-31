; Glosses and the logo card over MOVIE.STR, assembled by tools/insert.py. Subtitles are in the film (tools/film.py).
; The EXE gets a loader and two hooks in play_movie; the code and captions are read into BLOB when a movie starts.
.psx

GPU        equ 0x1F800000 ; base for GP0 (0x1810) and GPUSTAT (0x1814)
DrawSync   equ 0x8008DD2C
VSync      equ 0x80084970
mpd_read   equ 0x800150E8

.open EXE, 0x8000F800

.org LOADER
    addiu   sp, sp, -24
    sw      ra, 16(sp)
    jal     0x8001896C          ; the call this hook replaced, a0 untouched
    nop
    li      a0, 0               ; EARTH.MPD
    li      a1, SECTOR
    li      a2, SECTORS
    jal     mpd_read
    lui     a3, 0x8010
    li      v0, 1
    lui     at, 0x8010
    sw      v0, 0(at)           ; frame on screen next
    sw      v0, 4(at)           ; frame read last
    lw      ra, 16(sp)
    nop
    jr      ra
    addiu   sp, sp, 24

; the sector header's frame number (word 2), as play_movie reads it
NUMBER:
    lui     at, 0x8010
    sw      v1, 4(at)
    j       0x800184E8
    nop

.org 0x80017FA0
    jal     LOADER
.org 0x800180B8
    jal     0x80100008          ; frame, instead of VSync(0); the frame is decoded and not yet shown
.org 0x800184E0
    j       NUMBER
    lw      v1, 8(a1)
.close

.create BLOB, 0x80100000
    .word   1                   ; number of the frame that is complete now
    .word   1                   ; number read last, decoded next

; s1 = movie context (+0x28 picks the buffer), s4 = movie id
frame:
    addiu   sp, sp, -32
    sw      ra, 28(sp)
    sw      s0, 16(sp)
    sw      s2, 20(sp)
    lui     at, 0x8010
    lw      s0, 0(at)
    lw      v0, 4(at)
    nop
    sw      v0, 0(at)
    jal     DrawSync
    li      a0, 0
    lw      v0, 0x28(s1)
    li      s2, 0               ; y of the buffer in VRAM
    bnez    v0, @@buffer
    nop
    li      s2, 240
@@buffer:
    lui     t9, 0x1F80
    sll     v0, s2, 10
    lui     v1, 0xE300          ; drawing area top left
    jal     send
    or      a0, v0, v1
    addiu   v0, s2, 239
    sll     v0, v0, 10
    ori     v0, v0, 319
    lui     v1, 0xE400          ; bottom right
    jal     send
    or      a0, v0, v1
    sll     v0, s2, 11
    lui     v1, 0xE500          ; offset
    jal     send
    or      a0, v0, v1
    jal     send
    lui     a0, 0xE600          ; no mask bits
    lui     t0, hi(captions)
    addiu   t0, t0, lo(captions)
    li      t8, COUNT
@@caption:                      ; .byte movie, grey / .halfword first, last, rectangles / .word address
    lbu     v0, 0(t0)
    lhu     v1, 2(t0)
    lhu     t1, 4(t0)
    bne     v0, s4, @@next
    nop
    sltu    v0, s0, v1
    bnez    v0, @@next
    sltu    v0, t1, s0
    bnez    v0, @@next
    nop
    lbu     t4, 1(t0)           ; 0, or the ink grey of a logo card: its colours 1 (seal) and 3 (ink)
    lhu     t1, 6(t0)
    lw      t2, 8(t0)
    lui     t5, hi(colours)
    lui     v1, 0x6010
    beqz    t4, @@panel
    ori     v1, v1, 0x1010      ; the panel's near black
    sll     v0, t4, 8
    sll     v1, t4, 16
    or      v0, v0, v1
    lui     v1, 0x6000
    or      v0, v0, v1          ; green and blue at the grey
    or      v1, v0, t4
    sw      v1, lo(colours+12)(t5)
    ori     v1, v0, 0xF0        ; red stays at 240
@@panel:
    sw      v1, lo(colours+4)(t5)
@@rect:                        ; x:9 y:8 width:9 height:4 colour:2
    lw      t3, 0(t2)
    addiu   t2, t2, 4
    srl     v0, t3, 30
    sll     v0, v0, 2
    lui     v1, hi(colours)
    addu    v1, v1, v0
    lw      a0, lo(colours)(v1)
    andi    v0, t3, 511
    srl     v1, t3, 9
    andi    v1, v1, 255
    sll     v1, v1, 16
    or      a1, v0, v1          ; y << 16 | x
    srl     v0, t3, 17
    andi    v0, v0, 511
    srl     v1, t3, 26
    andi    v1, v1, 15
    sll     v1, v1, 16
    jal     send                ; waits once, before the command word
    or      a2, v0, v1          ; height << 16 | width
    sw      a1, 0x1810(t9)
    sw      a2, 0x1810(t9)
    addiu   t1, t1, -1
    bnez    t1, @@rect
    nop
@@next:
    addiu   t8, t8, -1
    bnez    t8, @@caption
    addiu   t0, t0, 12
    lw      ra, 28(sp)
    lw      s0, 16(sp)
    lw      s2, 20(sp)
    addiu   sp, sp, 32
    j       VSync
    li      a0, 0

; a0 -> GP0 once the GPU takes a command word; t9 = 0x1F800000
send:
    lw      t4, 0x1814(t9)
    lui     t5, 0x0400
    and     t4, t4, t5
    beqz    t4, send
    nop
    jr      ra
    sw      a0, 0x1810(t9)

colours:                        ; flat rectangle: black, the panel's near black (or the seal), white, the logo's ink
    .word   0x60000000, 0x60101010, 0x60FFFFFF, 0x60000000
captions:
    .incbin CAPFILE
.close
