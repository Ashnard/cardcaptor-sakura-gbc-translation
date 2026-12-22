; Proportional text drawer. Replaces the 8x8 fixed drawer for dialogue only.
; PX = pixel x in the line, PART = ink of the unfinished tile, SLOTS = 4 tile buffers
; that the game's own VBlank queue ($C079..) copies to VRAM.
VwfDraw:
    ld a,[$c0a7]
    and a
    ret z
    bit 2,a
    jr z,Draw
    res 2,a
    ld [$c0a7],a
    and $68              ; new line, new page, or scene wait (F8, always at a page start)?
    ret z
    xor a
    ld [PX],a
ClearPart:
    ld hl,PART
    ld b,8
    xor a
clr:
    ld [hl+],a
    dec b
    jr nz,clr
    ret
Draw:
    ld a,[$c0aa]
    cp $e0
    jr c,glyph
    and $0f              ; $E0+n: jump to tile column n
    swap a
    srl a
    ld [PX],a
    jr ClearPart
glyph:
    ld c,a
    ld a,[$7fff]
    push af
    ld a,FONTBANK
    call $0345
    ld b,0
    ld hl,WIDTHS
    add hl,bc
    ld a,[hl]
    ld [WID],a
    ld l,c
    ld h,b
    add hl,hl
    add hl,hl
    add hl,hl
    ld de,GLYPHS
    add hl,de
    ld d,h
    ld e,l               ; de = glyph rows
    ld a,[$c079]
    and 3
    swap a
    srl a
    ld c,a
    ld b,0
    ld hl,SLOTS
    add hl,bc            ; hl = first tile buffer
    xor a
row:
    ld [ROW],a
    ld a,[de]
    inc de
    push de
    ld d,a
    ld e,0
    ld a,[PX]
    and 7
    jr z,noshift
    ld b,a
sh:
    srl d
    rr e
    dec b
    jr nz,sh
noshift:
    ld a,[ROW]
    ld c,a
    ld b,0
    push hl
    ld hl,PART
    add hl,bc
    ld a,[hl]
    or d
    ld d,a               ; d = finished tile row, e = spill
    ld a,[WID]
    ld b,a
    ld a,[PX]
    and 7
    add a,b
    cp 8
    ld a,d
    jr c,keep
    ld a,e
keep:
    ld [hl],a
    pop hl
    ld a,d
    cpl
    ld [hl],a
    push hl
    ld bc,8
    add hl,bc            ; second buffer (wraps after the 4th)
    ld a,l
    cp SLOTEND
    jr c,nowrap
    sub 32
    ld l,a
nowrap:
    ld a,e
    cpl
    ld [hl],a
    pop hl
    inc hl
    pop de
    ld a,[ROW]
    inc a
    cp 8
    jr nz,row
    pop af
    call $0345
    ld a,[PX]
    srl a
    srl a
    srl a
    ld d,a               ; d = tile column
    call Queue
    ld a,[WID]
    ld b,a
    ld a,[PX]
    and 7
    add a,b
    cp 9
    jr c,adv
    inc d
    call Queue
adv:
    ld a,[WID]
    ld b,a
    ld a,[PX]
    add a,b
    ld [PX],a
    ret
Queue:                   ; queue the next tile buffer for column d
    ld a,d
    cp 16
    ret nc
    ld a,[$c079]
    and 3
    ld c,a
    add a,a
    add a,a
    add a,$7a
    ld l,a
    ld h,$c0
    ld a,d
    swap a
    ld [hl+],a
    ld a,[$c115]
    add a,$95
    ld [hl+],a
    ld a,c
    add a,a
    add a,a
    add a,a
    add a,SLOTLO
    ld [hl+],a
    ld a,SLOTHI
    ld [hl],a
    ld hl,$c079
    inc [hl]
    ret
