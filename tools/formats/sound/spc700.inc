; SPC700 I/O ports and S-DSP register numbers (hardware, not specific to this game).

; ---- I/O ports ($00F0-$00FF)
TEST    = $F0
CONTROL = $F1           ; bit 0-2 timer enables, bit 4/5 clear input ports 0-1 / 2-3, bit 7 IPL ROM
DSPADDR = $F2
DSPDATA = $F3
CPUIO0  = $F4           ; the four ports the 65816 sees as APUIO0-3 ($2140-$2143)
CPUIO1  = $F5
CPUIO2  = $F6
CPUIO3  = $F7
T0DIV   = $FA           ; timer 0 divider (8000 Hz base)
T1DIV   = $FB           ; timer 1 divider (8000 Hz base)
T2DIV   = $FC           ; timer 2 divider (64000 Hz base)
T0OUT   = $FD           ; timer counters, cleared when read
T1OUT   = $FE
T2OUT   = $FF

; ---- S-DSP registers: per voice (add voice * $10)
DSP_VOLL   = $00
DSP_VOLR   = $01
DSP_PITCHL = $02
DSP_PITCHH = $03
DSP_SRCN   = $04
DSP_ADSR1  = $05
DSP_ADSR2  = $06
DSP_GAIN   = $07
DSP_ENVX   = $08
DSP_OUTX   = $09
DSP_FIR    = $0F        ; echo FIR coefficient C0..C7 (add n * $10)

; ---- S-DSP registers: global
DSP_MVOLL = $0C
DSP_MVOLR = $1C
DSP_EVOLL = $2C
DSP_EVOLR = $3C
DSP_KON   = $4C
DSP_KOF   = $5C
DSP_FLG   = $6C
DSP_ENDX  = $7C
DSP_EFB   = $0D
DSP_PMON  = $2D
DSP_NON   = $3D
DSP_EON   = $4D
DSP_DIR   = $5D
DSP_ESA   = $6D
DSP_EDL   = $7D

FLG_ECHO_OFF = $20      ; FLG bit 5: echo buffer writes disabled
