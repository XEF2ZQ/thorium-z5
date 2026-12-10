	.def	@feat.00;
	.scl	3;
	.type	0;
	.endef
	.globl	@feat.00
@feat.00 = 0
	.intel_syntax noprefix
	.file	"kernels.c"
	.def	k_saxpy_w512;
	.scl	2;
	.type	32;
	.endef
	.section	.rdata,"dr"
	.p2align	6, 0x0                          # -- Begin function k_saxpy_w512
.LCPI0_0:
	.quad	8                               # 0x8
	.quad	9                               # 0x9
	.quad	10                              # 0xa
	.quad	11                              # 0xb
	.quad	12                              # 0xc
	.quad	13                              # 0xd
	.quad	14                              # 0xe
	.quad	15                              # 0xf
.LCPI0_1:
	.quad	0                               # 0x0
	.quad	1                               # 0x1
	.quad	2                               # 0x2
	.quad	3                               # 0x3
	.quad	4                               # 0x4
	.quad	5                               # 0x5
	.quad	6                               # 0x6
	.quad	7                               # 0x7
	.globl	__real@0000000000000010
	.section	.rdata,"dr",discard,__real@0000000000000010
	.p2align	3, 0x0
__real@0000000000000010:
	.quad	16                              # 0x10
	.section	.text,"xr",one_only,k_saxpy_w512,unique,0
	.globl	k_saxpy_w512
	.p2align	4
k_saxpy_w512:                           # @k_saxpy_w512
# %bb.0:
	test	r9, r9
	je	.LBB0_3
# %bb.1:
	vbroadcastss	zmm1, xmm2
	vmovdqa64	zmm2, zmmword ptr [rip + .LCPI0_0] # zmm2 = [8,9,10,11,12,13,14,15]
	vmovdqa64	zmm3, zmmword ptr [rip + .LCPI0_1] # zmm3 = [0,1,2,3,4,5,6,7]
	vpbroadcastq	zmm4, qword ptr [rip + __real@0000000000000010] # zmm4 = [16,16,16,16,16,16,16,16]
	lea	rax, [r9 + 15]
	dec	r9
	xor	r8d, r8d
	and	rax, -16
	vpbroadcastq	zmm0, r9
	.p2align	4
.LBB0_2:                                # =>This Inner Loop Header: Depth=1
	vpcmpleuq	k0, zmm3, zmm0
	vpcmpleuq	k1, zmm2, zmm0
	vpaddq	zmm3, zmm3, zmm4
	vpaddq	zmm2, zmm2, zmm4
	kunpckbw	k1, k1, k0
	vmovups	zmm5 {k1} {z}, zmmword ptr [rdx + 4*r8]
	vmovups	zmm16 {k1} {z}, zmmword ptr [rcx + 4*r8]
	vfmadd231ps	zmm16, zmm1, zmm5       # zmm16 = (zmm1 * zmm5) + zmm16
	vmovups	zmmword ptr [rcx + 4*r8] {k1}, zmm16
	add	r8, 16
	cmp	rax, r8
	jne	.LBB0_2
.LBB0_3:
	vzeroupper
	ret
                                        # -- End function
	.def	k_sum_u32_w512;
	.scl	2;
	.type	32;
	.endef
	.section	.rdata,"dr"
	.p2align	6, 0x0                          # -- Begin function k_sum_u32_w512
.LCPI1_0:
	.quad	8                               # 0x8
	.quad	9                               # 0x9
	.quad	10                              # 0xa
	.quad	11                              # 0xb
	.quad	12                              # 0xc
	.quad	13                              # 0xd
	.quad	14                              # 0xe
	.quad	15                              # 0xf
.LCPI1_1:
	.quad	0                               # 0x0
	.quad	1                               # 0x1
	.quad	2                               # 0x2
	.quad	3                               # 0x3
	.quad	4                               # 0x4
	.quad	5                               # 0x5
	.quad	6                               # 0x6
	.quad	7                               # 0x7
	.section	.text,"xr",one_only,k_sum_u32_w512,unique,1
	.globl	k_sum_u32_w512
	.p2align	4
k_sum_u32_w512:                         # @k_sum_u32_w512
# %bb.0:
	test	rdx, rdx
	je	.LBB1_1
# %bb.2:
	vmovdqa64	zmm1, zmmword ptr [rip + .LCPI1_0] # zmm1 = [8,9,10,11,12,13,14,15]
	vmovdqa64	zmm2, zmmword ptr [rip + .LCPI1_1] # zmm2 = [0,1,2,3,4,5,6,7]
	vpbroadcastq	zmm4, qword ptr [rip + __real@0000000000000010] # zmm4 = [16,16,16,16,16,16,16,16]
	lea	rax, [rdx + 15]
	dec	rdx
	vpxor	xmm3, xmm3, xmm3
	vpbroadcastq	zmm0, rdx
	and	rax, -16
	xor	edx, edx
	.p2align	4
.LBB1_3:                                # =>This Inner Loop Header: Depth=1
	vpcmpleuq	k0, zmm2, zmm0
	vpcmpleuq	k1, zmm1, zmm0
	vmovdqa64	zmm5, zmm3
	vpaddq	zmm2, zmm2, zmm4
	vpaddq	zmm1, zmm1, zmm4
	kunpckbw	k1, k1, k0
	vmovdqu32	zmm3 {k1} {z}, zmmword ptr [rcx + 4*rdx]
	add	rdx, 16
	vpsrld	zmm16, zmm3, 3
	vpxord	zmm3, zmm16, zmm3
	vpaddd	zmm3, zmm3, zmm5
	cmp	rax, rdx
	jne	.LBB1_3
# %bb.4:
	vmovdqa32	zmm5 {k1}, zmm3
	vextracti64x4	ymm0, zmm5, 1
	vpaddd	zmm0, zmm5, zmm0
	vextracti128	xmm1, ymm0, 1
	vpaddd	xmm0, xmm0, xmm1
	vpshufd	xmm1, xmm0, 238                 # xmm1 = xmm0[2,3,2,3]
	vpaddd	xmm0, xmm0, xmm1
	vpshufd	xmm1, xmm0, 85                  # xmm1 = xmm0[1,1,1,1]
	vpaddd	xmm0, xmm0, xmm1
	vmovd	eax, xmm0
	vzeroupper
	ret
.LBB1_1:
	xor	eax, eax
	ret
                                        # -- End function
	.def	k_count_u8_w512;
	.scl	2;
	.type	32;
	.endef
	.section	.rdata,"dr"
	.p2align	6, 0x0                          # -- Begin function k_count_u8_w512
.LCPI2_0:
	.quad	8                               # 0x8
	.quad	9                               # 0x9
	.quad	10                              # 0xa
	.quad	11                              # 0xb
	.quad	12                              # 0xc
	.quad	13                              # 0xd
	.quad	14                              # 0xe
	.quad	15                              # 0xf
.LCPI2_1:
	.quad	0                               # 0x0
	.quad	1                               # 0x1
	.quad	2                               # 0x2
	.quad	3                               # 0x3
	.quad	4                               # 0x4
	.quad	5                               # 0x5
	.quad	6                               # 0x6
	.quad	7                               # 0x7
	.section	.text,"xr",one_only,k_count_u8_w512,unique,2
	.globl	k_count_u8_w512
	.p2align	4
k_count_u8_w512:                        # @k_count_u8_w512
# %bb.0:
                                        # kill: def $dl killed $dl def $edx
	test	r8, r8
	je	.LBB2_1
# %bb.2:
	vmovdqa64	zmm2, zmmword ptr [rip + .LCPI2_0] # zmm2 = [8,9,10,11,12,13,14,15]
	vmovdqa64	zmm3, zmmword ptr [rip + .LCPI2_1] # zmm3 = [0,1,2,3,4,5,6,7]
	vpbroadcastq	zmm5, qword ptr [rip + __real@0000000000000010] # zmm5 = [16,16,16,16,16,16,16,16]
	lea	rax, [r8 + 15]
	dec	r8
	vpbroadcastb	xmm1, edx
	vpxor	xmm4, xmm4, xmm4
	xor	edx, edx
	and	rax, -16
	vpbroadcastq	zmm0, r8
	.p2align	4
.LBB2_3:                                # =>This Inner Loop Header: Depth=1
	vpcmpleuq	k0, zmm3, zmm0
	vpcmpleuq	k1, zmm2, zmm0
	vmovdqa64	zmm16, zmm4
	vpaddq	zmm3, zmm3, zmm5
	vpaddq	zmm2, zmm2, zmm5
	kunpckbw	k1, k1, k0
	vmovdqu8	xmm4 {k1} {z}, xmmword ptr [rcx + rdx]
	add	rdx, 16
	vpcmpeqb	k0, xmm4, xmm1
	vpmovm2d	zmm4, k0
	vpsubd	zmm4, zmm16, zmm4
	cmp	rax, rdx
	jne	.LBB2_3
# %bb.4:
	vmovdqa32	zmm16 {k1}, zmm4
	vextracti64x4	ymm0, zmm16, 1
	vpaddd	zmm0, zmm16, zmm0
	vextracti128	xmm1, ymm0, 1
	vpaddd	xmm0, xmm0, xmm1
	vpshufd	xmm1, xmm0, 238                 # xmm1 = xmm0[2,3,2,3]
	vpaddd	xmm0, xmm0, xmm1
	vpshufd	xmm1, xmm0, 85                  # xmm1 = xmm0[1,1,1,1]
	vpaddd	xmm0, xmm0, xmm1
	vmovd	eax, xmm0
	vzeroupper
	ret
.LBB2_1:
	xor	eax, eax
	ret
                                        # -- End function
	.def	k_blend_u8_w512;
	.scl	2;
	.type	32;
	.endef
	.section	.rdata,"dr"
	.p2align	6, 0x0                          # -- Begin function k_blend_u8_w512
.LCPI3_0:
	.quad	24                              # 0x18
	.quad	25                              # 0x19
	.quad	26                              # 0x1a
	.quad	27                              # 0x1b
	.quad	28                              # 0x1c
	.quad	29                              # 0x1d
	.quad	30                              # 0x1e
	.quad	31                              # 0x1f
.LCPI3_1:
	.quad	16                              # 0x10
	.quad	17                              # 0x11
	.quad	18                              # 0x12
	.quad	19                              # 0x13
	.quad	20                              # 0x14
	.quad	21                              # 0x15
	.quad	22                              # 0x16
	.quad	23                              # 0x17
.LCPI3_2:
	.quad	8                               # 0x8
	.quad	9                               # 0x9
	.quad	10                              # 0xa
	.quad	11                              # 0xb
	.quad	12                              # 0xc
	.quad	13                              # 0xd
	.quad	14                              # 0xe
	.quad	15                              # 0xf
.LCPI3_3:
	.quad	0                               # 0x0
	.quad	1                               # 0x1
	.quad	2                               # 0x2
	.quad	3                               # 0x3
	.quad	4                               # 0x4
	.quad	5                               # 0x5
	.quad	6                               # 0x6
	.quad	7                               # 0x7
.LCPI3_4:
	.short	128                             # 0x80
	.short	128                             # 0x80
	.short	128                             # 0x80
	.short	128                             # 0x80
	.short	128                             # 0x80
	.short	128                             # 0x80
	.short	128                             # 0x80
	.short	128                             # 0x80
	.short	128                             # 0x80
	.short	128                             # 0x80
	.short	128                             # 0x80
	.short	128                             # 0x80
	.short	128                             # 0x80
	.short	128                             # 0x80
	.short	128                             # 0x80
	.short	128                             # 0x80
	.short	128                             # 0x80
	.short	128                             # 0x80
	.short	128                             # 0x80
	.short	128                             # 0x80
	.short	128                             # 0x80
	.short	128                             # 0x80
	.short	128                             # 0x80
	.short	128                             # 0x80
	.short	128                             # 0x80
	.short	128                             # 0x80
	.short	128                             # 0x80
	.short	128                             # 0x80
	.short	128                             # 0x80
	.short	128                             # 0x80
	.short	128                             # 0x80
	.short	128                             # 0x80
	.globl	__real@0000000000000020
	.section	.rdata,"dr",discard,__real@0000000000000020
	.p2align	3, 0x0
__real@0000000000000020:
	.quad	32                              # 0x20
	.globl	__xmm@00800080008000800080008000800080
	.section	.rdata,"dr",discard,__xmm@00800080008000800080008000800080
	.p2align	4, 0x0
__xmm@00800080008000800080008000800080:
	.short	128                             # 0x80
	.short	128                             # 0x80
	.short	128                             # 0x80
	.short	128                             # 0x80
	.short	128                             # 0x80
	.short	128                             # 0x80
	.short	128                             # 0x80
	.short	128                             # 0x80
	.section	.text,"xr",one_only,k_blend_u8_w512,unique,3
	.globl	k_blend_u8_w512
	.p2align	4
k_blend_u8_w512:                        # @k_blend_u8_w512
# %bb.0:
	test	r9, r9
	je	.LBB3_3
# %bb.1:
	vmovdqa64	zmm3, zmmword ptr [rip + .LCPI3_0] # zmm3 = [24,25,26,27,28,29,30,31]
	vmovdqa64	zmm4, zmmword ptr [rip + .LCPI3_1] # zmm4 = [16,17,18,19,20,21,22,23]
	vmovdqa64	zmm5, zmmword ptr [rip + .LCPI3_2] # zmm5 = [8,9,10,11,12,13,14,15]
	vmovdqa64	zmm16, zmmword ptr [rip + .LCPI3_3] # zmm16 = [0,1,2,3,4,5,6,7]
	vbroadcasti32x4	zmm17, xmmword ptr [rip + __xmm@00800080008000800080008000800080] # zmm17 = [128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128]
                                        # zmm17 = mem[0,1,2,3,0,1,2,3,0,1,2,3,0,1,2,3]
	vpbroadcastq	zmm18, qword ptr [rip + __real@0000000000000020] # zmm18 = [32,32,32,32,32,32,32,32]
	lea	rax, [r9 + 31]
	dec	r9
	movzx	r8d, r8b
	vpbroadcastq	zmm0, r9
	mov	r9d, r8d
	xor	r8d, 255
	and	rax, -32
	vpbroadcastw	zmm2, r8d
	vpbroadcastw	zmm1, r9d
	xor	r8d, r8d
	.p2align	4
.LBB3_2:                                # =>This Inner Loop Header: Depth=1
	vpcmpleuq	k0, zmm16, zmm0
	vpcmpleuq	k1, zmm5, zmm0
	vpcmpleuq	k2, zmm3, zmm0
	vpaddq	zmm16, zmm16, zmm18
	vpaddq	zmm5, zmm5, zmm18
	vpaddq	zmm3, zmm3, zmm18
	kunpckbw	k0, k1, k0
	vpcmpleuq	k1, zmm4, zmm0
	vpaddq	zmm4, zmm4, zmm18
	kunpckbw	k1, k2, k1
	kunpckwd	k1, k1, k0
	vmovdqu8	ymm19 {k1} {z}, ymmword ptr [rdx + r8]
	vmovdqu8	ymm20 {k1} {z}, ymmword ptr [rcx + r8]
	vpmovzxbw	zmm19, ymm19            # zmm19 = ymm19[0],zero,ymm19[1],zero,ymm19[2],zero,ymm19[3],zero,ymm19[4],zero,ymm19[5],zero,ymm19[6],zero,ymm19[7],zero,ymm19[8],zero,ymm19[9],zero,ymm19[10],zero,ymm19[11],zero,ymm19[12],zero,ymm19[13],zero,ymm19[14],zero,ymm19[15],zero,ymm19[16],zero,ymm19[17],zero,ymm19[18],zero,ymm19[19],zero,ymm19[20],zero,ymm19[21],zero,ymm19[22],zero,ymm19[23],zero,ymm19[24],zero,ymm19[25],zero,ymm19[26],zero,ymm19[27],zero,ymm19[28],zero,ymm19[29],zero,ymm19[30],zero,ymm19[31],zero
	vpmovzxbw	zmm20, ymm20            # zmm20 = ymm20[0],zero,ymm20[1],zero,ymm20[2],zero,ymm20[3],zero,ymm20[4],zero,ymm20[5],zero,ymm20[6],zero,ymm20[7],zero,ymm20[8],zero,ymm20[9],zero,ymm20[10],zero,ymm20[11],zero,ymm20[12],zero,ymm20[13],zero,ymm20[14],zero,ymm20[15],zero,ymm20[16],zero,ymm20[17],zero,ymm20[18],zero,ymm20[19],zero,ymm20[20],zero,ymm20[21],zero,ymm20[22],zero,ymm20[23],zero,ymm20[24],zero,ymm20[25],zero,ymm20[26],zero,ymm20[27],zero,ymm20[28],zero,ymm20[29],zero,ymm20[30],zero,ymm20[31],zero
	vpmullw	zmm19, zmm1, zmm19
	vpmullw	zmm20, zmm2, zmm20
	vpaddw	zmm19, zmm19, zmm20
	vpaddw	zmm19, zmm19, zmm17
	vpsrlw	zmm19, zmm19, 8
	vpmovwb	ymmword ptr [rcx + r8] {k1}, zmm19
	add	r8, 32
	cmp	rax, r8
	jne	.LBB3_2
.LBB3_3:
	vzeroupper
	ret
                                        # -- End function
	.section	.drectve,"yni"
	.ascii	" /DEFAULTLIB:libcmt.lib"
	.ascii	" /DEFAULTLIB:oldnames.lib"
	.section	.debug$S,"dr"
	.p2align	2, 0x0
	.long	4                               # Debug section magic
	.long	241
	.long	.Ltmp1-.Ltmp0                   # Subsection size
.Ltmp0:
	.short	.Ltmp3-.Ltmp2                   # Record length
.Ltmp2:
	.short	4353                            # Record kind: S_OBJNAME
	.long	0                               # Signature
	.byte	0                               # Object name
	.p2align	2, 0x0
.Ltmp3:
	.short	.Ltmp5-.Ltmp4                   # Record length
.Ltmp4:
	.short	4412                            # Record kind: S_COMPILE3
	.long	0                               # Flags and language
	.short	208                             # CPUType
	.short	24                              # Frontend version
	.short	0
	.short	0
	.short	0
	.short	24000                           # Backend version
	.short	0
	.short	0
	.short	0
	.asciz	"clang version 24.0.0git (https://chromium.googlesource.com/a/external/github.com/llvm/llvm-project c3223914b50811fb3be915840f06456acb83d096)" # Null-terminated compiler version string
	.p2align	2, 0x0
.Ltmp5:
.Ltmp1:
	.p2align	2, 0x0
	.addrsig
	.globl	_fltused
