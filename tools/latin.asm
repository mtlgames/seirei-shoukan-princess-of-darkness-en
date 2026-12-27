; Font and reader for the three overlays. Assemble in the staging folder.
.psx
.open overlay, 0x8001f800

; Reuse the BIOS glyph lookup and its private conversion tables/code.
; font_index takes an unsigned byte in a0 and returns the advance in v0
; and row address in t0. Unsupported bytes get a question mark.
.org lookup
.area 0x708
unpack_glyph:
    move t5,ra
    jal font_index
    nop
    la v0,bitmap
    move t1,v0
    sw zero,0(t1)
    addiu t2,zero,11
row_loop:
    lbu t3,0(t0)
    addiu t0,t0,1
    sh t3,4(t1)
    addiu t2,t2,-1
    bnez t2,row_loop
    addiu t1,t1,2
    sh zero,4(t1)
    jr t5
    sh zero,6(t1)

font_index:
    addiu t0,a0,-32
    sltiu t1,t0,95
    bnez t1,index_ok
    nop
    addiu t0,zero,31
index_ok:
    sll t1,t0,1
    addu t0,t0,t1
    sll t0,t0,2
    la t1,font
    addu t0,t0,t1
    lbu v0,0(t0)
    jr ra
    addiu t0,t0,1
bitmap:
    .fill 32
font:
    .incbin "latin.bin"
.if visual
    .align 4
rows:
    .fill 192
.endif
.endarea

.if visual
; VISUAL: feed the same 15-row image into the game's glyph packer.
.org 0x80038a68
    lbu a0,0(a0)
    jal unpack_glyph
    nop
    j 0x80038b1c
    move a0,v0
; Treat '~' as printable. The caller passes text as a %s argument.
.org 0x80039244
    j 0x80039274
    nop
; Space uses the same advance table without taking a sprite.
.org 0x80039218
    beq v1,v0,0x80039324
.org 0x80039324
    lbu a0,0(s0)
    jal font_index
    nop
    j 0x80039354
    addu s1,s1,v0

; MSG text has bit 7 set. Leave command pairs (including CR LF) alone.
; Lines are pixel-wrapped at build time. Keep space for LF and NUL.
.org 0x80030044
.area 0xb4
    lbu a1,0(v0)
    addiu v1,v0,1
    sb a1,0x10(sp)
    andi a0,a1,0x80
    bnez a0,consumed
    move a0,zero
    lbu a0,1(v0)
    addiu v1,v1,1
consumed:
    sw v1,0xc4(gp)
    lw v1,0xc0(gp)
    lbu v0,0xb0(gp)
    addiu v1,v1,1
    addiu v0,v0,1
    sw v1,0xc0(gp)
    sb v0,0xb0(gp)
    sb zero,0x12(sp)
    j 0x800300f8
    sb a0,0x11(sp)
print_byte:
    andi v0,v0,0x7f
    j 0x80030390
    sb v0,0x10(sp)
; The old renderer copied several completed rows with sprintf(dst,src).
; A literal percent sign in English must not consume a stack argument.
copy_line:
    lbu v0,0(a1)
    addiu a1,a1,1
    sb v0,0(a0)
    bnez v0,copy_line
    addiu a0,a0,1
    jr ra
    nop
.endarea
.org 0x8002a374
    jal copy_line
.org 0x80030028
    jal copy_line
.org 0x80030188
    jal copy_line
.org 0x80030198
    jal copy_line
.org 0x80030318
    andi v1,v0,0x80
    bnez v1,print_byte
    nop
; During fast forward test the first byte only (the second can now be zero).
.org 0x800303d0
    nop
.org 0x80030120
    sltiu v0,v0,64
; After a command on a line of its own (a voice clip between two lines of one
; window) the reader steps back a row and fakes a full line, so its CR LF adds no
; LF. A full line was 16 columns, now 64: with the old 15 each such line left a
; blank row, and the last row of the next text fell out of the window.
.org 0x80030380
    addiu v0,zero,63
.org 0x80030150
    sll a0,a0,6
.org 0x800303a0
    sll v0,v0,6
.org 0x8002ff7c
    la s0,rows
.org 0x8002ff90
    addiu a2,zero,64
    addiu a0,s0,64
.org 0x8002ffa0
    addiu a2,zero,64
    addiu a0,s0,128
.org 0x8002ffb0
    addiu a2,zero,64
.org 0x8003013c
    lui v0,hi(rows)
.org 0x80030144
    addiu s1,v0,lo(rows)
.org 0x80030184
    addiu s0,s1,64
.org 0x80030194
    addiu s0,s1,128
.org 0x800301ac
    addiu a2,zero,64
.org 0x800301ec
    la s0,rows
.org 0x80030200
    addiu a2,zero,64
    addiu a0,s0,64
.org 0x80030210
    addiu a2,zero,64
    addiu a0,s0,128
.org 0x80030220
    addiu a2,zero,64
.org 0x80030288
    la s0,rows
.org 0x80030298
    addiu a2,zero,64
.org 0x800302a4
    addiu a0,s0,64
.org 0x800302b0
    addiu a2,zero,64
    addiu a0,s0,128
.org 0x800302c0
    addiu a2,zero,64
.org 0x80030398
    la a0,rows
.org 0x800303ec
    la s0,rows
.org 0x80030404
    addiu a1,s0,64
.org 0x80030410
    addiu a1,s0,128
; Both sides of after-battle talk reveal bytes from stack buffers.
; Test the next byte, not the second byte of the next SJIS pair.
.org 0x8002b718
    addiu s2,s2,1
.org 0x8002b74c
    lbu v0,0x48(v0)
.org 0x8002b75c
    addiu s2,s2,-1
.org 0x8002c0b0
    addiu s2,s2,1
.org 0x8002c0f4
    lbu v0,0x148(v0)
.org 0x8002c104
    addiu s2,s2,-1
.else
; MAIN and CAMP: preserve the texture cache and ~cRGB colour changes.
; Use ASCII keys and stash the advance even on a cache hit.
.org draw+0xa0
    lbu v1,0(s0)
    addiu v0,zero,0x63
    bne v1,v0,draw+0xf0
    nop
    lbu v0,1(s0)
    addiu s0,s0,2
.org draw+0x11c
    jal font_index
    nop
    j draw+0x160
    sw v0,0x34(sp)
.org draw+0x1a0
    lw v1,0x34(sp)

; Window sizing returns 16px cells, rounded up from the longest line.
.org draw+0x378
.area 0x108
    move t6,ra
    move t7,a0
    move a3,zero
    move t8,zero
    move t9,zero
measure:
    lbu a0,0(t7)
    addiu t7,t7,1
    beqz a0,finish_line
    addiu v0,zero,10
    beq a0,v0,finish_line
    addiu v0,zero,126
    bne a0,v0,letter
    nop
    lbu v1,0(t7)
    addiu v0,zero,99
    bne v1,v0,letter
    nop
    b measure
    addiu t7,t7,4
letter:
    jal font_index
    nop
    b measure
    addu a3,a3,v0
finish_line:
    slt v0,t8,a3
    beqz v0,keep_width
    nop
    move t8,a3
keep_width:
    beqz a0,measured
    move a3,zero
    b measure
    addiu t9,t9,1
measured:
    move v1,t8
    addiu t8,t8,15
    beqz a1,no_width
    srl t8,t8,4
    sw t8,0(a1)
no_width:
    beqz a2,done
    srl v0,v1,1
    sw t9,0(a2)
done:
    addiu a0,zero,158
    jr t6
    subu v0,a0,v0
.endarea
; The message window's x was set by hand for each Japanese text. The sizing
; routine also returns the width in pixels (v1) and the x that centres a window
; of that width + 3 on the screen (v0): use both.
.org draw+0x534
    nop
.org draw+0x53c
    sh v0,4(a2)
.org draw+0x548
    nop
.endif
.close
