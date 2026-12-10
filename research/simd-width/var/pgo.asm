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
	.section	.text$hot,"xr",one_only,k_saxpy_w512,unique,0
	.globl	k_saxpy_w512                    # -- Begin function k_saxpy_w512
	.p2align	4
k_saxpy_w512:                           # @k_saxpy_w512
# %bb.0:
	test	r9, r9
	je	.LBB0_16
# %bb.1:
	cmp	r9, 4
	jb	.LBB0_2
# %bb.3:
	cmp	r9, 16
	jb	.LBB0_4
# %bb.5:
	vmovups	zmm1, zmmword ptr [rdx]
	vbroadcastss	zmm0, xmm2
	mov	rax, r9
	and	rax, -16
	vfmadd213ps	zmm1, zmm0, zmmword ptr [rcx] # zmm1 = (zmm0 * zmm1) + mem
	vmovups	zmmword ptr [rcx], zmm1
	cmp	rax, 16
	jne	.LBB0_6
.LBB0_8:
	cmp	r9, rax
	je	.LBB0_16
# %bb.9:
	test	r9b, 12
	je	.LBB0_13
.LBB0_10:
	mov	r8, rax
	vmovups	xmm1, xmmword ptr [rdx + 4*r8]
	vbroadcastss	xmm0, xmm2
	mov	rax, r9
	and	rax, -4
	vfmadd213ps	xmm1, xmm0, xmmword ptr [rcx + 4*r8] # xmm1 = (xmm0 * xmm1) + mem
	vmovups	xmmword ptr [rcx + 4*r8], xmm1
	or	r8, 4
	cmp	r8, rax
	jne	.LBB0_11
.LBB0_12:
	cmp	r9, rax
	je	.LBB0_16
.LBB0_13:
	vmovss	xmm0, dword ptr [rdx + 4*rax]   # xmm0 = mem[0],zero,zero,zero
	lea	r8, [rax + 1]
	vfmadd213ss	xmm0, xmm2, dword ptr [rcx + 4*rax] # xmm0 = (xmm2 * xmm0) + mem
	vmovss	dword ptr [rcx + 4*rax], xmm0
	cmp	r8, r9
	je	.LBB0_16
# %bb.14:
	vmovss	xmm0, dword ptr [rdx + 4*r8]    # xmm0 = mem[0],zero,zero,zero
	or	rax, 2
	vfmadd213ss	xmm0, xmm2, dword ptr [rcx + 4*r8] # xmm0 = (xmm2 * xmm0) + mem
	vmovss	dword ptr [rcx + 4*r8], xmm0
	cmp	rax, r9
	je	.LBB0_16
.LBB0_15:                               # =>This Inner Loop Header: Depth=1
	vmovss	xmm0, dword ptr [rdx + 4*rax]   # xmm0 = mem[0],zero,zero,zero
	vfmadd213ss	xmm0, xmm2, dword ptr [rcx + 4*rax] # xmm0 = (xmm2 * xmm0) + mem
	vmovss	dword ptr [rcx + 4*rax], xmm0
	inc	rax
	cmp	r9, rax
	jne	.LBB0_15
.LBB0_16:
	vzeroupper
	ret
.LBB0_2:
	xor	eax, eax
	jmp	.LBB0_13
.LBB0_4:
	xor	eax, eax
	jmp	.LBB0_10
.LBB0_6:
	mov	r8d, 16
.LBB0_7:                                # =>This Inner Loop Header: Depth=1
	vmovups	zmm1, zmmword ptr [rdx + 4*r8]
	vfmadd213ps	zmm1, zmm0, zmmword ptr [rcx + 4*r8] # zmm1 = (zmm0 * zmm1) + mem
	vmovups	zmmword ptr [rcx + 4*r8], zmm1
	add	r8, 16
	cmp	rax, r8
	jne	.LBB0_7
	jmp	.LBB0_8
.LBB0_11:                               # =>This Inner Loop Header: Depth=1
	vmovups	xmm1, xmmword ptr [rdx + 4*r8]
	vfmadd213ps	xmm1, xmm0, xmmword ptr [rcx + 4*r8] # xmm1 = (xmm0 * xmm1) + mem
	vmovups	xmmword ptr [rcx + 4*r8], xmm1
	add	r8, 4
	cmp	rax, r8
	jne	.LBB0_11
	jmp	.LBB0_12
                                        # -- End function
	.def	k_sum_u32_w512;
	.scl	2;
	.type	32;
	.endef
	.section	.text$hot,"xr",one_only,k_sum_u32_w512,unique,1
	.globl	k_sum_u32_w512                  # -- Begin function k_sum_u32_w512
	.p2align	4
k_sum_u32_w512:                         # @k_sum_u32_w512
# %bb.0:
	test	rdx, rdx
	je	.LBB1_1
# %bb.2:
	cmp	rdx, 4
	jb	.LBB1_3
# %bb.4:
	cmp	rdx, 16
	jb	.LBB1_5
# %bb.6:
	vmovdqu64	zmm0, zmmword ptr [rcx]
	mov	r8, rdx
	and	r8, -16
	vpsrld	zmm1, zmm0, 3
	vpxord	zmm0, zmm1, zmm0
	cmp	r8, 16
	jne	.LBB1_7
.LBB1_9:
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
	je	.LBB1_18
# %bb.10:
	test	dl, 12
	je	.LBB1_14
.LBB1_11:
	mov	r9, r8
	vmovdqu	xmm1, xmmword ptr [rcx + 4*r9]
	vmovd	xmm0, eax
	mov	r8, rdx
	and	r8, -4
	or	r9, 4
	vpsrld	xmm2, xmm1, 3
	vpxor	xmm1, xmm2, xmm1
	vpaddd	xmm0, xmm1, xmm0
	cmp	r9, r8
	jne	.LBB1_12
.LBB1_13:
	vpshufd	xmm1, xmm0, 238                 # xmm1 = xmm0[2,3,2,3]
	vpaddd	xmm0, xmm0, xmm1
	vpshufd	xmm1, xmm0, 85                  # xmm1 = xmm0[1,1,1,1]
	vpaddd	xmm0, xmm0, xmm1
	vmovd	eax, xmm0
	cmp	rdx, r8
	je	.LBB1_18
.LBB1_14:
	mov	r10d, dword ptr [rcx + 4*r8]
	mov	r9d, r10d
	shr	r9d, 3
	xor	r9d, r10d
	add	r9d, eax
	lea	rax, [r8 + 1]
	cmp	rax, rdx
	jne	.LBB1_16
# %bb.15:
	mov	eax, r9d
	vzeroupper
	ret
.LBB1_16:
	mov	r10d, dword ptr [rcx + 4*rax]
	or	r8, 2
	mov	eax, r10d
	shr	eax, 3
	xor	eax, r10d
	add	eax, r9d
	cmp	r8, rdx
	je	.LBB1_18
.LBB1_17:                               # =>This Inner Loop Header: Depth=1
	mov	r9d, dword ptr [rcx + 4*r8]
	inc	r8
	mov	r10d, r9d
	shr	r10d, 3
	xor	r10d, r9d
	add	eax, r10d
	cmp	rdx, r8
	jne	.LBB1_17
.LBB1_18:
	vzeroupper
	ret
.LBB1_3:
	xor	r8d, r8d
	xor	eax, eax
	jmp	.LBB1_14
.LBB1_5:
	xor	r8d, r8d
	xor	eax, eax
	jmp	.LBB1_11
.LBB1_1:
	xor	eax, eax
	ret
.LBB1_7:
	mov	eax, 16
.LBB1_8:                                # =>This Inner Loop Header: Depth=1
	vmovdqu64	zmm1, zmmword ptr [rcx + 4*rax]
	add	rax, 16
	vpsrld	zmm2, zmm1, 3
	vpxord	zmm1, zmm2, zmm1
	vpaddd	zmm0, zmm1, zmm0
	cmp	r8, rax
	jne	.LBB1_8
	jmp	.LBB1_9
.LBB1_12:                               # =>This Inner Loop Header: Depth=1
	vmovdqu	xmm1, xmmword ptr [rcx + 4*r9]
	add	r9, 4
	vpsrld	xmm2, xmm1, 3
	vpxor	xmm1, xmm2, xmm1
	vpaddd	xmm0, xmm1, xmm0
	cmp	r8, r9
	jne	.LBB1_12
	jmp	.LBB1_13
                                        # -- End function
	.def	k_count_u8_w512;
	.scl	2;
	.type	32;
	.endef
	.section	.text$hot,"xr",one_only,k_count_u8_w512,unique,2
	.globl	k_count_u8_w512                 # -- Begin function k_count_u8_w512
	.p2align	4
k_count_u8_w512:                        # @k_count_u8_w512
# %bb.0:
                                        # kill: def $dl killed $dl def $edx
	test	r8, r8
	je	.LBB2_1
# %bb.2:
	cmp	r8, 8
	jb	.LBB2_3
# %bb.5:
	cmp	r8, 32
	jb	.LBB2_6
# %bb.7:
	vpbroadcastb	xmm2, edx
	vpcmpeqb	k0, xmm2, xmmword ptr [rcx]
	vpcmpeqb	k1, xmm2, xmmword ptr [rcx + 16]
	mov	r9, r8
	and	r9, -32
	vpmovm2d	zmm0, k0
	vpmovm2d	zmm1, k1
	vpsrld	zmm0, zmm0, 31
	vpsrld	zmm1, zmm1, 31
	cmp	r9, 32
	je	.LBB2_11
# %bb.8:
	vpcmpeqb	k0, xmm2, xmmword ptr [rcx + 32]
	vpcmpeqb	k1, xmm2, xmmword ptr [rcx + 48]
	mov	rax, r9
	add	rax, -64
	vpmovm2d	zmm3, k0
	vpsubd	zmm0, zmm0, zmm3
	vpmovm2d	zmm3, k1
	vpsubd	zmm1, zmm1, zmm3
	je	.LBB2_11
# %bb.9:
	xor	r10d, r10d
.LBB2_10:                               # =>This Inner Loop Header: Depth=1
	vpcmpeqb	k0, xmm2, xmmword ptr [rcx + r10 + 64]
	vpcmpeqb	k1, xmm2, xmmword ptr [rcx + r10 + 80]
	add	r10, 32
	vpmovm2d	zmm3, k0
	vpsubd	zmm0, zmm0, zmm3
	vpmovm2d	zmm3, k1
	vpsubd	zmm1, zmm1, zmm3
	cmp	rax, r10
	jne	.LBB2_10
.LBB2_11:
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
	je	.LBB2_19
# %bb.12:
	mov	r10, r9
	test	r8b, 24
	je	.LBB2_4
.LBB2_13:
	vmovq	xmm2, qword ptr [rcx + r9]      # xmm2 = mem[0],zero
	vpbroadcastb	xmm1, edx
	vmovd	xmm0, eax
	mov	r10, r8
	and	r10, -8
	lea	rax, [r9 + 8]
	vpcmpeqb	k0, xmm2, xmm1
	vpmovm2d	ymm2, k0
	vpsubd	ymm0, ymm0, ymm2
	cmp	rax, r10
	je	.LBB2_17
# %bb.14:
	vmovq	xmm2, qword ptr [rcx + r9 + 8]  # xmm2 = mem[0],zero
	lea	rax, [r9 + 16]
	vpcmpeqb	k0, xmm2, xmm1
	vpmovm2d	ymm2, k0
	vpsubd	ymm0, ymm0, ymm2
	cmp	rax, r10
	je	.LBB2_17
# %bb.15:
	vmovq	xmm2, qword ptr [rcx + r9 + 16] # xmm2 = mem[0],zero
	or	r9, 24
	vpcmpeqb	k0, xmm2, xmm1
	vpmovm2d	ymm2, k0
	vpsubd	ymm0, ymm0, ymm2
	cmp	r9, r10
	je	.LBB2_17
.LBB2_16:                               # =>This Inner Loop Header: Depth=1
	vmovq	xmm2, qword ptr [rcx + r9]      # xmm2 = mem[0],zero
	add	r9, 8
	vpcmpeqb	k0, xmm2, xmm1
	vpmovm2d	ymm2, k0
	vpsubd	ymm0, ymm0, ymm2
	cmp	r10, r9
	jne	.LBB2_16
.LBB2_17:
	vextracti128	xmm1, ymm0, 1
	vpaddd	xmm0, xmm0, xmm1
	vpshufd	xmm1, xmm0, 238                 # xmm1 = xmm0[2,3,2,3]
	vpaddd	xmm0, xmm0, xmm1
	vpshufd	xmm1, xmm0, 85                  # xmm1 = xmm0[1,1,1,1]
	vpaddd	xmm0, xmm0, xmm1
	vmovd	eax, xmm0
.LBB2_18:
	cmp	r8, r10
	jne	.LBB2_4
.LBB2_19:
	vzeroupper
	ret
.LBB2_3:
	xor	r10d, r10d
	xor	eax, eax
.LBB2_4:
	xor	r9d, r9d
	cmp	byte ptr [rcx + r10], dl
	sete	r9b
	inc	r10
	add	eax, r9d
	jmp	.LBB2_18
.LBB2_6:
	xor	r9d, r9d
	xor	eax, eax
	jmp	.LBB2_13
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
.LCPI3_2:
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
	.section	.text$hot,"xr",one_only,k_blend_u8_w512,unique,3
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
	je	.LBB3_19
# %bb.1:
	movzx	eax, r8b
	mov	r8d, eax
	xor	r8d, 255
	cmp	r9, 8
	jb	.LBB3_2
# %bb.3:
	cmp	r9, 32
	jb	.LBB3_4
# %bb.5:
	vpmovzxbw	zmm2, ymmword ptr [rdx] # zmm2 = mem[0],zero,mem[1],zero,mem[2],zero,mem[3],zero,mem[4],zero,mem[5],zero,mem[6],zero,mem[7],zero,mem[8],zero,mem[9],zero,mem[10],zero,mem[11],zero,mem[12],zero,mem[13],zero,mem[14],zero,mem[15],zero,mem[16],zero,mem[17],zero,mem[18],zero,mem[19],zero,mem[20],zero,mem[21],zero,mem[22],zero,mem[23],zero,mem[24],zero,mem[25],zero,mem[26],zero,mem[27],zero,mem[28],zero,mem[29],zero,mem[30],zero,mem[31],zero
	vpmovzxbw	zmm3, ymmword ptr [rcx] # zmm3 = mem[0],zero,mem[1],zero,mem[2],zero,mem[3],zero,mem[4],zero,mem[5],zero,mem[6],zero,mem[7],zero,mem[8],zero,mem[9],zero,mem[10],zero,mem[11],zero,mem[12],zero,mem[13],zero,mem[14],zero,mem[15],zero,mem[16],zero,mem[17],zero,mem[18],zero,mem[19],zero,mem[20],zero,mem[21],zero,mem[22],zero,mem[23],zero,mem[24],zero,mem[25],zero,mem[26],zero,mem[27],zero,mem[28],zero,mem[29],zero,mem[30],zero,mem[31],zero
	vpbroadcastw	zmm0, eax
	vpbroadcastw	zmm1, r8d
	mov	r10, r9
	and	r10, -32
	vpmullw	zmm2, zmm0, zmm2
	vpmullw	zmm3, zmm1, zmm3
	vpaddw	zmm2, zmm2, zmm3
	vpaddw	zmm2, zmm2, zmmword ptr [rip + .LCPI3_0] # [128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128]
	vpsrlw	zmm2, zmm2, 8
	vpmovwb	ymmword ptr [rcx], zmm2
	cmp	r10, 32
	je	.LBB3_9
# %bb.6:
	vpmovzxbw	zmm2, ymmword ptr [rdx + 32] # zmm2 = mem[0],zero,mem[1],zero,mem[2],zero,mem[3],zero,mem[4],zero,mem[5],zero,mem[6],zero,mem[7],zero,mem[8],zero,mem[9],zero,mem[10],zero,mem[11],zero,mem[12],zero,mem[13],zero,mem[14],zero,mem[15],zero,mem[16],zero,mem[17],zero,mem[18],zero,mem[19],zero,mem[20],zero,mem[21],zero,mem[22],zero,mem[23],zero,mem[24],zero,mem[25],zero,mem[26],zero,mem[27],zero,mem[28],zero,mem[29],zero,mem[30],zero,mem[31],zero
	vpmovzxbw	zmm3, ymmword ptr [rcx + 32] # zmm3 = mem[0],zero,mem[1],zero,mem[2],zero,mem[3],zero,mem[4],zero,mem[5],zero,mem[6],zero,mem[7],zero,mem[8],zero,mem[9],zero,mem[10],zero,mem[11],zero,mem[12],zero,mem[13],zero,mem[14],zero,mem[15],zero,mem[16],zero,mem[17],zero,mem[18],zero,mem[19],zero,mem[20],zero,mem[21],zero,mem[22],zero,mem[23],zero,mem[24],zero,mem[25],zero,mem[26],zero,mem[27],zero,mem[28],zero,mem[29],zero,mem[30],zero,mem[31],zero
	vpmullw	zmm2, zmm0, zmm2
	vpmullw	zmm3, zmm1, zmm3
	vpaddw	zmm2, zmm2, zmm3
	vpaddw	zmm2, zmm2, zmmword ptr [rip + .LCPI3_0] # [128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128]
	vpsrlw	zmm2, zmm2, 8
	vpmovwb	ymmword ptr [rcx + 32], zmm2
	cmp	r10, 64
	je	.LBB3_9
# %bb.7:
	vbroadcasti32x4	zmm2, xmmword ptr [rip + __xmm@00800080008000800080008000800080] # zmm2 = [128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128]
                                        # zmm2 = mem[0,1,2,3,0,1,2,3,0,1,2,3,0,1,2,3]
	mov	r11d, 64
.LBB3_8:                                # =>This Inner Loop Header: Depth=1
	vpmovzxbw	zmm3, ymmword ptr [rdx + r11] # zmm3 = mem[0],zero,mem[1],zero,mem[2],zero,mem[3],zero,mem[4],zero,mem[5],zero,mem[6],zero,mem[7],zero,mem[8],zero,mem[9],zero,mem[10],zero,mem[11],zero,mem[12],zero,mem[13],zero,mem[14],zero,mem[15],zero,mem[16],zero,mem[17],zero,mem[18],zero,mem[19],zero,mem[20],zero,mem[21],zero,mem[22],zero,mem[23],zero,mem[24],zero,mem[25],zero,mem[26],zero,mem[27],zero,mem[28],zero,mem[29],zero,mem[30],zero,mem[31],zero
	vpmovzxbw	zmm4, ymmword ptr [rcx + r11] # zmm4 = mem[0],zero,mem[1],zero,mem[2],zero,mem[3],zero,mem[4],zero,mem[5],zero,mem[6],zero,mem[7],zero,mem[8],zero,mem[9],zero,mem[10],zero,mem[11],zero,mem[12],zero,mem[13],zero,mem[14],zero,mem[15],zero,mem[16],zero,mem[17],zero,mem[18],zero,mem[19],zero,mem[20],zero,mem[21],zero,mem[22],zero,mem[23],zero,mem[24],zero,mem[25],zero,mem[26],zero,mem[27],zero,mem[28],zero,mem[29],zero,mem[30],zero,mem[31],zero
	vpmullw	zmm3, zmm0, zmm3
	vpmullw	zmm4, zmm1, zmm4
	vpaddw	zmm3, zmm3, zmm4
	vpaddw	zmm3, zmm3, zmm2
	vpsrlw	zmm3, zmm3, 8
	vpmovwb	ymmword ptr [rcx + r11], zmm3
	add	r11, 32
	cmp	r10, r11
	jne	.LBB3_8
.LBB3_9:
	cmp	r9, r10
	je	.LBB3_19
# %bb.10:
	mov	rsi, r10
	test	r9b, 24
	je	.LBB3_17
.LBB3_11:
	vpmovzxbw	xmm2, qword ptr [rdx + r10] # xmm2 = mem[0],zero,mem[1],zero,mem[2],zero,mem[3],zero,mem[4],zero,mem[5],zero,mem[6],zero,mem[7],zero
	vpmovzxbw	xmm3, qword ptr [rcx + r10] # xmm3 = mem[0],zero,mem[1],zero,mem[2],zero,mem[3],zero,mem[4],zero,mem[5],zero,mem[6],zero,mem[7],zero
	vpbroadcastw	xmm0, eax
	vpbroadcastw	xmm1, r8d
	mov	rsi, r9
	and	rsi, -8
	lea	r11, [r10 + 8]
	vpmullw	xmm2, xmm0, xmm2
	vpmullw	xmm3, xmm1, xmm3
	vpaddw	xmm2, xmm2, xmm3
	vpaddw	xmm2, xmm2, xmmword ptr [rip + __xmm@00800080008000800080008000800080] # [128,128,128,128,128,128,128,128]
	vpsrlw	xmm2, xmm2, 8
	vpmovwb	qword ptr [rcx + r10], xmm2
	cmp	r11, rsi
	je	.LBB3_16
# %bb.12:
	vpmovzxbw	xmm2, qword ptr [rdx + r10 + 8] # xmm2 = mem[0],zero,mem[1],zero,mem[2],zero,mem[3],zero,mem[4],zero,mem[5],zero,mem[6],zero,mem[7],zero
	vpmovzxbw	xmm3, qword ptr [rcx + r10 + 8] # xmm3 = mem[0],zero,mem[1],zero,mem[2],zero,mem[3],zero,mem[4],zero,mem[5],zero,mem[6],zero,mem[7],zero
	lea	r11, [r10 + 16]
	vpmullw	xmm2, xmm0, xmm2
	vpmullw	xmm3, xmm1, xmm3
	vpaddw	xmm2, xmm2, xmm3
	vpaddw	xmm2, xmm2, xmmword ptr [rip + __xmm@00800080008000800080008000800080] # [128,128,128,128,128,128,128,128]
	vpsrlw	xmm2, xmm2, 8
	vpmovwb	qword ptr [rcx + r10 + 8], xmm2
	cmp	r11, rsi
	je	.LBB3_16
# %bb.13:
	vpmovzxbw	xmm2, qword ptr [rdx + r10 + 16] # xmm2 = mem[0],zero,mem[1],zero,mem[2],zero,mem[3],zero,mem[4],zero,mem[5],zero,mem[6],zero,mem[7],zero
	vpmovzxbw	xmm3, qword ptr [rcx + r10 + 16] # xmm3 = mem[0],zero,mem[1],zero,mem[2],zero,mem[3],zero,mem[4],zero,mem[5],zero,mem[6],zero,mem[7],zero
	vpmullw	xmm2, xmm0, xmm2
	vpmullw	xmm3, xmm1, xmm3
	vpaddw	xmm2, xmm2, xmm3
	vpaddw	xmm2, xmm2, xmmword ptr [rip + __xmm@00800080008000800080008000800080] # [128,128,128,128,128,128,128,128]
	vpsrlw	xmm2, xmm2, 8
	vpmovwb	qword ptr [rcx + r10 + 16], xmm2
	or	r10, 24
	cmp	r10, rsi
	je	.LBB3_16
# %bb.14:
	vpbroadcastw	xmm2, word ptr [rip + .LCPI3_2] # xmm2 = [128,128,128,128,128,128,128,128]
.LBB3_15:                               # =>This Inner Loop Header: Depth=1
	vpmovzxbw	xmm3, qword ptr [rdx + r10] # xmm3 = mem[0],zero,mem[1],zero,mem[2],zero,mem[3],zero,mem[4],zero,mem[5],zero,mem[6],zero,mem[7],zero
	vpmovzxbw	xmm4, qword ptr [rcx + r10] # xmm4 = mem[0],zero,mem[1],zero,mem[2],zero,mem[3],zero,mem[4],zero,mem[5],zero,mem[6],zero,mem[7],zero
	vpmullw	xmm3, xmm0, xmm3
	vpmullw	xmm4, xmm1, xmm4
	vpaddw	xmm3, xmm3, xmm4
	vpaddw	xmm3, xmm3, xmm2
	vpsrlw	xmm3, xmm3, 8
	vpmovwb	qword ptr [rcx + r10], xmm3
	add	r10, 8
	cmp	rsi, r10
	jne	.LBB3_15
.LBB3_16:
	cmp	r9, rsi
	je	.LBB3_19
.LBB3_17:
	movzx	eax, ax
	movzx	r8d, r8w
.LBB3_18:                               # =>This Inner Loop Header: Depth=1
	movzx	r10d, byte ptr [rdx + rsi]
	movzx	r11d, byte ptr [rcx + rsi]
	imul	r10d, eax
	imul	r11d, r8d
	lea	ebx, [r10 + r11 + 128]
	mov	byte ptr [rcx + rsi], bh
	inc	rsi
	cmp	r9, rsi
	jne	.LBB3_18
.LBB3_19:
	.seh_startepilogue
	pop	rbx
	pop	rsi
	.seh_endepilogue
	vzeroupper
	ret
.LBB3_2:
	xor	esi, esi
	jmp	.LBB3_17
.LBB3_4:
	xor	r10d, r10d
	jmp	.LBB3_11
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
	.long	262144                          # Flags and language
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
