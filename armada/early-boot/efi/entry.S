/* AArch64 diagnostic handoff from an identity-mapped EFI image. */
.text
.p2align 2
.globl opd_identity
opd_identity:
    mrs x1, CurrentEL
    cmp x1, #8
    b.eq 2f
    cmp x1, #4
    b.ne 4f
    mrs x1, sctlr_el1
    tbz x1, #0, 3f
    at s1e1r, x0
    b 1f
2:
    mrs x1, sctlr_el2
    tbz x1, #0, 3f
    at s1e2r, x0
1:
    isb
    mrs x1, par_el1
    tbnz x1, #0, 4f
    lsr x1, x1, #12
    lsr x0, x0, #12
    and x1, x1, #0xffffffffff
    cmp x1, x0
    cset w0, eq
    ret
3:
    mov w0, #1
    ret
4:
    mov w0, #0
    ret

.p2align 2
.globl opd_native_enter
.globl opd_native_enter_end
opd_native_enter:
    mov x4, x0
    mov x0, x1
    mov x1, xzr
    mov x2, xzr
    mov x3, xzr
    msr daifset, #0xf
    dsb sy
    ic iallu
    dsb sy
    isb
    mrs x5, CurrentEL
    cmp x5, #8
    b.eq 1f
    mrs x5, sctlr_el1
    bic x5, x5, #1
    bic x5, x5, #4
    msr sctlr_el1, x5
    isb
    br x4
1:
    mrs x5, sctlr_el2
    bic x5, x5, #1
    bic x5, x5, #4
    msr sctlr_el2, x5
    isb
    br x4
opd_native_enter_end:
