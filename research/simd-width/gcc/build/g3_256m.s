	.file	"kernels.c"
	.intel_syntax noprefix
	.text
	.p2align 4
	.globl	k_saxpy_g3_256m
	.def	k_saxpy_g3_256m;	.scl	2;	.type	32;	.endef
k_saxpy_g3_256m:
	test	r9, r9
	je	.L15
	lea	rax, -1[r9]
	cmp	rax, 6
	jbe	.L6
	mov	r8, r9
	shr	r8, 3
	vbroadcastss	ymm2, xmm2
	sal	r8, 5
	xor	eax, eax
	.p2align 5
	.p2align 4
	.p2align 3
.L4:
	vmovups	ymm0, YMMWORD PTR [rdx+rax]
	vfmadd213ps	ymm0, ymm2, YMMWORD PTR [rcx+rax]
	vmovups	YMMWORD PTR [rcx+rax], ymm0
	add	rax, 32
	cmp	rax, r8
	jne	.L4
	test	r9b, 7
	je	.L14
	mov	r8, r9
	and	r8, -8
.L3:
	sub	r9, r8
	vpbroadcastq	zmm0, r9
	vpcmpuq	k1, zmm0, ZMMWORD PTR .LC0[rip], 6
	vmovups	ymm1{k1}{z}, YMMWORD PTR [rcx+r8*4]
	vmovups	ymm0{k1}{z}, YMMWORD PTR [rdx+r8*4]
	vfmadd132ps	ymm0{k1}{z}, ymm1, ymm2
	vmovups	YMMWORD PTR [rcx+r8*4]{k1}, ymm0
	vzeroupper
	ret
	.p2align 4
	.p2align 3
.L14:
	vzeroupper
.L15:
	ret
.L6:
	xor	r8d, r8d
	vbroadcastss	ymm2, xmm2
	jmp	.L3
	.p2align 4
	.globl	k_sum_u32_g3_256m
	.def	k_sum_u32_g3_256m;	.scl	2;	.type	32;	.endef
k_sum_u32_g3_256m:
	test	rdx, rdx
	je	.L23
	lea	rax, -1[rdx]
	cmp	rax, 6
	jbe	.L24
	mov	r8, rdx
	shr	r8, 3
	vpxor	xmm2, xmm2, xmm2
	sal	r8, 5
	mov	rax, rcx
	add	r8, rcx
	.p2align 5
	.p2align 4
	.p2align 3
.L20:
	vmovdqu	ymm1, YMMWORD PTR [rax]
	add	rax, 32
	vpsrld	ymm0, ymm1, 3
	vpxord	ymm0, ymm0, ymm1
	vpaddd	ymm2, ymm2, ymm0
	cmp	r8, rax
	jne	.L20
	test	dl, 7
	je	.L22
	mov	rax, rdx
	and	rax, -8
.L19:
	sub	rdx, rax
	vpbroadcastq	zmm0, rdx
	vpcmpuq	k1, zmm0, ZMMWORD PTR .LC0[rip], 6
	vmovdqu32	ymm1{k1}{z}, YMMWORD PTR [rcx+rax*4]
	vpsrld	ymm0, ymm1, 3
	vpxord	ymm0, ymm0, ymm1
	vpaddd	ymm2{k1}, ymm2, ymm0
.L22:
	vextracti32x4	xmm0, ymm2, 0x1
	vpaddd	xmm0, xmm0, xmm2
	vpsrldq	xmm1, xmm0, 8
	vpaddd	xmm0, xmm0, xmm1
	vpsrldq	xmm1, xmm0, 4
	vpaddd	xmm0, xmm0, xmm1
	vmovd	eax, xmm0
	vzeroupper
	ret
	.p2align 4
	.p2align 3
.L23:
	xor	eax, eax
	ret
.L24:
	vpxor	xmm2, xmm2, xmm2
	xor	eax, eax
	jmp	.L19
	.p2align 4
	.globl	k_count_u8_g3_256m
	.def	k_count_u8_g3_256m;	.scl	2;	.type	32;	.endef
k_count_u8_g3_256m:
	test	r8, r8
	je	.L36
	lea	rax, -1[r8]
	cmp	rax, 30
	jbe	.L37
	mov	r9, r8
	and	r9, -32
	vpbroadcastb	ymm4, edx
	mov	rax, rcx
	lea	rdx, [rcx+r9]
	vpxor	xmm3, xmm3, xmm3
	vpcmpeqd	ymm5, ymm5, ymm5
	.p2align 4
	.p2align 3
.L33:
	vpcmpb	k1, ymm4, YMMWORD PTR [rax], 0
	add	rax, 32
	vpabsb	ymm0{k1}{z}, ymm5
	vpmovzxbw	ymm1, xmm0
	vextracti32x4	xmm0, ymm0, 0x1
	vpmovzxbw	ymm0, xmm0
	vpmovzxwd	ymm2, xmm0
	vextracti32x4	xmm0, ymm0, 0x1
	vpmovzxwd	ymm0, xmm0
	vpaddd	ymm0, ymm2, ymm0
	vpmovzxwd	ymm2, xmm1
	vextracti32x4	xmm1, ymm1, 0x1
	vpmovzxwd	ymm1, xmm1
	vpaddd	ymm1, ymm2, ymm1
	vpaddd	ymm0, ymm0, ymm1
	vpaddd	ymm3, ymm3, ymm0
	cmp	rdx, rax
	jne	.L33
	cmp	r8, r9
	je	.L35
.L32:
	sub	r8, r9
	xor	edx, edx
	xor	r10d, r10d
	vpcmpeqd	ymm1, ymm1, ymm1
	mov	rax, r8
	mov	r8d, 32
	cmp	r8, rax
	sbb	r10, rdx
	cmovc	rax, r8
	vpbroadcastb	ymm0, eax
	vpcmpub	k1, ymm0, YMMWORD PTR .LC2[rip], 6
	vmovdqu8	ymm0{k1}{z}, YMMWORD PTR [rcx+r9]
	vpcmpb	k2, ymm0, ymm4, 0
	vmovdqa	ymm4, ymm3
	vpabsb	ymm0{k2}{z}, ymm1
	kshiftrd	k2, k1, 8
	vpmovzxbw	ymm1, xmm0
	vextracti32x4	xmm0, ymm0, 0x1
	vpmovzxwd	ymm2, xmm1
	vextracti32x4	xmm1, ymm1, 0x1
	vpaddd	ymm4{k1}, ymm2, ymm3
	vpmovzxwd	ymm1, xmm1
	vpmovzxbw	ymm0, xmm0
	vpaddd	ymm4{k2}, ymm1, ymm4
	kshiftrd	k2, k1, 16
	vpmovzxwd	ymm1, xmm0
	vextracti32x4	xmm0, ymm0, 0x1
	vmovdqa	ymm3, ymm4
	kshiftrd	k1, k1, 24
	vpmovzxwd	ymm0, xmm0
	vpaddd	ymm3{k2}, ymm1, ymm4
	vpaddd	ymm3{k1}, ymm0, ymm3
.L35:
	vextracti32x4	xmm0, ymm3, 0x1
	vpaddd	xmm0, xmm0, xmm3
	vpsrldq	xmm1, xmm0, 8
	vpaddd	xmm0, xmm0, xmm1
	vpsrldq	xmm1, xmm0, 4
	vpaddd	xmm0, xmm0, xmm1
	vmovd	eax, xmm0
	vzeroupper
	ret
	.p2align 4
	.p2align 3
.L36:
	xor	eax, eax
	ret
.L37:
	vpxor	xmm3, xmm3, xmm3
	xor	r9d, r9d
	vpbroadcastb	ymm4, edx
	jmp	.L32
	.p2align 4
	.globl	k_blend_u8_g3_256m
	.def	k_blend_u8_g3_256m;	.scl	2;	.type	32;	.endef
k_blend_u8_g3_256m:
	mov	r10, rdx
	test	r9, r9
	je	.L49
	mov	eax, r8d
	lea	rdx, -1[r9]
	not	eax
	movzx	eax, al
	cmp	rdx, 30
	jbe	.L47
	vmovdqu8	ymm17, YMMWORD PTR .LC4[rip]
	vpbroadcastb	xmm18, r8d
	mov	edx, 8388736
	vpbroadcastw	ymm4, eax
	vpmovzxbw	ymm18, xmm18
	mov	r11, r9
	and	r11, -32
	xor	eax, eax
	vpbroadcastb	ymm19, r8d
	vpbroadcastd	ymm5, edx
	vmovdqa64	ymm16, ymm18
	.p2align 4
	.p2align 3
.L43:
	vmovdqu8	ymm0, YMMWORD PTR [r10+rax]
	vmovdqu8	ymm2, YMMWORD PTR [rcx+rax]
	vpmovzxbw	ymm1, xmm0
	vextracti32x4	xmm0, ymm0, 0x1
	vpmovzxbw	ymm3, xmm2
	vpmovzxbw	ymm0, xmm0
	vpmullw	ymm1, ymm1, ymm18
	vextracti32x4	xmm2, ymm2, 0x1
	vpmullw	ymm0, ymm0, ymm16
	vpmullw	ymm3, ymm3, ymm4
	vpmovzxbw	ymm2, xmm2
	vpmullw	ymm2, ymm2, ymm4
	vpaddw	ymm1, ymm1, ymm5
	vpaddw	ymm0, ymm0, ymm5
	vpaddw	ymm1, ymm1, ymm3
	vpsrlw	ymm1, ymm1, 8
	vpaddw	ymm0, ymm0, ymm2
	vpsrlw	ymm0, ymm0, 8
	vpermt2b	ymm1, ymm17, ymm0
	vmovdqu8	YMMWORD PTR [rcx+rax], ymm1
	add	rax, 32
	cmp	rax, r11
	jne	.L43
	cmp	r9, r11
	je	.L50
.L42:
	sub	r9, r11
	mov	r8d, 32
	add	rcx, r11
	xor	edx, edx
	mov	rax, r9
	xor	r9d, r9d
	vpmovzxbw	ymm1, xmm19
	vextracti32x4	xmm19, ymm19, 0x1
	cmp	r8, rax
	vpmovzxbw	ymm19, xmm19
	sbb	r9, rdx
	cmovc	rax, r8
	vpbroadcastb	ymm0, eax
	mov	eax, 8388736
	vpcmpub	k1, ymm0, YMMWORD PTR .LC2[rip], 6
	vmovdqu8	ymm0{k1}{z}, YMMWORD PTR [r10+r11]
	vpbroadcastd	ymm5, eax
	vpmovzxbw	ymm3, xmm0
	vpmullw	ymm3, ymm3, ymm1
	vextracti32x4	xmm1, ymm0, 0x1
	vmovdqu8	ymm0{k1}{z}, YMMWORD PTR [rcx]
	vpmovzxbw	ymm1, xmm1
	vpmullw	ymm1, ymm1, ymm19
	vpaddw	ymm3, ymm3, ymm5
	vpaddw	ymm1, ymm1, ymm5
	vpmovzxbw	ymm2, xmm0
	vextracti32x4	xmm0, ymm0, 0x1
	vpmovzxbw	ymm0, xmm0
	vpmullw	ymm2, ymm2, ymm4
	vpmullw	ymm0, ymm0, ymm4
	vpaddw	ymm2, ymm2, ymm3
	vpaddw	ymm0, ymm0, ymm1
	vpsrlw	ymm2, ymm2, 8
	vpsrlw	ymm0, ymm0, 8
	vpermi2b	ymm17, ymm2, ymm0
	vmovdqu8	YMMWORD PTR [rcx]{k1}, ymm17
.L50:
	vzeroupper
.L49:
	ret
.L47:
	vmovdqu8	ymm17, YMMWORD PTR .LC4[rip]
	xor	r11d, r11d
	vpbroadcastb	ymm19, r8d
	vpbroadcastw	ymm4, eax
	jmp	.L42
	.section .rdata,"dr"
	.align 64
.LC0:
	.quad	0
	.quad	1
	.quad	2
	.quad	3
	.quad	4
	.quad	5
	.quad	6
	.quad	7
	.align 32
.LC2:
	.byte	0
	.byte	1
	.byte	2
	.byte	3
	.byte	4
	.byte	5
	.byte	6
	.byte	7
	.byte	8
	.byte	9
	.byte	10
	.byte	11
	.byte	12
	.byte	13
	.byte	14
	.byte	15
	.byte	16
	.byte	17
	.byte	18
	.byte	19
	.byte	20
	.byte	21
	.byte	22
	.byte	23
	.byte	24
	.byte	25
	.byte	26
	.byte	27
	.byte	28
	.byte	29
	.byte	30
	.byte	31
	.align 32
.LC4:
	.byte	0
	.byte	2
	.byte	4
	.byte	6
	.byte	8
	.byte	10
	.byte	12
	.byte	14
	.byte	16
	.byte	18
	.byte	20
	.byte	22
	.byte	24
	.byte	26
	.byte	28
	.byte	30
	.byte	32
	.byte	34
	.byte	36
	.byte	38
	.byte	40
	.byte	42
	.byte	44
	.byte	46
	.byte	48
	.byte	50
	.byte	52
	.byte	54
	.byte	56
	.byte	58
	.byte	60
	.byte	62
	.ident	"GCC: (Rev13, Built by MSYS2 project) 15.2.0"
