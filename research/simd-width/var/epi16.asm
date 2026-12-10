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
	.section	.text,"xr",one_only,k_saxpy_w512,unique,0
	.globl	k_saxpy_w512                    # -- Begin function k_saxpy_w512
	.p2align	4
k_saxpy_w512:                           # @k_saxpy_w512
# %bb.0:
	test	r9, r9
	je	.LBB0_13
# %bb.1:
	cmp	r9, 16
	jae	.LBB0_4
# %bb.2:
	xor	eax, eax
	jmp	.LBB0_3
.LBB0_4:
	cmp	r9, 64
	jae	.LBB0_6
# %bb.5:
	xor	eax, eax
	jmp	.LBB0_10
.LBB0_6:
	vbroadcastss	zmm0, xmm2
	mov	rax, r9
	and	rax, -64
	xor	r8d, r8d
	.p2align	4
.LBB0_7:                                # =>This Inner Loop Header: Depth=1
	vmovups	zmm1, zmmword ptr [rdx + 4*r8]
	vmovups	zmm3, zmmword ptr [rdx + 4*r8 + 64]
	vmovups	zmm4, zmmword ptr [rdx + 4*r8 + 128]
	vmovups	zmm5, zmmword ptr [rdx + 4*r8 + 192]
	vfmadd213ps	zmm1, zmm0, zmmword ptr [rcx + 4*r8] # zmm1 = (zmm0 * zmm1) + mem
	vfmadd213ps	zmm3, zmm0, zmmword ptr [rcx + 4*r8 + 64] # zmm3 = (zmm0 * zmm3) + mem
	vfmadd213ps	zmm4, zmm0, zmmword ptr [rcx + 4*r8 + 128] # zmm4 = (zmm0 * zmm4) + mem
	vfmadd213ps	zmm5, zmm0, zmmword ptr [rcx + 4*r8 + 192] # zmm5 = (zmm0 * zmm5) + mem
	vmovups	zmmword ptr [rcx + 4*r8], zmm1
	vmovups	zmmword ptr [rcx + 4*r8 + 64], zmm3
	vmovups	zmmword ptr [rcx + 4*r8 + 128], zmm4
	vmovups	zmmword ptr [rcx + 4*r8 + 192], zmm5
	add	r8, 64
	cmp	rax, r8
	jne	.LBB0_7
# %bb.8:
	cmp	r9, rax
	je	.LBB0_13
# %bb.9:
	test	r9b, 48
	je	.LBB0_3
.LBB0_10:
	vbroadcastss	zmm0, xmm2
	mov	r8, rax
	mov	rax, r9
	and	rax, -16
	.p2align	4
.LBB0_11:                               # =>This Inner Loop Header: Depth=1
	vmovups	zmm1, zmmword ptr [rdx + 4*r8]
	vfmadd213ps	zmm1, zmm0, zmmword ptr [rcx + 4*r8] # zmm1 = (zmm0 * zmm1) + mem
	vmovups	zmmword ptr [rcx + 4*r8], zmm1
	add	r8, 16
	cmp	rax, r8
	jne	.LBB0_11
# %bb.12:
	cmp	r9, rax
	je	.LBB0_13
.LBB0_3:                                # =>This Inner Loop Header: Depth=1
	vmovss	xmm0, dword ptr [rdx + 4*rax]   # xmm0 = mem[0],zero,zero,zero
	vfmadd213ss	xmm0, xmm2, dword ptr [rcx + 4*rax] # xmm0 = (xmm2 * xmm0) + mem
	vmovss	dword ptr [rcx + 4*rax], xmm0
	inc	rax
	cmp	r9, rax
	jne	.LBB0_3
.LBB0_13:
	vzeroupper
	ret
                                        # -- End function
	.def	k_sum_u32_w512;
	.scl	2;
	.type	32;
	.endef
	.section	.text,"xr",one_only,k_sum_u32_w512,unique,1
	.globl	k_sum_u32_w512                  # -- Begin function k_sum_u32_w512
	.p2align	4
k_sum_u32_w512:                         # @k_sum_u32_w512
# %bb.0:
	test	rdx, rdx
	je	.LBB1_1
# %bb.2:
	cmp	rdx, 16
	jae	.LBB1_5
# %bb.3:
	xor	r8d, r8d
	xor	eax, eax
	jmp	.LBB1_4
.LBB1_1:
	xor	eax, eax
	ret
.LBB1_5:
	cmp	rdx, 64
	jae	.LBB1_7
# %bb.6:
	xor	r8d, r8d
	xor	eax, eax
	jmp	.LBB1_11
.LBB1_7:
	mov	r8, rdx
	and	r8, -64
	vpxor	xmm0, xmm0, xmm0
	xor	eax, eax
	vpxor	xmm1, xmm1, xmm1
	vpxor	xmm2, xmm2, xmm2
	vpxor	xmm3, xmm3, xmm3
	.p2align	4
.LBB1_8:                                # =>This Inner Loop Header: Depth=1
	vmovdqu64	zmm5, zmmword ptr [rcx + 4*rax + 64]
	vmovdqu64	zmm4, zmmword ptr [rcx + 4*rax]
	vmovdqu64	zmm16, zmmword ptr [rcx + 4*rax + 128]
	vmovdqu64	zmm17, zmmword ptr [rcx + 4*rax + 192]
	add	rax, 64
	vpsrld	zmm19, zmm5, 3
	vpsrld	zmm18, zmm4, 3
	vpsrld	zmm20, zmm16, 3
	vpsrld	zmm21, zmm17, 3
	vpxord	zmm5, zmm19, zmm5
	vpxord	zmm4, zmm18, zmm4
	vpxord	zmm16, zmm20, zmm16
	vpaddd	zmm1, zmm5, zmm1
	vpxord	zmm5, zmm21, zmm17
	vpaddd	zmm0, zmm4, zmm0
	vpaddd	zmm2, zmm16, zmm2
	vpaddd	zmm3, zmm5, zmm3
	cmp	r8, rax
	jne	.LBB1_8
# %bb.9:
	vpaddd	zmm0, zmm1, zmm0
	vpaddd	zmm0, zmm2, zmm0
	vpaddd	zmm0, zmm3, zmm0
	vextracti64x4	ymm1, zmm0, 1
	vpaddd	zmm0, zmm0, zmm1
	vextracti128	xmm1, ymm0, 1
	vpaddd	xmm0, xmm0, xmm1
	vpshufd	xmm1, xmm0, 238                 # xmm1 = xmm0[2,3,2,3]
	vpaddd	xmm0, xmm0, xmm1
	vpshufd	xmm1, xmm0, 85                  # xmm1 = xmm0[1,1,1,1]
	vpaddd	xmm0, xmm0, xmm1
	vmovd	eax, xmm0
	cmp	rdx, r8
	je	.LBB1_15
# %bb.10:
	test	dl, 48
	je	.LBB1_4
.LBB1_11:
	mov	r9, r8
	mov	r8, rdx
	and	r8, -16
	vmovd	xmm0, eax
	.p2align	4
.LBB1_12:                               # =>This Inner Loop Header: Depth=1
	vmovdqu64	zmm1, zmmword ptr [rcx + 4*r9]
	add	r9, 16
	vpsrld	zmm2, zmm1, 3
	vpxord	zmm1, zmm2, zmm1
	vpaddd	zmm0, zmm1, zmm0
	cmp	r8, r9
	jne	.LBB1_12
# %bb.13:
	vextracti64x4	ymm1, zmm0, 1
	vpaddd	zmm0, zmm0, zmm1
	vextracti128	xmm1, ymm0, 1
	vpaddd	xmm0, xmm0, xmm1
	vpshufd	xmm1, xmm0, 238                 # xmm1 = xmm0[2,3,2,3]
	vpaddd	xmm0, xmm0, xmm1
	vpshufd	xmm1, xmm0, 85                  # xmm1 = xmm0[1,1,1,1]
	vpaddd	xmm0, xmm0, xmm1
	vmovd	eax, xmm0
	cmp	rdx, r8
	je	.LBB1_15
.LBB1_4:                                # =>This Inner Loop Header: Depth=1
	mov	r9d, dword ptr [rcx + 4*r8]
	inc	r8
	mov	r10d, r9d
	shr	r10d, 3
	xor	r10d, r9d
	add	eax, r10d
	cmp	rdx, r8
	jne	.LBB1_4
.LBB1_15:
	vzeroupper
	ret
                                        # -- End function
	.def	k_count_u8_w512;
	.scl	2;
	.type	32;
	.endef
	.section	.text,"xr",one_only,k_count_u8_w512,unique,2
	.globl	k_count_u8_w512                 # -- Begin function k_count_u8_w512
	.p2align	4
k_count_u8_w512:                        # @k_count_u8_w512
# %bb.0:
                                        # kill: def $dl killed $dl def $edx
	test	r8, r8
	je	.LBB2_1
# %bb.2:
	cmp	r8, 16
	jae	.LBB2_5
# %bb.3:
	xor	r9d, r9d
	xor	eax, eax
	jmp	.LBB2_4
.LBB2_1:
	xor	eax, eax
	ret
.LBB2_5:
	cmp	r8, 64
	jae	.LBB2_7
# %bb.6:
	xor	r9d, r9d
	xor	eax, eax
	jmp	.LBB2_11
.LBB2_7:
	mov	r9, r8
	and	r9, -64
	vpbroadcastb	xmm1, edx
	vpxor	xmm0, xmm0, xmm0
	xor	eax, eax
	vpxor	xmm2, xmm2, xmm2
	vpxor	xmm3, xmm3, xmm3
	vpxor	xmm4, xmm4, xmm4
	.p2align	4
.LBB2_8:                                # =>This Inner Loop Header: Depth=1
	vpcmpeqb	k0, xmm1, xmmword ptr [rcx + rax]
	vpcmpeqb	k1, xmm1, xmmword ptr [rcx + rax + 16]
	vpcmpeqb	k2, xmm1, xmmword ptr [rcx + rax + 32]
	vpcmpeqb	k3, xmm1, xmmword ptr [rcx + rax + 48]
	add	rax, 64
	vpmovm2d	zmm5, k0
	vpsubd	zmm0, zmm0, zmm5
	vpmovm2d	zmm5, k1
	vpsubd	zmm2, zmm2, zmm5
	vpmovm2d	zmm5, k2
	vpsubd	zmm3, zmm3, zmm5
	vpmovm2d	zmm5, k3
	vpsubd	zmm4, zmm4, zmm5
	cmp	r9, rax
	jne	.LBB2_8
# %bb.9:
	vpaddd	zmm0, zmm2, zmm0
	vpaddd	zmm1, zmm4, zmm3
	vpaddd	zmm0, zmm1, zmm0
	vextracti64x4	ymm1, zmm0, 1
	vpaddd	zmm0, zmm0, zmm1
	vextracti128	xmm1, ymm0, 1
	vpaddd	xmm0, xmm0, xmm1
	vpshufd	xmm1, xmm0, 238                 # xmm1 = xmm0[2,3,2,3]
	vpaddd	xmm0, xmm0, xmm1
	vpshufd	xmm1, xmm0, 85                  # xmm1 = xmm0[1,1,1,1]
	vpaddd	xmm0, xmm0, xmm1
	vmovd	eax, xmm0
	cmp	r8, r9
	je	.LBB2_15
# %bb.10:
	test	r8b, 48
	je	.LBB2_4
.LBB2_11:
	mov	r10, r9
	mov	r9, r8
	and	r9, -16
	vmovd	xmm0, eax
	vpbroadcastb	xmm1, edx
	.p2align	4
.LBB2_12:                               # =>This Inner Loop Header: Depth=1
	vpcmpeqb	k0, xmm1, xmmword ptr [rcx + r10]
	add	r10, 16
	vpmovm2d	zmm2, k0
	vpsubd	zmm0, zmm0, zmm2
	cmp	r9, r10
	jne	.LBB2_12
# %bb.13:
	vextracti64x4	ymm1, zmm0, 1
	vpaddd	zmm0, zmm0, zmm1
	vextracti128	xmm1, ymm0, 1
	vpaddd	xmm0, xmm0, xmm1
	vpshufd	xmm1, xmm0, 238                 # xmm1 = xmm0[2,3,2,3]
	vpaddd	xmm0, xmm0, xmm1
	vpshufd	xmm1, xmm0, 85                  # xmm1 = xmm0[1,1,1,1]
	vpaddd	xmm0, xmm0, xmm1
	vmovd	eax, xmm0
	cmp	r8, r9
	je	.LBB2_15
.LBB2_4:                                # =>This Inner Loop Header: Depth=1
	xor	r10d, r10d
	cmp	byte ptr [rcx + r9], dl
	sete	r10b
	inc	r9
	add	eax, r10d
	cmp	r8, r9
	jne	.LBB2_4
.LBB2_15:
	vzeroupper
	ret
                                        # -- End function
	.def	k_blend_u8_w512;
	.scl	2;
	.type	32;
	.endef
	.section	.rdata,"dr"
	.p2align	6, 0x0                          # -- Begin function k_blend_u8_w512
.LCPI3_0:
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
	.globl	__ymm@0080008000800080008000800080008000800080008000800080008000800080
	.section	.rdata,"dr",discard,__ymm@0080008000800080008000800080008000800080008000800080008000800080
	.p2align	5, 0x0
__ymm@0080008000800080008000800080008000800080008000800080008000800080:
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
.seh_proc k_blend_u8_w512
# %bb.0:
	push	rsi
	.seh_pushreg rsi
	push	rbx
	.seh_pushreg rbx
	.seh_endprologue
	test	r9, r9
	je	.LBB3_14
# %bb.1:
	movzx	r8d, r8b
	mov	r10d, r8d
	xor	r10d, 255
	cmp	r9, 16
	jae	.LBB3_3
# %bb.2:
	xor	eax, eax
	jmp	.LBB3_12
.LBB3_3:
	cmp	r9, 128
	jae	.LBB3_5
# %bb.4:
	xor	eax, eax
	jmp	.LBB3_9
.LBB3_5:
	vbroadcasti32x4	zmm2, xmmword ptr [rip + __xmm@00800080008000800080008000800080] # zmm2 = [128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128]
                                        # zmm2 = mem[0,1,2,3,0,1,2,3,0,1,2,3,0,1,2,3]
	mov	rax, r9
	and	rax, -128
	vpbroadcastw	zmm0, r8d
	vpbroadcastw	zmm1, r10d
	xor	r11d, r11d
	.p2align	4
.LBB3_6:                                # =>This Inner Loop Header: Depth=1
	vpmovzxbw	zmm4, ymmword ptr [rdx + r11 + 32] # zmm4 = mem[0],zero,mem[1],zero,mem[2],zero,mem[3],zero,mem[4],zero,mem[5],zero,mem[6],zero,mem[7],zero,mem[8],zero,mem[9],zero,mem[10],zero,mem[11],zero,mem[12],zero,mem[13],zero,mem[14],zero,mem[15],zero,mem[16],zero,mem[17],zero,mem[18],zero,mem[19],zero,mem[20],zero,mem[21],zero,mem[22],zero,mem[23],zero,mem[24],zero,mem[25],zero,mem[26],zero,mem[27],zero,mem[28],zero,mem[29],zero,mem[30],zero,mem[31],zero
	vpmovzxbw	zmm18, ymmword ptr [rcx + r11 + 32] # zmm18 = mem[0],zero,mem[1],zero,mem[2],zero,mem[3],zero,mem[4],zero,mem[5],zero,mem[6],zero,mem[7],zero,mem[8],zero,mem[9],zero,mem[10],zero,mem[11],zero,mem[12],zero,mem[13],zero,mem[14],zero,mem[15],zero,mem[16],zero,mem[17],zero,mem[18],zero,mem[19],zero,mem[20],zero,mem[21],zero,mem[22],zero,mem[23],zero,mem[24],zero,mem[25],zero,mem[26],zero,mem[27],zero,mem[28],zero,mem[29],zero,mem[30],zero,mem[31],zero
	vpmovzxbw	zmm3, ymmword ptr [rdx + r11] # zmm3 = mem[0],zero,mem[1],zero,mem[2],zero,mem[3],zero,mem[4],zero,mem[5],zero,mem[6],zero,mem[7],zero,mem[8],zero,mem[9],zero,mem[10],zero,mem[11],zero,mem[12],zero,mem[13],zero,mem[14],zero,mem[15],zero,mem[16],zero,mem[17],zero,mem[18],zero,mem[19],zero,mem[20],zero,mem[21],zero,mem[22],zero,mem[23],zero,mem[24],zero,mem[25],zero,mem[26],zero,mem[27],zero,mem[28],zero,mem[29],zero,mem[30],zero,mem[31],zero
	vpmovzxbw	zmm5, ymmword ptr [rdx + r11 + 64] # zmm5 = mem[0],zero,mem[1],zero,mem[2],zero,mem[3],zero,mem[4],zero,mem[5],zero,mem[6],zero,mem[7],zero,mem[8],zero,mem[9],zero,mem[10],zero,mem[11],zero,mem[12],zero,mem[13],zero,mem[14],zero,mem[15],zero,mem[16],zero,mem[17],zero,mem[18],zero,mem[19],zero,mem[20],zero,mem[21],zero,mem[22],zero,mem[23],zero,mem[24],zero,mem[25],zero,mem[26],zero,mem[27],zero,mem[28],zero,mem[29],zero,mem[30],zero,mem[31],zero
	vpmovzxbw	zmm16, ymmword ptr [rdx + r11 + 96] # zmm16 = mem[0],zero,mem[1],zero,mem[2],zero,mem[3],zero,mem[4],zero,mem[5],zero,mem[6],zero,mem[7],zero,mem[8],zero,mem[9],zero,mem[10],zero,mem[11],zero,mem[12],zero,mem[13],zero,mem[14],zero,mem[15],zero,mem[16],zero,mem[17],zero,mem[18],zero,mem[19],zero,mem[20],zero,mem[21],zero,mem[22],zero,mem[23],zero,mem[24],zero,mem[25],zero,mem[26],zero,mem[27],zero,mem[28],zero,mem[29],zero,mem[30],zero,mem[31],zero
	vpmovzxbw	zmm17, ymmword ptr [rcx + r11] # zmm17 = mem[0],zero,mem[1],zero,mem[2],zero,mem[3],zero,mem[4],zero,mem[5],zero,mem[6],zero,mem[7],zero,mem[8],zero,mem[9],zero,mem[10],zero,mem[11],zero,mem[12],zero,mem[13],zero,mem[14],zero,mem[15],zero,mem[16],zero,mem[17],zero,mem[18],zero,mem[19],zero,mem[20],zero,mem[21],zero,mem[22],zero,mem[23],zero,mem[24],zero,mem[25],zero,mem[26],zero,mem[27],zero,mem[28],zero,mem[29],zero,mem[30],zero,mem[31],zero
	vpmovzxbw	zmm19, ymmword ptr [rcx + r11 + 64] # zmm19 = mem[0],zero,mem[1],zero,mem[2],zero,mem[3],zero,mem[4],zero,mem[5],zero,mem[6],zero,mem[7],zero,mem[8],zero,mem[9],zero,mem[10],zero,mem[11],zero,mem[12],zero,mem[13],zero,mem[14],zero,mem[15],zero,mem[16],zero,mem[17],zero,mem[18],zero,mem[19],zero,mem[20],zero,mem[21],zero,mem[22],zero,mem[23],zero,mem[24],zero,mem[25],zero,mem[26],zero,mem[27],zero,mem[28],zero,mem[29],zero,mem[30],zero,mem[31],zero
	vpmovzxbw	zmm20, ymmword ptr [rcx + r11 + 96] # zmm20 = mem[0],zero,mem[1],zero,mem[2],zero,mem[3],zero,mem[4],zero,mem[5],zero,mem[6],zero,mem[7],zero,mem[8],zero,mem[9],zero,mem[10],zero,mem[11],zero,mem[12],zero,mem[13],zero,mem[14],zero,mem[15],zero,mem[16],zero,mem[17],zero,mem[18],zero,mem[19],zero,mem[20],zero,mem[21],zero,mem[22],zero,mem[23],zero,mem[24],zero,mem[25],zero,mem[26],zero,mem[27],zero,mem[28],zero,mem[29],zero,mem[30],zero,mem[31],zero
	vpmullw	zmm4, zmm0, zmm4
	vpmullw	zmm18, zmm1, zmm18
	vpmullw	zmm3, zmm0, zmm3
	vpmullw	zmm17, zmm1, zmm17
	vpmullw	zmm5, zmm0, zmm5
	vpmullw	zmm19, zmm1, zmm19
	vpmullw	zmm16, zmm0, zmm16
	vpaddw	zmm4, zmm4, zmm18
	vpmullw	zmm18, zmm1, zmm20
	vpaddw	zmm3, zmm3, zmm17
	vpaddw	zmm5, zmm5, zmm19
	vpaddw	zmm3, zmm3, zmm2
	vpaddw	zmm4, zmm4, zmm2
	vpaddw	zmm5, zmm5, zmm2
	vpsrlw	zmm3, zmm3, 8
	vpsrlw	zmm4, zmm4, 8
	vpsrlw	zmm5, zmm5, 8
	vpaddw	zmm16, zmm16, zmm18
	vpmovwb	ymmword ptr [rcx + r11], zmm3
	vpmovwb	ymmword ptr [rcx + r11 + 32], zmm4
	vpmovwb	ymmword ptr [rcx + r11 + 64], zmm5
	vpaddw	zmm16, zmm16, zmm2
	vpsrlw	zmm16, zmm16, 8
	vpmovwb	ymmword ptr [rcx + r11 + 96], zmm16
	sub	r11, -128
	cmp	rax, r11
	jne	.LBB3_6
# %bb.7:
	cmp	r9, rax
	je	.LBB3_14
# %bb.8:
	test	r9b, 112
	je	.LBB3_12
.LBB3_9:
	vbroadcasti128	ymm2, xmmword ptr [rip + __xmm@00800080008000800080008000800080] # ymm2 = [128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128]
                                        # ymm2 = mem[0,1,0,1]
	mov	r11, rax
	mov	rax, r9
	and	rax, -16
	vpbroadcastw	ymm0, r8d
	vpbroadcastw	ymm1, r10d
	.p2align	4
.LBB3_10:                               # =>This Inner Loop Header: Depth=1
	vpmovzxbw	ymm3, xmmword ptr [rdx + r11] # ymm3 = mem[0],zero,mem[1],zero,mem[2],zero,mem[3],zero,mem[4],zero,mem[5],zero,mem[6],zero,mem[7],zero,mem[8],zero,mem[9],zero,mem[10],zero,mem[11],zero,mem[12],zero,mem[13],zero,mem[14],zero,mem[15],zero
	vpmovzxbw	ymm4, xmmword ptr [rcx + r11] # ymm4 = mem[0],zero,mem[1],zero,mem[2],zero,mem[3],zero,mem[4],zero,mem[5],zero,mem[6],zero,mem[7],zero,mem[8],zero,mem[9],zero,mem[10],zero,mem[11],zero,mem[12],zero,mem[13],zero,mem[14],zero,mem[15],zero
	vpmullw	ymm3, ymm0, ymm3
	vpmullw	ymm4, ymm1, ymm4
	vpaddw	ymm3, ymm3, ymm4
	vpaddw	ymm3, ymm3, ymm2
	vpsrlw	ymm3, ymm3, 8
	vpmovwb	xmmword ptr [rcx + r11], ymm3
	add	r11, 16
	cmp	rax, r11
	jne	.LBB3_10
# %bb.11:
	cmp	r9, rax
	je	.LBB3_14
.LBB3_12:
	movzx	r8d, r8w
	movzx	r10d, r10w
	.p2align	4
.LBB3_13:                               # =>This Inner Loop Header: Depth=1
	movzx	r11d, byte ptr [rdx + rax]
	movzx	esi, byte ptr [rcx + rax]
	imul	r11d, r8d
	imul	esi, r10d
	lea	ebx, [r11 + rsi + 128]
	mov	byte ptr [rcx + rax], bh
	inc	rax
	cmp	r9, rax
	jne	.LBB3_13
.LBB3_14:
	.seh_startepilogue
	pop	rbx
	pop	rsi
	.seh_endepilogue
	vzeroupper
	ret
	.seh_endproc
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
