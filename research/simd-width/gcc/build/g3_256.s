	.file	"kernels.c"
	.intel_syntax noprefix
	.text
	.p2align 4
	.globl	k_saxpy_g3_256
	.def	k_saxpy_g3_256;	.scl	2;	.type	32;	.endef
k_saxpy_g3_256:
	test	r9, r9
	je	.L20
	lea	rax, -1[r9]
	cmp	rax, 6
	jbe	.L8
	mov	r8, r9
	shr	r8, 3
	vbroadcastss	ymm1, xmm2
	sal	r8, 5
	xor	eax, eax
	.p2align 5
	.p2align 4
	.p2align 3
.L4:
	vmovups	ymm0, YMMWORD PTR [rdx+rax]
	vfmadd213ps	ymm0, ymm1, YMMWORD PTR [rcx+rax]
	vmovups	YMMWORD PTR [rcx+rax], ymm0
	add	rax, 32
	cmp	rax, r8
	jne	.L4
	test	r9b, 7
	je	.L19
	mov	rax, r9
	and	rax, -8
	vzeroupper
.L3:
	mov	r8, r9
	sub	r8, rax
	lea	r10, -1[r8]
	cmp	r10, 2
	jbe	.L6
	vmovups	xmm3, XMMWORD PTR [rcx+rax*4]
	vbroadcastss	xmm0, xmm2
	vfmadd132ps	xmm0, xmm3, XMMWORD PTR [rdx+rax*4]
	vmovups	XMMWORD PTR [rcx+rax*4], xmm0
	test	r8b, 3
	je	.L20
	and	r8, -4
	add	rax, r8
.L6:
	lea	r8, 0[0+rax*4]
	lea	r10, 1[rax]
	vmovss	xmm0, DWORD PTR [rdx+r8]
	vfmadd213ss	xmm0, xmm2, DWORD PTR [rcx+r8]
	vmovss	DWORD PTR [rcx+r8], xmm0
	cmp	r10, r9
	jnb	.L20
	vmovss	xmm0, DWORD PTR 4[rdx+r8]
	vfmadd213ss	xmm0, xmm2, DWORD PTR 4[rcx+r8]
	add	rax, 2
	vmovss	DWORD PTR 4[rcx+r8], xmm0
	cmp	rax, r9
	jnb	.L20
	vmovss	xmm4, DWORD PTR 8[rcx+r8]
	vfmadd132ss	xmm2, xmm4, DWORD PTR 8[rdx+r8]
	vmovss	DWORD PTR 8[rcx+r8], xmm2
	ret
	.p2align 4
	.p2align 3
.L19:
	vzeroupper
.L20:
	ret
.L8:
	xor	eax, eax
	jmp	.L3
	.p2align 4
	.globl	k_sum_u32_g3_256
	.def	k_sum_u32_g3_256;	.scl	2;	.type	32;	.endef
k_sum_u32_g3_256:
	mov	r9, rcx
	mov	rcx, rdx
	test	rdx, rdx
	je	.L30
	lea	rax, -1[rdx]
	cmp	rax, 6
	jbe	.L31
	shr	rdx, 3
	vpxor	xmm2, xmm2, xmm2
	sal	rdx, 5
	mov	rax, r9
	add	rdx, r9
	.p2align 5
	.p2align 4
	.p2align 3
.L25:
	vmovdqu	ymm1, YMMWORD PTR [rax]
	add	rax, 32
	vpsrld	ymm0, ymm1, 3
	vpxord	ymm0, ymm0, ymm1
	vpaddd	ymm2, ymm2, ymm0
	cmp	rax, rdx
	jne	.L25
	vextracti32x4	xmm0, ymm2, 0x1
	vpaddd	xmm0, xmm0, xmm2
	vpsrldq	xmm1, xmm0, 8
	vpaddd	xmm1, xmm0, xmm1
	vpsrldq	xmm2, xmm1, 4
	vpaddd	xmm1, xmm1, xmm2
	vmovd	eax, xmm1
	test	cl, 7
	je	.L39
	mov	rdx, rcx
	and	rdx, -8
	vmovdqa	xmm1, xmm0
	vzeroupper
.L24:
	mov	r8, rcx
	sub	r8, rdx
	lea	r10, -1[r8]
	cmp	r10, 2
	jbe	.L28
	vmovdqu	xmm2, XMMWORD PTR [r9+rdx*4]
	vpsrld	xmm0, xmm2, 3
	vpxord	xmm0, xmm0, xmm2
	vpaddd	xmm0, xmm0, xmm1
	vpsrldq	xmm1, xmm0, 8
	vpaddd	xmm0, xmm0, xmm1
	vpsrldq	xmm1, xmm0, 4
	vpaddd	xmm0, xmm0, xmm1
	vmovd	eax, xmm0
	test	r8b, 3
	je	.L22
	and	r8, -4
	add	rdx, r8
.L28:
	mov	r10d, DWORD PTR [r9+rdx*4]
	mov	r8d, r10d
	shr	r8d, 3
	xor	r8d, r10d
	add	eax, r8d
	lea	r8, 1[rdx]
	cmp	r8, rcx
	jnb	.L22
	mov	r10d, DWORD PTR 4[r9+rdx*4]
	mov	r8d, r10d
	shr	r8d, 3
	xor	r8d, r10d
	add	eax, r8d
	lea	r8, 2[rdx]
	cmp	r8, rcx
	jnb	.L22
	mov	ecx, DWORD PTR 8[r9+rdx*4]
	mov	edx, ecx
	shr	edx, 3
	xor	edx, ecx
	add	eax, edx
	ret
	.p2align 4
	.p2align 3
.L39:
	vzeroupper
.L22:
	ret
	.p2align 4
	.p2align 3
.L30:
	xor	eax, eax
	ret
.L31:
	vpxor	xmm1, xmm1, xmm1
	xor	edx, edx
	xor	eax, eax
	jmp	.L24
	.p2align 4
	.globl	k_count_u8_g3_256
	.def	k_count_u8_g3_256;	.scl	2;	.type	32;	.endef
k_count_u8_g3_256:
	test	r8, r8
	je	.L51
	lea	rax, -1[r8]
	mov	r9d, edx
	cmp	rax, 30
	jbe	.L52
	mov	r11, r8
	and	r11, -32
	vpbroadcastb	ymm5, edx
	mov	rax, rcx
	lea	rdx, [r11+rcx]
	vpxor	xmm3, xmm3, xmm3
	vpcmpeqd	ymm4, ymm4, ymm4
	.p2align 4
	.p2align 3
.L43:
	vpcmpb	k1, ymm5, YMMWORD PTR [rax], 0
	add	rax, 32
	vpabsb	ymm0{k1}{z}, ymm4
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
	jne	.L43
	vextracti32x4	xmm0, ymm3, 0x1
	vpaddd	xmm0, xmm0, xmm3
	vpsrldq	xmm1, xmm0, 8
	vpaddd	xmm1, xmm0, xmm1
	vpsrldq	xmm2, xmm1, 4
	vpaddd	xmm1, xmm1, xmm2
	vmovd	eax, xmm1
	cmp	r8, r11
	je	.L60
	vmovdqa	xmm2, xmm0
	vzeroupper
.L42:
	mov	rdx, r8
	sub	rdx, r11
	push	rbp
	lea	r10, -1[rdx]
	mov	rbp, rsp
	push	rsi
	push	rbx
	cmp	r10, 14
	jbe	.L64
	vpbroadcastb	xmm0, r9d
	vpcmpeqb	k1, xmm0, XMMWORD PTR [rcx+r11]
	vpcmpeqd	xmm0, xmm0, xmm0
	vpabsb	xmm1{k1}{z}, xmm0
	vpmovzxbw	xmm3, xmm1
	vpsrldq	xmm1, xmm1, 8
	vpmovzxbw	xmm1, xmm1
	vpmovzxwd	xmm0, xmm3
	vpsrldq	xmm3, xmm3, 8
	vpmovzxwd	xmm3, xmm3
	vpaddd	xmm0, xmm0, xmm3
	vpaddd	xmm0, xmm0, xmm2
	vpmovzxwd	xmm2, xmm1
	vpsrldq	xmm1, xmm1, 8
	vpmovzxwd	xmm1, xmm1
	vpaddd	xmm1, xmm2, xmm1
	vpaddd	xmm0, xmm0, xmm1
	vpsrldq	xmm1, xmm0, 8
	vpaddd	xmm1, xmm0, xmm1
	vpsrldq	xmm2, xmm1, 4
	vpaddd	xmm1, xmm1, xmm2
	vmovd	eax, xmm1
	test	dl, 15
	je	.L40
	mov	rbx, rdx
	and	rbx, -16
	vmovdqa	xmm3, xmm0
	vpsrldq	xmm0, xmm0, 8
	lea	r10, [r11+rbx]
	vpaddd	xmm3, xmm3, xmm0
.L47:
	sub	rdx, rbx
	lea	rsi, -1[rdx]
	cmp	rsi, 6
	jbe	.L49
	add	r11, rcx
	movzx	eax, r9b
	vmovq	xmm0, QWORD PTR [r11+rbx]
	mov	ah, al
	vmovd	xmm4, eax
	vpshuflw	xmm1, xmm4, 0
	vpcmpeqb	xmm0, xmm0, xmm1
	vmovq	xmm1, QWORD PTR .LC2[rip]
	vpand	xmm0, xmm0, xmm1
	vpmovzxbw	xmm2, xmm0
	vpsrlq	xmm0, xmm0, 32
	vpmovzxbw	xmm0, xmm0
	vpmovzxwd	xmm1, xmm2
	vpsrlq	xmm2, xmm2, 32
	vpmovzxwd	xmm2, xmm2
	vpaddd	xmm1, xmm1, xmm2
	vpmovzxwd	xmm2, xmm0
	vpsrlq	xmm0, xmm0, 32
	vpmovzxwd	xmm0, xmm0
	vpaddd	xmm1, xmm1, xmm3
	vpaddd	xmm0, xmm2, xmm0
	vpaddd	xmm0, xmm1, xmm0
	vpsrlq	xmm1, xmm0, 32
	vpaddd	xmm0, xmm0, xmm1
	vmovd	eax, xmm0
	test	dl, 7
	je	.L40
	and	rdx, -8
	add	r10, rdx
.L49:
	xor	edx, edx
	cmp	BYTE PTR [rcx+r10], r9b
	sete	dl
	add	eax, edx
	lea	rdx, 1[r10]
	cmp	rdx, r8
	jnb	.L40
	xor	edx, edx
	cmp	BYTE PTR 1[rcx+r10], r9b
	sete	dl
	add	eax, edx
	lea	rdx, 2[r10]
	cmp	rdx, r8
	jnb	.L40
	xor	edx, edx
	cmp	BYTE PTR 2[rcx+r10], r9b
	sete	dl
	add	eax, edx
	lea	rdx, 3[r10]
	cmp	rdx, r8
	jnb	.L40
	xor	edx, edx
	cmp	BYTE PTR 3[rcx+r10], r9b
	sete	dl
	add	eax, edx
	lea	rdx, 4[r10]
	cmp	rdx, r8
	jnb	.L40
	xor	edx, edx
	cmp	BYTE PTR 4[rcx+r10], r9b
	sete	dl
	add	eax, edx
	lea	rdx, 5[r10]
	cmp	rdx, r8
	jnb	.L40
	xor	edx, edx
	cmp	BYTE PTR 5[rcx+r10], r9b
	sete	dl
	add	r10, 6
	add	eax, edx
	cmp	r10, r8
	jnb	.L40
	xor	edx, edx
	cmp	BYTE PTR [rcx+r10], r9b
	sete	dl
	add	eax, edx
.L40:
	pop	rbx
	pop	rsi
	pop	rbp
	ret
	.p2align 4
	.p2align 3
.L51:
	xor	eax, eax
	ret
.L52:
	vpxor	xmm2, xmm2, xmm2
	xor	r11d, r11d
	xor	eax, eax
	jmp	.L42
.L64:
	vmovd	xmm3, eax
	mov	r10, r11
	xor	ebx, ebx
	jmp	.L47
.L60:
	vzeroupper
	ret
	.p2align 4
	.globl	k_blend_u8_g3_256
	.def	k_blend_u8_g3_256;	.scl	2;	.type	32;	.endef
k_blend_u8_g3_256:
	test	r9, r9
	je	.L88
	push	rbp
	mov	r10, rdx
	mov	rbp, rsp
	push	r12
	push	rdi
	push	rsi
	push	rbx
	mov	rbx, r9
	mov	esi, r8d
	mov	r9d, 255
	movzx	r8d, r8b
	lea	rax, -1[rbx]
	sub	r9d, r8d
	cmp	rax, 30
	jbe	.L76
	vmovdqu8	ymm18, YMMWORD PTR .LC4[rip]
	vpbroadcastb	xmm17, esi
	mov	edx, 8388736
	mov	r11, rbx
	and	r11, -32
	vpmovzxbw	ymm17, xmm17
	xor	eax, eax
	vpbroadcastw	ymm5, r9d
	vpbroadcastd	ymm4, edx
	vmovdqa64	ymm16, ymm17
	.p2align 4
	.p2align 3
.L68:
	vmovdqu8	ymm0, YMMWORD PTR [r10+rax]
	vmovdqu8	ymm2, YMMWORD PTR [rcx+rax]
	vpmovzxbw	ymm3, xmm0
	vextracti32x4	xmm0, ymm0, 0x1
	vpmovzxbw	ymm1, xmm2
	vpmovzxbw	ymm0, xmm0
	vpmullw	ymm3, ymm3, ymm17
	vextracti32x4	xmm2, ymm2, 0x1
	vpmullw	ymm0, ymm0, ymm16
	vpmullw	ymm1, ymm1, ymm5
	vpmovzxbw	ymm2, xmm2
	vpmullw	ymm2, ymm2, ymm5
	vpaddw	ymm3, ymm3, ymm4
	vpaddw	ymm0, ymm0, ymm4
	vpaddw	ymm1, ymm1, ymm3
	vpsrlw	ymm1, ymm1, 8
	vpaddw	ymm0, ymm0, ymm2
	vpsrlw	ymm0, ymm0, 8
	vpermt2b	ymm1, ymm18, ymm0
	vmovdqu8	YMMWORD PTR [rcx+rax], ymm1
	add	rax, 32
	cmp	r11, rax
	jne	.L68
	cmp	rbx, r11
	je	.L91
	vzeroupper
.L67:
	mov	rax, rbx
	sub	rax, r11
	lea	rdx, -1[rax]
	cmp	rdx, 14
	jbe	.L77
	vmovdqu8	xmm0, XMMWORD PTR [r10+r11]
	vmovdqu8	xmm2, XMMWORD PTR [rcx+r11]
	vpbroadcastb	xmm3, esi
	vpbroadcastw	xmm4, r9d
	mov	edx, 8388736
	vpmovzxbw	xmm5, xmm3
	vpsrldq	xmm3, xmm3, 8
	vpmovzxbw	xmm3, xmm3
	vpmovzxbw	xmm1, xmm0
	vpsrldq	xmm0, xmm0, 8
	vpmovzxbw	xmm0, xmm0
	vpmovzxbw	xmm16, xmm2
	vpmullw	xmm0, xmm0, xmm3
	vpsrldq	xmm2, xmm2, 8
	vpmovzxbw	xmm2, xmm2
	vpmullw	xmm2, xmm2, xmm4
	vpmullw	xmm1, xmm1, xmm5
	vpbroadcastd	xmm5, edx
	vpmullw	xmm16, xmm16, xmm4
	vpaddw	xmm0, xmm0, xmm5
	vpaddw	xmm0, xmm0, xmm2
	vmovdqu8	xmm2, XMMWORD PTR .LC6[rip]
	vpaddw	xmm1, xmm1, xmm5
	vpaddw	xmm1, xmm1, xmm16
	vpsrlw	xmm0, xmm0, 8
	vpsrlw	xmm1, xmm1, 8
	vpermt2b	xmm1, xmm2, xmm0
	vmovdqu8	XMMWORD PTR [rcx+r11], xmm1
	test	al, 15
	je	.L86
	mov	rdi, rax
	and	rdi, -16
	lea	rdx, [r11+rdi]
.L72:
	sub	rax, rdi
	lea	r12, -1[rax]
	cmp	r12, 6
	jbe	.L74
	add	r11, rdi
	movzx	esi, sil
	vmovd	xmm5, r9d
	vmovq	xmm0, QWORD PTR [r10+r11]
	vmovq	xmm3, QWORD PTR [rcx+r11]
	vmovd	xmm2, esi
	vpshuflw	xmm5, xmm5, 0
	vpshuflw	xmm2, xmm2, 0
	vpmovzxbw	xmm1, xmm0
	vpsrlq	xmm0, xmm0, 32
	vpmovzxbw	xmm0, xmm0
	vpmullw	xmm1, xmm1, xmm2
	vpmullw	xmm0, xmm0, xmm2
	vpmovzxbw	xmm4, xmm3
	vpsrlq	xmm2, xmm3, 32
	vpmovzxbw	xmm2, xmm2
	vpmullw	xmm4, xmm4, xmm5
	vpaddw	xmm1, xmm1, xmm4
	vmovq	xmm4, QWORD PTR .LC7[rip]
	vpmullw	xmm2, xmm2, xmm5
	vpaddw	xmm0, xmm0, xmm2
	vmovq	xmm2, QWORD PTR .LC8[rip]
	vpaddw	xmm1, xmm1, xmm4
	vpaddw	xmm0, xmm0, xmm4
	vpsrlw	xmm1, xmm1, 8
	vpsrlw	xmm0, xmm0, 8
	vpand	xmm1, xmm2, xmm1
	vpand	xmm2, xmm2, xmm0
	vpackuswb	xmm1, xmm1, xmm2
	vpshufd	xmm1, xmm1, 8
	vmovq	QWORD PTR [rcx+r11], xmm1
	test	al, 7
	je	.L86
	and	rax, -8
	add	rdx, rax
.L74:
	movzx	eax, BYTE PTR [rcx+rdx]
	movzx	r11d, BYTE PTR [r10+rdx]
	imul	eax, r9d
	imul	r11d, r8d
	lea	eax, 128[r11+rax]
	mov	BYTE PTR [rcx+rdx], ah
	lea	rax, 1[rdx]
	cmp	rax, rbx
	jnb	.L86
	lea	rsi, [rcx+rax]
	movzx	r11d, BYTE PTR 1[r10+rdx]
	movzx	eax, BYTE PTR [rsi]
	imul	r11d, r8d
	imul	eax, r9d
	lea	eax, 128[r11+rax]
	mov	BYTE PTR [rsi], ah
	lea	rax, 2[rdx]
	cmp	rax, rbx
	jnb	.L86
	lea	rsi, [rcx+rax]
	movzx	r11d, BYTE PTR 2[r10+rdx]
	movzx	eax, BYTE PTR [rsi]
	imul	r11d, r8d
	imul	eax, r9d
	lea	eax, 128[r11+rax]
	mov	BYTE PTR [rsi], ah
	lea	rax, 3[rdx]
	cmp	rax, rbx
	jnb	.L86
	lea	rsi, [rcx+rax]
	movzx	eax, BYTE PTR 3[r10+rdx]
	movzx	r11d, BYTE PTR [rsi]
	imul	eax, r8d
	imul	r11d, r9d
	lea	eax, 128[r11+rax]
	mov	BYTE PTR [rsi], ah
	lea	rax, 4[rdx]
	cmp	rax, rbx
	jnb	.L86
	lea	rsi, [rcx+rax]
	movzx	eax, BYTE PTR 4[r10+rdx]
	movzx	r11d, BYTE PTR [rsi]
	imul	eax, r8d
	imul	r11d, r9d
	lea	eax, 128[r11+rax]
	mov	BYTE PTR [rsi], ah
	lea	rax, 5[rdx]
	cmp	rax, rbx
	jnb	.L86
	lea	rsi, [rcx+rax]
	movzx	r11d, BYTE PTR 5[r10+rdx]
	add	rdx, 6
	movzx	eax, BYTE PTR [rsi]
	imul	r11d, r8d
	imul	eax, r9d
	lea	eax, 128[r11+rax]
	mov	BYTE PTR [rsi], ah
	cmp	rdx, rbx
	jnb	.L86
	add	rcx, rdx
	movzx	edx, BYTE PTR [r10+rdx]
	movzx	eax, BYTE PTR [rcx]
	imul	edx, r8d
	imul	eax, r9d
	lea	eax, 128[rdx+rax]
	mov	BYTE PTR [rcx], ah
.L86:
	pop	rbx
	pop	rsi
	pop	rdi
	pop	r12
	pop	rbp
	ret
	.p2align 4
	.p2align 3
.L88:
	ret
.L76:
	xor	r11d, r11d
	jmp	.L67
.L77:
	mov	rdx, r11
	xor	edi, edi
	jmp	.L72
.L91:
	vzeroupper
	jmp	.L86
	.section .rdata,"dr"
	.align 8
.LC2:
	.byte	1
	.byte	1
	.byte	1
	.byte	1
	.byte	1
	.byte	1
	.byte	1
	.byte	1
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
	.set	.LC6,.LC4
	.align 8
.LC7:
	.word	128
	.word	128
	.word	128
	.word	128
	.align 8
.LC8:
	.word	255
	.word	255
	.word	255
	.word	255
	.ident	"GCC: (Rev13, Built by MSYS2 project) 15.2.0"
