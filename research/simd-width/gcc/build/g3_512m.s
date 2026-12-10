	.file	"kernels.c"
	.intel_syntax noprefix
	.text
	.p2align 4
	.globl	k_saxpy_g3_512m
	.def	k_saxpy_g3_512m;	.scl	2;	.type	32;	.endef
k_saxpy_g3_512m:
	test	r9, r9
	je	.L15
	lea	rax, -1[r9]
	cmp	rax, 14
	jbe	.L6
	mov	r8, r9
	shr	r8, 4
	vbroadcastss	zmm2, xmm2
	sal	r8, 6
	xor	eax, eax
	.p2align 5
	.p2align 4
	.p2align 3
.L4:
	vmovups	zmm0, ZMMWORD PTR [rdx+rax]
	vfmadd213ps	zmm0, zmm2, ZMMWORD PTR [rcx+rax]
	vmovups	ZMMWORD PTR [rcx+rax], zmm0
	add	rax, 64
	cmp	rax, r8
	jne	.L4
	test	r9b, 15
	je	.L14
	mov	r8, r9
	and	r8, -16
.L3:
	lea	rax, [rcx+r8*4]
	sub	r9, r8
	mov	ecx, 16
	cmp	r9, rcx
	cmova	r9, rcx
	vpbroadcastb	xmm0, r9d
	vpcmpub	k1, xmm0, XMMWORD PTR .LC0[rip], 6
	vmovups	zmm1{k1}{z}, ZMMWORD PTR [rax]
	vmovups	zmm0{k1}{z}, ZMMWORD PTR [rdx+r8*4]
	vfmadd132ps	zmm0{k1}{z}, zmm1, zmm2
	vmovups	ZMMWORD PTR [rax]{k1}, zmm0
	vzeroupper
	ret
.L14:
	vzeroupper
.L15:
	ret
.L6:
	xor	r8d, r8d
	vbroadcastss	zmm2, xmm2
	jmp	.L3
	.p2align 4
	.globl	k_sum_u32_g3_512m
	.def	k_sum_u32_g3_512m;	.scl	2;	.type	32;	.endef
k_sum_u32_g3_512m:
	test	rdx, rdx
	je	.L23
	lea	rax, -1[rdx]
	cmp	rax, 14
	jbe	.L24
	mov	r8, rdx
	shr	r8, 4
	vpxor	xmm2, xmm2, xmm2
	sal	r8, 6
	mov	rax, rcx
	add	r8, rcx
	.p2align 6
	.p2align 4
	.p2align 3
.L20:
	vmovdqu32	zmm1, ZMMWORD PTR [rax]
	add	rax, 64
	vpsrld	zmm0, zmm1, 3
	vpxord	zmm0, zmm0, zmm1
	vpaddd	zmm2, zmm2, zmm0
	cmp	r8, rax
	jne	.L20
	test	dl, 15
	je	.L22
	mov	r8, rdx
	and	r8, -16
.L19:
	sub	rdx, r8
	mov	eax, 16
	cmp	rdx, rax
	cmova	rdx, rax
	vpbroadcastb	xmm0, edx
	vpcmpub	k1, xmm0, XMMWORD PTR .LC0[rip], 6
	vmovdqu32	zmm1{k1}{z}, ZMMWORD PTR [rcx+r8*4]
	vpsrld	zmm0, zmm1, 3
	vpxord	zmm0, zmm0, zmm1
	vpaddd	zmm2{k1}, zmm2, zmm0
.L22:
	vextracti32x8	ymm1, zmm2, 0x1
	vpaddd	ymm1, ymm1, ymm2
	vextracti32x4	xmm0, ymm1, 0x1
	vpaddd	xmm0, xmm0, xmm1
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
	xor	r8d, r8d
	jmp	.L19
	.p2align 4
	.globl	k_count_u8_g3_512m
	.def	k_count_u8_g3_512m;	.scl	2;	.type	32;	.endef
k_count_u8_g3_512m:
	test	r8, r8
	je	.L36
	lea	rax, -1[r8]
	cmp	rax, 62
	jbe	.L37
	mov	r9, r8
	and	r9, -64
	vpxor	xmm5, xmm5, xmm5
	vpbroadcastb	zmm4, edx
	mov	rax, rcx
	lea	rdx, [rcx+r9]
	vpxor	xmm3, xmm3, xmm3
	vpternlogd	zmm5, zmm5, zmm5, 0xFF
	.p2align 4
	.p2align 3
.L33:
	vpcmpb	k1, zmm4, ZMMWORD PTR [rax], 0
	add	rax, 64
	vpabsb	zmm0{k1}{z}, zmm5
	vpmovzxbw	zmm1, ymm0
	vextracti64x4	ymm0, zmm0, 0x1
	vpmovzxbw	zmm0, ymm0
	vpmovzxwd	zmm2, ymm0
	vextracti64x4	ymm0, zmm0, 0x1
	vpmovzxwd	zmm0, ymm0
	vpaddd	zmm0, zmm2, zmm0
	vpmovzxwd	zmm2, ymm1
	vextracti64x4	ymm1, zmm1, 0x1
	vpmovzxwd	zmm1, ymm1
	vpaddd	zmm1, zmm2, zmm1
	vpaddd	zmm0, zmm0, zmm1
	vpaddd	zmm3, zmm3, zmm0
	cmp	rdx, rax
	jne	.L33
	cmp	r8, r9
	je	.L35
.L32:
	sub	r8, r9
	xor	edx, edx
	xor	r10d, r10d
	vpxor	xmm1, xmm1, xmm1
	mov	rax, r8
	mov	r8d, 64
	vpternlogd	zmm1, zmm1, zmm1, 0xFF
	cmp	r8, rax
	sbb	r10, rdx
	cmovc	rax, r8
	vpbroadcastb	zmm0, eax
	vpcmpub	k1, zmm0, ZMMWORD PTR .LC2[rip], 6
	vmovdqu8	zmm0{k1}{z}, ZMMWORD PTR [rcx+r9]
	vpcmpb	k2, zmm0, zmm4, 0
	vmovdqa32	zmm4, zmm3
	vpabsb	zmm0{k2}{z}, zmm1
	kshiftrq	k2, k1, 16
	vpmovzxbw	zmm1, ymm0
	vextracti64x4	ymm0, zmm0, 0x1
	vpmovzxbw	zmm0, ymm0
	vpmovzxwd	zmm2, ymm1
	vextracti64x4	ymm1, zmm1, 0x1
	vpmovzxwd	zmm1, ymm1
	vpaddd	zmm4{k1}, zmm2, zmm3
	vpaddd	zmm4{k2}, zmm1, zmm4
	vpmovzxwd	zmm1, ymm0
	vextracti64x4	ymm0, zmm0, 0x1
	kshiftrq	k2, k1, 32
	vmovdqa32	zmm3, zmm4
	vpmovzxwd	zmm0, ymm0
	kshiftrq	k1, k1, 48
	vpaddd	zmm3{k2}, zmm1, zmm4
	vpaddd	zmm3{k1}, zmm0, zmm3
.L35:
	vextracti32x8	ymm1, zmm3, 0x1
	vpaddd	ymm1, ymm1, ymm3
	vextracti32x4	xmm0, ymm1, 0x1
	vpaddd	xmm0, xmm0, xmm1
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
	vpbroadcastb	zmm4, edx
	vpxor	xmm3, xmm3, xmm3
	xor	r9d, r9d
	jmp	.L32
	.p2align 4
	.globl	k_blend_u8_g3_512m
	.def	k_blend_u8_g3_512m;	.scl	2;	.type	32;	.endef
k_blend_u8_g3_512m:
	mov	r11, rdx
	test	r9, r9
	je	.L49
	movzx	eax, r8b
	lea	rdx, -1[r9]
	not	r8d
	movzx	r8d, r8b
	cmp	rdx, 62
	jbe	.L47
	vmovdqu8	zmm17, ZMMWORD PTR .LC4[rip]
	mov	edx, 8388736
	vpbroadcastw	zmm4, r8d
	vpbroadcastw	zmm5, eax
	vpbroadcastd	zmm16, edx
	mov	r10, r9
	and	r10, -64
	xor	eax, eax
	.p2align 4
	.p2align 3
.L43:
	vmovdqu8	zmm2, ZMMWORD PTR [rcx+rax]
	vmovdqu8	zmm0, ZMMWORD PTR [r11+rax]
	vpmovzxbw	zmm3, ymm2
	vpmovzxbw	zmm1, ymm0
	vextracti64x4	ymm2, zmm2, 0x1
	vextracti64x4	ymm0, zmm0, 0x1
	vpmovzxbw	zmm2, ymm2
	vpmullw	zmm1, zmm1, zmm5
	vpmullw	zmm3, zmm3, zmm4
	vpmovzxbw	zmm0, ymm0
	vpmullw	zmm2, zmm2, zmm4
	vpmullw	zmm0, zmm0, zmm5
	vpaddw	zmm1, zmm1, zmm3
	vpaddw	zmm1, zmm1, zmm16
	vpsrlw	zmm1, zmm1, 8
	vpaddw	zmm0, zmm0, zmm2
	vpaddw	zmm0, zmm0, zmm16
	vpsrlw	zmm0, zmm0, 8
	vpermt2b	zmm1, zmm17, zmm0
	vmovdqu8	ZMMWORD PTR [rcx+rax], zmm1
	add	rax, 64
	cmp	rax, r10
	jne	.L43
	cmp	r9, r10
	je	.L50
.L42:
	sub	r9, r10
	mov	r8d, 64
	add	rcx, r10
	xor	edx, edx
	mov	rax, r9
	xor	r9d, r9d
	cmp	r8, rax
	sbb	r9, rdx
	cmovc	rax, r8
	vpbroadcastb	zmm0, eax
	mov	eax, 8388736
	vpcmpub	k1, zmm0, ZMMWORD PTR .LC2[rip], 6
	vmovdqu8	zmm0{k1}{z}, ZMMWORD PTR [r11+r10]
	vpmovzxbw	zmm3, ymm0
	vextracti64x4	ymm2, zmm0, 0x1
	vmovdqu8	zmm0{k1}{z}, ZMMWORD PTR [rcx]
	vpmovzxbw	zmm2, ymm2
	vpmullw	zmm3, zmm3, zmm5
	vpmullw	zmm2, zmm2, zmm5
	vpmovzxbw	zmm1, ymm0
	vextracti64x4	ymm0, zmm0, 0x1
	vpmovzxbw	zmm0, ymm0
	vpmullw	zmm1, zmm1, zmm4
	vpmullw	zmm0, zmm0, zmm4
	vpaddw	zmm1, zmm1, zmm3
	vpbroadcastd	zmm3, eax
	vpaddw	zmm0, zmm0, zmm2
	vpaddw	zmm1, zmm1, zmm3
	vpaddw	zmm0, zmm0, zmm3
	vpsrlw	zmm1, zmm1, 8
	vpsrlw	zmm0, zmm0, 8
	vpermi2b	zmm17, zmm1, zmm0
	vmovdqu8	ZMMWORD PTR [rcx]{k1}, zmm17
.L50:
	vzeroupper
.L49:
	ret
.L47:
	vmovdqu8	zmm17, ZMMWORD PTR .LC4[rip]
	vpbroadcastw	zmm5, eax
	vpbroadcastw	zmm4, r8d
	xor	r10d, r10d
	jmp	.L42
	.set	.LC0,.LC2
	.section .rdata,"dr"
	.align 64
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
	.byte	32
	.byte	33
	.byte	34
	.byte	35
	.byte	36
	.byte	37
	.byte	38
	.byte	39
	.byte	40
	.byte	41
	.byte	42
	.byte	43
	.byte	44
	.byte	45
	.byte	46
	.byte	47
	.byte	48
	.byte	49
	.byte	50
	.byte	51
	.byte	52
	.byte	53
	.byte	54
	.byte	55
	.byte	56
	.byte	57
	.byte	58
	.byte	59
	.byte	60
	.byte	61
	.byte	62
	.byte	63
	.align 64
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
	.byte	64
	.byte	66
	.byte	68
	.byte	70
	.byte	72
	.byte	74
	.byte	76
	.byte	78
	.byte	80
	.byte	82
	.byte	84
	.byte	86
	.byte	88
	.byte	90
	.byte	92
	.byte	94
	.byte	96
	.byte	98
	.byte	100
	.byte	102
	.byte	104
	.byte	106
	.byte	108
	.byte	110
	.byte	112
	.byte	114
	.byte	116
	.byte	118
	.byte	120
	.byte	122
	.byte	124
	.byte	126
	.ident	"GCC: (Rev13, Built by MSYS2 project) 15.2.0"
