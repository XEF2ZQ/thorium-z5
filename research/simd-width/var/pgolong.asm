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
	je	.LBB0_22
# %bb.1:
	cmp	r9, 8
	jb	.LBB0_2
# %bb.3:
	cmp	r9, 64
	jb	.LBB0_4
# %bb.5:
	vbroadcastss	zmm0, xmm2
	mov	r8, r9
	and	r8, -64
	xor	eax, eax
	.p2align	4
.LBB0_6:                                # =>This Inner Loop Header: Depth=1
	vmovups	zmm1, zmmword ptr [rdx + 4*rax]
	vmovups	zmm3, zmmword ptr [rdx + 4*rax + 64]
	vmovups	zmm4, zmmword ptr [rdx + 4*rax + 128]
	vmovups	zmm5, zmmword ptr [rdx + 4*rax + 192]
	vfmadd213ps	zmm1, zmm0, zmmword ptr [rcx + 4*rax] # zmm1 = (zmm0 * zmm1) + mem
	vfmadd213ps	zmm3, zmm0, zmmword ptr [rcx + 4*rax + 64] # zmm3 = (zmm0 * zmm3) + mem
	vfmadd213ps	zmm4, zmm0, zmmword ptr [rcx + 4*rax + 128] # zmm4 = (zmm0 * zmm4) + mem
	vfmadd213ps	zmm5, zmm0, zmmword ptr [rcx + 4*rax + 192] # zmm5 = (zmm0 * zmm5) + mem
	vmovups	zmmword ptr [rcx + 4*rax], zmm1
	vmovups	zmmword ptr [rcx + 4*rax + 64], zmm3
	vmovups	zmmword ptr [rcx + 4*rax + 128], zmm4
	vmovups	zmmword ptr [rcx + 4*rax + 192], zmm5
	add	rax, 64
	cmp	r8, rax
	jne	.LBB0_6
# %bb.7:
	cmp	r9, r8
	je	.LBB0_22
# %bb.8:
	mov	rax, r8
	test	r9b, 56
	je	.LBB0_14
.LBB0_9:
	vmovups	ymm1, ymmword ptr [rdx + 4*r8]
	vbroadcastss	ymm0, xmm2
	mov	rax, r9
	and	rax, -8
	lea	r10, [r8 + 8]
	vfmadd213ps	ymm1, ymm0, ymmword ptr [rcx + 4*r8] # ymm1 = (ymm0 * ymm1) + mem
	vmovups	ymmword ptr [rcx + 4*r8], ymm1
	cmp	r10, rax
	je	.LBB0_13
# %bb.10:
	vmovups	ymm1, ymmword ptr [rdx + 4*r10]
	vfmadd213ps	ymm1, ymm0, ymmword ptr [rcx + 4*r10] # ymm1 = (ymm0 * ymm1) + mem
	vmovups	ymmword ptr [rcx + 4*r10], ymm1
	lea	r10, [r8 + 16]
	cmp	r10, rax
	je	.LBB0_13
# %bb.11:
	vmovups	ymm1, ymmword ptr [rdx + 4*r10]
	or	r8, 24
	vfmadd213ps	ymm1, ymm0, ymmword ptr [rcx + 4*r10] # ymm1 = (ymm0 * ymm1) + mem
	vmovups	ymmword ptr [rcx + 4*r10], ymm1
	cmp	r8, rax
	je	.LBB0_13
.LBB0_12:                               # =>This Inner Loop Header: Depth=1
	vmovups	ymm1, ymmword ptr [rdx + 4*r8]
	vfmadd213ps	ymm1, ymm0, ymmword ptr [rcx + 4*r8] # ymm1 = (ymm0 * ymm1) + mem
	vmovups	ymmword ptr [rcx + 4*r8], ymm1
	add	r8, 8
	cmp	rax, r8
	jne	.LBB0_12
.LBB0_13:
	cmp	r9, rax
	je	.LBB0_22
.LBB0_14:
	vmovss	xmm0, dword ptr [rdx + 4*rax]   # xmm0 = mem[0],zero,zero,zero
	lea	r8, [rax + 1]
	vfmadd213ss	xmm0, xmm2, dword ptr [rcx + 4*rax] # xmm0 = (xmm2 * xmm0) + mem
	vmovss	dword ptr [rcx + 4*rax], xmm0
	cmp	r8, r9
	je	.LBB0_22
# %bb.15:
	vmovss	xmm0, dword ptr [rdx + 4*r8]    # xmm0 = mem[0],zero,zero,zero
	vfmadd213ss	xmm0, xmm2, dword ptr [rcx + 4*r8] # xmm0 = (xmm2 * xmm0) + mem
	vmovss	dword ptr [rcx + 4*r8], xmm0
	lea	r8, [rax + 2]
	cmp	r8, r9
	je	.LBB0_22
# %bb.16:
	vmovss	xmm0, dword ptr [rdx + 4*r8]    # xmm0 = mem[0],zero,zero,zero
	vfmadd213ss	xmm0, xmm2, dword ptr [rcx + 4*r8] # xmm0 = (xmm2 * xmm0) + mem
	vmovss	dword ptr [rcx + 4*r8], xmm0
	lea	r8, [rax + 3]
	cmp	r8, r9
	je	.LBB0_22
# %bb.17:
	vmovss	xmm0, dword ptr [rdx + 4*r8]    # xmm0 = mem[0],zero,zero,zero
	vfmadd213ss	xmm0, xmm2, dword ptr [rcx + 4*r8] # xmm0 = (xmm2 * xmm0) + mem
	vmovss	dword ptr [rcx + 4*r8], xmm0
	lea	r8, [rax + 4]
	cmp	r8, r9
	je	.LBB0_22
# %bb.18:
	vmovss	xmm0, dword ptr [rdx + 4*r8]    # xmm0 = mem[0],zero,zero,zero
	vfmadd213ss	xmm0, xmm2, dword ptr [rcx + 4*r8] # xmm0 = (xmm2 * xmm0) + mem
	vmovss	dword ptr [rcx + 4*r8], xmm0
	lea	r8, [rax + 5]
	cmp	r8, r9
	je	.LBB0_22
# %bb.19:
	vmovss	xmm0, dword ptr [rdx + 4*r8]    # xmm0 = mem[0],zero,zero,zero
	vfmadd213ss	xmm0, xmm2, dword ptr [rcx + 4*r8] # xmm0 = (xmm2 * xmm0) + mem
	vmovss	dword ptr [rcx + 4*r8], xmm0
	lea	r8, [rax + 6]
	cmp	r8, r9
	je	.LBB0_22
# %bb.20:
	vmovss	xmm0, dword ptr [rdx + 4*r8]    # xmm0 = mem[0],zero,zero,zero
	or	rax, 7
	vfmadd213ss	xmm0, xmm2, dword ptr [rcx + 4*r8] # xmm0 = (xmm2 * xmm0) + mem
	vmovss	dword ptr [rcx + 4*r8], xmm0
	cmp	rax, r9
	je	.LBB0_22
	.p2align	4
.LBB0_21:                               # =>This Inner Loop Header: Depth=1
	vmovss	xmm0, dword ptr [rdx + 4*rax]   # xmm0 = mem[0],zero,zero,zero
	vfmadd213ss	xmm0, xmm2, dword ptr [rcx + 4*rax] # xmm0 = (xmm2 * xmm0) + mem
	vmovss	dword ptr [rcx + 4*rax], xmm0
	inc	rax
	cmp	r9, rax
	jne	.LBB0_21
.LBB0_22:
	vzeroupper
	ret
.LBB0_2:
	xor	eax, eax
	jmp	.LBB0_14
.LBB0_4:
	xor	r8d, r8d
	jmp	.LBB0_9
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
	cmp	rdx, 8
	jb	.LBB1_3
# %bb.4:
	cmp	rdx, 64
	jb	.LBB1_5
# %bb.6:
	mov	r9, rdx
	and	r9, -64
	vpxor	xmm0, xmm0, xmm0
	xor	eax, eax
	vpxor	xmm1, xmm1, xmm1
	vpxor	xmm2, xmm2, xmm2
	vpxor	xmm3, xmm3, xmm3
	.p2align	4
.LBB1_7:                                # =>This Inner Loop Header: Depth=1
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
	cmp	r9, rax
	jne	.LBB1_7
# %bb.8:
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
	cmp	rdx, r9
	je	.LBB1_24
# %bb.9:
	mov	r8, r9
	test	dl, 56
	je	.LBB1_15
.LBB1_10:
	vmovdqu	ymm1, ymmword ptr [rcx + 4*r9]
	vmovd	xmm0, eax
	mov	r8, rdx
	and	r8, -8
	lea	rax, [r9 + 8]
	vpsrld	ymm2, ymm1, 3
	vpxor	ymm1, ymm2, ymm1
	vpaddd	ymm0, ymm1, ymm0
	cmp	rax, r8
	je	.LBB1_14
# %bb.11:
	vmovdqu	ymm1, ymmword ptr [rcx + 4*rax]
	lea	rax, [r9 + 16]
	vpsrld	ymm2, ymm1, 3
	vpxor	ymm1, ymm2, ymm1
	vpaddd	ymm0, ymm1, ymm0
	cmp	rax, r8
	je	.LBB1_14
# %bb.12:
	vmovdqu	ymm1, ymmword ptr [rcx + 4*rax]
	or	r9, 24
	vpsrld	ymm2, ymm1, 3
	vpxor	ymm1, ymm2, ymm1
	vpaddd	ymm0, ymm1, ymm0
	cmp	r9, r8
	je	.LBB1_14
.LBB1_13:                               # =>This Inner Loop Header: Depth=1
	vmovdqu	ymm1, ymmword ptr [rcx + 4*r9]
	add	r9, 8
	vpsrld	ymm2, ymm1, 3
	vpxor	ymm1, ymm2, ymm1
	vpaddd	ymm0, ymm1, ymm0
	cmp	r8, r9
	jne	.LBB1_13
.LBB1_14:
	vextracti128	xmm1, ymm0, 1
	vpaddd	xmm0, xmm0, xmm1
	vpshufd	xmm1, xmm0, 238                 # xmm1 = xmm0[2,3,2,3]
	vpaddd	xmm0, xmm0, xmm1
	vpshufd	xmm1, xmm0, 85                  # xmm1 = xmm0[1,1,1,1]
	vpaddd	xmm0, xmm0, xmm1
	vmovd	eax, xmm0
	cmp	rdx, r8
	je	.LBB1_24
.LBB1_15:
	mov	r10d, dword ptr [rcx + 4*r8]
	mov	r9d, eax
	mov	eax, r10d
	shr	eax, 3
	xor	eax, r10d
	add	eax, r9d
	lea	r9, [r8 + 1]
	cmp	r9, rdx
	je	.LBB1_24
# %bb.16:
	mov	r9d, dword ptr [rcx + 4*r9]
	mov	r10d, r9d
	shr	r10d, 3
	xor	r10d, r9d
	lea	r9, [r8 + 2]
	add	eax, r10d
	cmp	r9, rdx
	je	.LBB1_24
# %bb.17:
	mov	r9d, dword ptr [rcx + 4*r9]
	mov	r10d, r9d
	shr	r10d, 3
	xor	r10d, r9d
	lea	r9, [r8 + 3]
	add	eax, r10d
	cmp	r9, rdx
	je	.LBB1_24
# %bb.18:
	mov	r9d, dword ptr [rcx + 4*r9]
	mov	r10d, r9d
	shr	r10d, 3
	xor	r10d, r9d
	lea	r9, [r8 + 4]
	add	eax, r10d
	cmp	r9, rdx
	je	.LBB1_24
# %bb.19:
	mov	r9d, dword ptr [rcx + 4*r9]
	mov	r10d, r9d
	shr	r10d, 3
	xor	r10d, r9d
	lea	r9, [r8 + 5]
	add	eax, r10d
	cmp	r9, rdx
	je	.LBB1_24
# %bb.20:
	mov	r10d, dword ptr [rcx + 4*r9]
	mov	r9d, r10d
	shr	r9d, 3
	xor	r9d, r10d
	add	r9d, eax
	lea	rax, [r8 + 6]
	cmp	rax, rdx
	je	.LBB1_21
# %bb.22:
	mov	r10d, dword ptr [rcx + 4*rax]
	or	r8, 7
	mov	eax, r10d
	shr	eax, 3
	xor	eax, r10d
	add	eax, r9d
	cmp	r8, rdx
	je	.LBB1_24
	.p2align	4
.LBB1_23:                               # =>This Inner Loop Header: Depth=1
	mov	r9d, dword ptr [rcx + 4*r8]
	inc	r8
	mov	r10d, r9d
	shr	r10d, 3
	xor	r10d, r9d
	add	eax, r10d
	cmp	rdx, r8
	jne	.LBB1_23
.LBB1_24:
	vzeroupper
	ret
.LBB1_21:
	mov	eax, r9d
	vzeroupper
	ret
.LBB1_3:
	xor	r8d, r8d
	xor	eax, eax
	jmp	.LBB1_15
.LBB1_5:
	xor	r9d, r9d
	xor	eax, eax
	jmp	.LBB1_10
.LBB1_1:
	xor	eax, eax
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
	cmp	r8, 8
	jb	.LBB2_3
# %bb.4:
	cmp	r8, 64
	jb	.LBB2_5
# %bb.6:
	mov	r10, r8
	and	r10, -64
	vpbroadcastb	xmm1, edx
	vpxor	xmm0, xmm0, xmm0
	xor	eax, eax
	vpxor	xmm2, xmm2, xmm2
	vpxor	xmm3, xmm3, xmm3
	vpxor	xmm4, xmm4, xmm4
	.p2align	4
.LBB2_7:                                # =>This Inner Loop Header: Depth=1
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
	cmp	r10, rax
	jne	.LBB2_7
# %bb.8:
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
	cmp	r8, r10
	je	.LBB2_26
# %bb.9:
	mov	r9, r10
	test	r8b, 56
	je	.LBB2_19
.LBB2_10:
	vmovq	xmm2, qword ptr [rcx + r10]     # xmm2 = mem[0],zero
	vpbroadcastb	xmm1, edx
	vmovd	xmm0, eax
	mov	r9, r8
	and	r9, -8
	lea	rax, [r10 + 8]
	vpcmpeqb	k0, xmm2, xmm1
	vpmovm2d	ymm2, k0
	vpsubd	ymm0, ymm0, ymm2
	cmp	rax, r9
	je	.LBB2_18
# %bb.11:
	vmovq	xmm2, qword ptr [rcx + r10 + 8] # xmm2 = mem[0],zero
	lea	rax, [r10 + 16]
	vpcmpeqb	k0, xmm2, xmm1
	vpmovm2d	ymm2, k0
	vpsubd	ymm0, ymm0, ymm2
	cmp	rax, r9
	je	.LBB2_18
# %bb.12:
	vmovq	xmm2, qword ptr [rcx + r10 + 16] # xmm2 = mem[0],zero
	lea	rax, [r10 + 24]
	vpcmpeqb	k0, xmm2, xmm1
	vpmovm2d	ymm2, k0
	vpsubd	ymm0, ymm0, ymm2
	cmp	rax, r9
	je	.LBB2_18
# %bb.13:
	vmovq	xmm2, qword ptr [rcx + r10 + 24] # xmm2 = mem[0],zero
	lea	rax, [r10 + 32]
	vpcmpeqb	k0, xmm2, xmm1
	vpmovm2d	ymm2, k0
	vpsubd	ymm0, ymm0, ymm2
	cmp	rax, r9
	je	.LBB2_18
# %bb.14:
	vmovq	xmm2, qword ptr [rcx + r10 + 32] # xmm2 = mem[0],zero
	lea	rax, [r10 + 40]
	vpcmpeqb	k0, xmm2, xmm1
	vpmovm2d	ymm2, k0
	vpsubd	ymm0, ymm0, ymm2
	cmp	rax, r9
	je	.LBB2_18
# %bb.15:
	vmovq	xmm2, qword ptr [rcx + r10 + 40] # xmm2 = mem[0],zero
	lea	rax, [r10 + 48]
	vpcmpeqb	k0, xmm2, xmm1
	vpmovm2d	ymm2, k0
	vpsubd	ymm0, ymm0, ymm2
	cmp	rax, r9
	je	.LBB2_18
# %bb.16:
	vmovq	xmm2, qword ptr [rcx + r10 + 48] # xmm2 = mem[0],zero
	or	r10, 56
	vpcmpeqb	k0, xmm2, xmm1
	vpmovm2d	ymm2, k0
	vpsubd	ymm0, ymm0, ymm2
	cmp	r10, r9
	je	.LBB2_18
	.p2align	4
.LBB2_17:                               # =>This Inner Loop Header: Depth=1
	vmovq	xmm2, qword ptr [rcx + r10]     # xmm2 = mem[0],zero
	add	r10, 8
	vpcmpeqb	k0, xmm2, xmm1
	vpmovm2d	ymm2, k0
	vpsubd	ymm0, ymm0, ymm2
	cmp	r9, r10
	jne	.LBB2_17
.LBB2_18:
	vextracti128	xmm1, ymm0, 1
	vpaddd	xmm0, xmm0, xmm1
	vpshufd	xmm1, xmm0, 238                 # xmm1 = xmm0[2,3,2,3]
	vpaddd	xmm0, xmm0, xmm1
	vpshufd	xmm1, xmm0, 85                  # xmm1 = xmm0[1,1,1,1]
	vpaddd	xmm0, xmm0, xmm1
	vmovd	eax, xmm0
	cmp	r8, r9
	je	.LBB2_26
.LBB2_19:
	mov	r10d, eax
	xor	eax, eax
	cmp	byte ptr [rcx + r9], dl
	lea	r11, [r9 + 1]
	sete	al
	add	eax, r10d
	cmp	r11, r8
	je	.LBB2_26
# %bb.20:
	xor	r10d, r10d
	cmp	byte ptr [rcx + r9 + 1], dl
	lea	r11, [r9 + 2]
	sete	r10b
	add	eax, r10d
	cmp	r11, r8
	je	.LBB2_26
# %bb.21:
	xor	r10d, r10d
	cmp	byte ptr [rcx + r9 + 2], dl
	lea	r11, [r9 + 3]
	sete	r10b
	add	eax, r10d
	cmp	r11, r8
	je	.LBB2_26
# %bb.22:
	xor	r10d, r10d
	cmp	byte ptr [rcx + r9 + 3], dl
	lea	r11, [r9 + 4]
	sete	r10b
	add	eax, r10d
	cmp	r11, r8
	je	.LBB2_26
# %bb.23:
	xor	r10d, r10d
	cmp	byte ptr [rcx + r9 + 4], dl
	lea	r11, [r9 + 5]
	sete	r10b
	add	eax, r10d
	cmp	r11, r8
	je	.LBB2_26
# %bb.24:
	xor	r10d, r10d
	cmp	byte ptr [rcx + r9 + 5], dl
	sete	r10b
	or	r9, 6
	add	eax, r10d
	cmp	r9, r8
	je	.LBB2_26
	.p2align	4
.LBB2_25:                               # =>This Inner Loop Header: Depth=1
	xor	r10d, r10d
	cmp	byte ptr [rcx + r9], dl
	sete	r10b
	inc	r9
	add	eax, r10d
	cmp	r8, r9
	jne	.LBB2_25
.LBB2_26:
	vzeroupper
	ret
.LBB2_3:
	xor	r9d, r9d
	xor	eax, eax
	jmp	.LBB2_19
.LBB2_5:
	xor	r10d, r10d
	xor	eax, eax
	jmp	.LBB2_10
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
	je	.LBB3_21
# %bb.1:
	movzx	eax, r8b
	mov	r8d, eax
	xor	r8d, 255
	cmp	r9, 16
	jb	.LBB3_2
# %bb.3:
	cmp	r9, 128
	jb	.LBB3_4
# %bb.5:
	vbroadcasti32x4	zmm2, xmmword ptr [rip + __xmm@00800080008000800080008000800080] # zmm2 = [128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128]
                                        # zmm2 = mem[0,1,2,3,0,1,2,3,0,1,2,3,0,1,2,3]
	mov	r10, r9
	and	r10, -128
	vpbroadcastw	zmm0, eax
	vpbroadcastw	zmm1, r8d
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
	cmp	r10, r11
	jne	.LBB3_6
# %bb.7:
	cmp	r9, r10
	je	.LBB3_21
# %bb.8:
	mov	rsi, r10
	test	r9b, 112
	je	.LBB3_19
.LBB3_9:
	vpmovzxbw	ymm2, xmmword ptr [rdx + r10] # ymm2 = mem[0],zero,mem[1],zero,mem[2],zero,mem[3],zero,mem[4],zero,mem[5],zero,mem[6],zero,mem[7],zero,mem[8],zero,mem[9],zero,mem[10],zero,mem[11],zero,mem[12],zero,mem[13],zero,mem[14],zero,mem[15],zero
	vpmovzxbw	ymm3, xmmword ptr [rcx + r10] # ymm3 = mem[0],zero,mem[1],zero,mem[2],zero,mem[3],zero,mem[4],zero,mem[5],zero,mem[6],zero,mem[7],zero,mem[8],zero,mem[9],zero,mem[10],zero,mem[11],zero,mem[12],zero,mem[13],zero,mem[14],zero,mem[15],zero
	vpbroadcastw	ymm0, eax
	vpbroadcastw	ymm1, r8d
	mov	rsi, r9
	and	rsi, -16
	lea	r11, [r10 + 16]
	vpmullw	ymm2, ymm0, ymm2
	vpmullw	ymm3, ymm1, ymm3
	vpaddw	ymm2, ymm2, ymm3
	vpaddw	ymm2, ymm2, ymmword ptr [rip + __ymm@0080008000800080008000800080008000800080008000800080008000800080] # [128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128]
	vpsrlw	ymm2, ymm2, 8
	vpmovwb	xmmword ptr [rcx + r10], ymm2
	cmp	r11, rsi
	je	.LBB3_18
# %bb.10:
	vpmovzxbw	ymm2, xmmword ptr [rdx + r10 + 16] # ymm2 = mem[0],zero,mem[1],zero,mem[2],zero,mem[3],zero,mem[4],zero,mem[5],zero,mem[6],zero,mem[7],zero,mem[8],zero,mem[9],zero,mem[10],zero,mem[11],zero,mem[12],zero,mem[13],zero,mem[14],zero,mem[15],zero
	vpmovzxbw	ymm3, xmmword ptr [rcx + r10 + 16] # ymm3 = mem[0],zero,mem[1],zero,mem[2],zero,mem[3],zero,mem[4],zero,mem[5],zero,mem[6],zero,mem[7],zero,mem[8],zero,mem[9],zero,mem[10],zero,mem[11],zero,mem[12],zero,mem[13],zero,mem[14],zero,mem[15],zero
	lea	r11, [r10 + 32]
	vpmullw	ymm2, ymm0, ymm2
	vpmullw	ymm3, ymm1, ymm3
	vpaddw	ymm2, ymm2, ymm3
	vpaddw	ymm2, ymm2, ymmword ptr [rip + __ymm@0080008000800080008000800080008000800080008000800080008000800080] # [128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128]
	vpsrlw	ymm2, ymm2, 8
	vpmovwb	xmmword ptr [rcx + r10 + 16], ymm2
	cmp	r11, rsi
	je	.LBB3_18
# %bb.11:
	vpmovzxbw	ymm2, xmmword ptr [rdx + r10 + 32] # ymm2 = mem[0],zero,mem[1],zero,mem[2],zero,mem[3],zero,mem[4],zero,mem[5],zero,mem[6],zero,mem[7],zero,mem[8],zero,mem[9],zero,mem[10],zero,mem[11],zero,mem[12],zero,mem[13],zero,mem[14],zero,mem[15],zero
	vpmovzxbw	ymm3, xmmword ptr [rcx + r10 + 32] # ymm3 = mem[0],zero,mem[1],zero,mem[2],zero,mem[3],zero,mem[4],zero,mem[5],zero,mem[6],zero,mem[7],zero,mem[8],zero,mem[9],zero,mem[10],zero,mem[11],zero,mem[12],zero,mem[13],zero,mem[14],zero,mem[15],zero
	lea	r11, [r10 + 48]
	vpmullw	ymm2, ymm0, ymm2
	vpmullw	ymm3, ymm1, ymm3
	vpaddw	ymm2, ymm2, ymm3
	vpaddw	ymm2, ymm2, ymmword ptr [rip + __ymm@0080008000800080008000800080008000800080008000800080008000800080] # [128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128]
	vpsrlw	ymm2, ymm2, 8
	vpmovwb	xmmword ptr [rcx + r10 + 32], ymm2
	cmp	r11, rsi
	je	.LBB3_18
# %bb.12:
	vpmovzxbw	ymm2, xmmword ptr [rdx + r10 + 48] # ymm2 = mem[0],zero,mem[1],zero,mem[2],zero,mem[3],zero,mem[4],zero,mem[5],zero,mem[6],zero,mem[7],zero,mem[8],zero,mem[9],zero,mem[10],zero,mem[11],zero,mem[12],zero,mem[13],zero,mem[14],zero,mem[15],zero
	vpmovzxbw	ymm3, xmmword ptr [rcx + r10 + 48] # ymm3 = mem[0],zero,mem[1],zero,mem[2],zero,mem[3],zero,mem[4],zero,mem[5],zero,mem[6],zero,mem[7],zero,mem[8],zero,mem[9],zero,mem[10],zero,mem[11],zero,mem[12],zero,mem[13],zero,mem[14],zero,mem[15],zero
	lea	r11, [r10 + 64]
	vpmullw	ymm2, ymm0, ymm2
	vpmullw	ymm3, ymm1, ymm3
	vpaddw	ymm2, ymm2, ymm3
	vpaddw	ymm2, ymm2, ymmword ptr [rip + __ymm@0080008000800080008000800080008000800080008000800080008000800080] # [128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128]
	vpsrlw	ymm2, ymm2, 8
	vpmovwb	xmmword ptr [rcx + r10 + 48], ymm2
	cmp	r11, rsi
	je	.LBB3_18
# %bb.13:
	vpmovzxbw	ymm2, xmmword ptr [rdx + r10 + 64] # ymm2 = mem[0],zero,mem[1],zero,mem[2],zero,mem[3],zero,mem[4],zero,mem[5],zero,mem[6],zero,mem[7],zero,mem[8],zero,mem[9],zero,mem[10],zero,mem[11],zero,mem[12],zero,mem[13],zero,mem[14],zero,mem[15],zero
	vpmovzxbw	ymm3, xmmword ptr [rcx + r10 + 64] # ymm3 = mem[0],zero,mem[1],zero,mem[2],zero,mem[3],zero,mem[4],zero,mem[5],zero,mem[6],zero,mem[7],zero,mem[8],zero,mem[9],zero,mem[10],zero,mem[11],zero,mem[12],zero,mem[13],zero,mem[14],zero,mem[15],zero
	lea	r11, [r10 + 80]
	vpmullw	ymm2, ymm0, ymm2
	vpmullw	ymm3, ymm1, ymm3
	vpaddw	ymm2, ymm2, ymm3
	vpaddw	ymm2, ymm2, ymmword ptr [rip + __ymm@0080008000800080008000800080008000800080008000800080008000800080] # [128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128]
	vpsrlw	ymm2, ymm2, 8
	vpmovwb	xmmword ptr [rcx + r10 + 64], ymm2
	cmp	r11, rsi
	je	.LBB3_18
# %bb.14:
	vpmovzxbw	ymm2, xmmword ptr [rdx + r10 + 80] # ymm2 = mem[0],zero,mem[1],zero,mem[2],zero,mem[3],zero,mem[4],zero,mem[5],zero,mem[6],zero,mem[7],zero,mem[8],zero,mem[9],zero,mem[10],zero,mem[11],zero,mem[12],zero,mem[13],zero,mem[14],zero,mem[15],zero
	vpmovzxbw	ymm3, xmmword ptr [rcx + r10 + 80] # ymm3 = mem[0],zero,mem[1],zero,mem[2],zero,mem[3],zero,mem[4],zero,mem[5],zero,mem[6],zero,mem[7],zero,mem[8],zero,mem[9],zero,mem[10],zero,mem[11],zero,mem[12],zero,mem[13],zero,mem[14],zero,mem[15],zero
	lea	r11, [r10 + 96]
	vpmullw	ymm2, ymm0, ymm2
	vpmullw	ymm3, ymm1, ymm3
	vpaddw	ymm2, ymm2, ymm3
	vpaddw	ymm2, ymm2, ymmword ptr [rip + __ymm@0080008000800080008000800080008000800080008000800080008000800080] # [128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128]
	vpsrlw	ymm2, ymm2, 8
	vpmovwb	xmmword ptr [rcx + r10 + 80], ymm2
	cmp	r11, rsi
	je	.LBB3_18
# %bb.15:
	vpmovzxbw	ymm2, xmmword ptr [rdx + r10 + 96] # ymm2 = mem[0],zero,mem[1],zero,mem[2],zero,mem[3],zero,mem[4],zero,mem[5],zero,mem[6],zero,mem[7],zero,mem[8],zero,mem[9],zero,mem[10],zero,mem[11],zero,mem[12],zero,mem[13],zero,mem[14],zero,mem[15],zero
	vpmovzxbw	ymm3, xmmword ptr [rcx + r10 + 96] # ymm3 = mem[0],zero,mem[1],zero,mem[2],zero,mem[3],zero,mem[4],zero,mem[5],zero,mem[6],zero,mem[7],zero,mem[8],zero,mem[9],zero,mem[10],zero,mem[11],zero,mem[12],zero,mem[13],zero,mem[14],zero,mem[15],zero
	vpmullw	ymm2, ymm0, ymm2
	vpmullw	ymm3, ymm1, ymm3
	vpaddw	ymm2, ymm2, ymm3
	vpaddw	ymm2, ymm2, ymmword ptr [rip + __ymm@0080008000800080008000800080008000800080008000800080008000800080] # [128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128]
	vpsrlw	ymm2, ymm2, 8
	vpmovwb	xmmword ptr [rcx + r10 + 96], ymm2
	or	r10, 112
	cmp	r10, rsi
	je	.LBB3_18
# %bb.16:
	vbroadcasti128	ymm2, xmmword ptr [rip + __xmm@00800080008000800080008000800080] # ymm2 = [128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128]
                                        # ymm2 = mem[0,1,0,1]
	.p2align	4
.LBB3_17:                               # =>This Inner Loop Header: Depth=1
	vpmovzxbw	ymm3, xmmword ptr [rdx + r10] # ymm3 = mem[0],zero,mem[1],zero,mem[2],zero,mem[3],zero,mem[4],zero,mem[5],zero,mem[6],zero,mem[7],zero,mem[8],zero,mem[9],zero,mem[10],zero,mem[11],zero,mem[12],zero,mem[13],zero,mem[14],zero,mem[15],zero
	vpmovzxbw	ymm4, xmmword ptr [rcx + r10] # ymm4 = mem[0],zero,mem[1],zero,mem[2],zero,mem[3],zero,mem[4],zero,mem[5],zero,mem[6],zero,mem[7],zero,mem[8],zero,mem[9],zero,mem[10],zero,mem[11],zero,mem[12],zero,mem[13],zero,mem[14],zero,mem[15],zero
	vpmullw	ymm3, ymm0, ymm3
	vpmullw	ymm4, ymm1, ymm4
	vpaddw	ymm3, ymm3, ymm4
	vpaddw	ymm3, ymm3, ymm2
	vpsrlw	ymm3, ymm3, 8
	vpmovwb	xmmword ptr [rcx + r10], ymm3
	add	r10, 16
	cmp	rsi, r10
	jne	.LBB3_17
.LBB3_18:
	cmp	r9, rsi
	je	.LBB3_21
.LBB3_19:
	movzx	eax, ax
	movzx	r8d, r8w
	.p2align	4
.LBB3_20:                               # =>This Inner Loop Header: Depth=1
	movzx	r10d, byte ptr [rdx + rsi]
	movzx	r11d, byte ptr [rcx + rsi]
	imul	r10d, eax
	imul	r11d, r8d
	lea	ebx, [r10 + r11 + 128]
	mov	byte ptr [rcx + rsi], bh
	inc	rsi
	cmp	r9, rsi
	jne	.LBB3_20
.LBB3_21:
	.seh_startepilogue
	pop	rbx
	pop	rsi
	.seh_endepilogue
	vzeroupper
	ret
.LBB3_2:
	xor	esi, esi
	jmp	.LBB3_19
.LBB3_4:
	xor	r10d, r10d
	jmp	.LBB3_9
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
