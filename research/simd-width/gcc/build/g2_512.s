	.file	"kernels.c"
	.intel_syntax noprefix
	.text
	.p2align 4
	.globl	k_saxpy_g2_512
	.def	k_saxpy_g2_512;	.scl	2;	.type	32;	.endef
k_saxpy_g2_512:
	test	r9, r9
	je	.L17
	lea	rax, -1[r9]
	cmp	rax, 14
	jbe	.L7
	mov	r8, r9
	shr	r8, 4
	vbroadcastss	zmm1, xmm2
	sal	r8, 6
	xor	eax, eax
	.p2align 5
	.p2align 4
	.p2align 3
.L4:
	vmovups	zmm0, ZMMWORD PTR [rdx+rax]
	vfmadd213ps	zmm0, zmm1, ZMMWORD PTR [rcx+rax]
	vmovups	ZMMWORD PTR [rcx+rax], zmm0
	add	rax, 64
	cmp	rax, r8
	jne	.L4
	test	r9b, 15
	je	.L16
	mov	rax, r9
	and	rax, -16
	vzeroupper
	.p2align 5
	.p2align 4
	.p2align 3
.L6:
	vmovss	xmm0, DWORD PTR [rdx+rax*4]
	vfmadd213ss	xmm0, xmm2, DWORD PTR [rcx+rax*4]
	vmovss	DWORD PTR [rcx+rax*4], xmm0
	inc	rax
	cmp	rax, r9
	jb	.L6
	ret
.L16:
	vzeroupper
.L17:
	ret
.L7:
	xor	eax, eax
	jmp	.L6
	.p2align 4
	.globl	k_sum_u32_g2_512
	.def	k_sum_u32_g2_512;	.scl	2;	.type	32;	.endef
k_sum_u32_g2_512:
	test	rdx, rdx
	je	.L26
	lea	rax, -1[rdx]
	cmp	rax, 14
	jbe	.L27
	mov	r8, rdx
	shr	r8, 4
	vpxor	xmm2, xmm2, xmm2
	sal	r8, 6
	mov	rax, rcx
	add	r8, rcx
	.p2align 6
	.p2align 4
	.p2align 3
.L22:
	vmovdqu32	zmm1, ZMMWORD PTR [rax]
	add	rax, 64
	vpsrld	zmm0, zmm1, 3
	vpxord	zmm0, zmm0, zmm1
	vpaddd	zmm2, zmm2, zmm0
	cmp	r8, rax
	jne	.L22
	vextracti32x8	ymm1, zmm2, 0x1
	vpaddd	ymm1, ymm1, ymm2
	vextracti32x4	xmm0, ymm1, 0x1
	vpaddd	xmm0, xmm0, xmm1
	vpsrldq	xmm1, xmm0, 8
	vpaddd	xmm0, xmm0, xmm1
	vpsrldq	xmm1, xmm0, 4
	vpaddd	xmm0, xmm0, xmm1
	vmovd	r9d, xmm0
	test	dl, 15
	je	.L33
	mov	rax, rdx
	and	rax, -16
	vzeroupper
	.p2align 5
	.p2align 4
	.p2align 3
.L25:
	mov	r10d, DWORD PTR [rcx+rax*4]
	inc	rax
	mov	r8d, r10d
	shr	r8d, 3
	xor	r8d, r10d
	add	r9d, r8d
	cmp	rax, rdx
	jb	.L25
.L19:
	mov	eax, r9d
	ret
	.p2align 4
	.p2align 3
.L26:
	xor	r9d, r9d
	mov	eax, r9d
	ret
.L27:
	xor	eax, eax
	xor	r9d, r9d
	jmp	.L25
.L33:
	vzeroupper
	jmp	.L19
	.p2align 4
	.globl	k_count_u8_g2_512
	.def	k_count_u8_g2_512;	.scl	2;	.type	32;	.endef
k_count_u8_g2_512:
	mov	r10d, edx
	test	r8, r8
	je	.L41
	lea	rax, -1[r8]
	cmp	rax, 62
	jbe	.L42
	mov	rax, r8
	and	rax, -64
	vpxor	xmm4, xmm4, xmm4
	vpbroadcastb	zmm5, edx
	lea	r9, [rax+rcx]
	mov	rdx, rcx
	vpxor	xmm3, xmm3, xmm3
	vpternlogd	zmm4, zmm4, zmm4, 0xFF
	.p2align 4
	.p2align 3
.L37:
	vpcmpb	k1, zmm5, ZMMWORD PTR [rdx], 0
	add	rdx, 64
	vpabsb	zmm0{k1}{z}, zmm4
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
	cmp	r9, rdx
	jne	.L37
	vextracti32x8	ymm1, zmm3, 0x1
	vpaddd	ymm1, ymm1, ymm3
	vextracti32x4	xmm0, ymm1, 0x1
	vpaddd	xmm0, xmm0, xmm1
	vpsrldq	xmm1, xmm0, 8
	vpaddd	xmm0, xmm0, xmm1
	vpsrldq	xmm1, xmm0, 4
	vpaddd	xmm0, xmm0, xmm1
	vmovd	edx, xmm0
	cmp	rax, r8
	je	.L46
	vzeroupper
	.p2align 5
	.p2align 4
	.p2align 3
.L40:
	xor	r9d, r9d
	cmp	BYTE PTR [rcx+rax], r10b
	sete	r9b
	inc	rax
	add	edx, r9d
	cmp	rax, r8
	jb	.L40
.L34:
	mov	eax, edx
	ret
	.p2align 4
	.p2align 3
.L41:
	xor	edx, edx
	mov	eax, edx
	ret
.L42:
	xor	eax, eax
	xor	edx, edx
	jmp	.L40
.L46:
	vzeroupper
	jmp	.L34
	.p2align 4
	.globl	k_blend_u8_g2_512
	.def	k_blend_u8_g2_512;	.scl	2;	.type	32;	.endef
k_blend_u8_g2_512:
	test	r9, r9
	je	.L61
	push	rbp
	mov	r11d, 255
	lea	rax, -1[r9]
	mov	r10, rdx
	mov	rbp, rsp
	push	rbx
	movzx	ebx, r8b
	sub	r11d, ebx
	cmp	rax, 62
	jbe	.L55
	vmovdqu8	zmm17, ZMMWORD PTR .LC2[rip]
	movzx	r8d, r8b
	vpbroadcastw	zmm16, r11d
	mov	rax, r9
	and	rax, -64
	vpbroadcastw	zmm4, r8d
	mov	r8d, 8388736
	xor	edx, edx
	vpbroadcastd	zmm5, r8d
	.p2align 4
	.p2align 3
.L50:
	vmovdqu8	zmm2, ZMMWORD PTR [rcx+rdx]
	vmovdqu8	zmm0, ZMMWORD PTR [r10+rdx]
	vpmovzxbw	zmm3, ymm2
	vpmovzxbw	zmm1, ymm0
	vextracti64x4	ymm2, zmm2, 0x1
	vextracti64x4	ymm0, zmm0, 0x1
	vpmovzxbw	zmm2, ymm2
	vpmullw	zmm1, zmm1, zmm4
	vpmullw	zmm3, zmm3, zmm16
	vpmovzxbw	zmm0, ymm0
	vpmullw	zmm2, zmm2, zmm16
	vpmullw	zmm0, zmm0, zmm4
	vpaddw	zmm1, zmm1, zmm3
	vpaddw	zmm1, zmm1, zmm5
	vpsrlw	zmm1, zmm1, 8
	vpaddw	zmm0, zmm0, zmm2
	vpaddw	zmm0, zmm0, zmm5
	vpsrlw	zmm0, zmm0, 8
	vpermt2b	zmm1, zmm17, zmm0
	vmovdqu8	ZMMWORD PTR [rcx+rdx], zmm1
	add	rdx, 64
	cmp	rax, rdx
	jne	.L50
	cmp	r9, rax
	je	.L64
	vzeroupper
	.p2align 6
	.p2align 4
	.p2align 3
.L54:
	movzx	r8d, BYTE PTR [rcx+rax]
	movzx	edx, BYTE PTR [r10+rax]
	imul	r8d, r11d
	imul	edx, ebx
	lea	edx, 128[r8+rdx]
	mov	BYTE PTR [rcx+rax], dh
	inc	rax
	cmp	rax, r9
	jb	.L54
.L59:
	mov	rbx, QWORD PTR -8[rbp]
	leave
	ret
	.p2align 4
	.p2align 3
.L61:
	ret
.L55:
	xor	eax, eax
	jmp	.L54
.L64:
	vzeroupper
	jmp	.L59
	.section .rdata,"dr"
	.align 64
.LC2:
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
