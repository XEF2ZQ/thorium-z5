	.file	"kernels.c"
	.intel_syntax noprefix
	.text
	.p2align 4
	.globl	k_saxpy_g3_512
	.def	k_saxpy_g3_512;	.scl	2;	.type	32;	.endef
k_saxpy_g3_512:
	test	r9, r9
	je	.L32
	lea	rax, -1[r9]
	cmp	rax, 14
	jbe	.L10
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
	je	.L26
	mov	r8, r9
	and	r8, -16
.L3:
	mov	rax, r9
	sub	rax, r8
	lea	r10, -1[rax]
	cmp	r10, 6
	jbe	.L11
	vmovups	ymm3, YMMWORD PTR [rcx+r8*4]
	vbroadcastss	ymm0, xmm2
	vfmadd132ps	ymm0, ymm3, YMMWORD PTR [rdx+r8*4]
	vmovups	YMMWORD PTR [rcx+r8*4], ymm0
	test	al, 7
	je	.L26
	mov	r11, rax
	and	r11, -8
	lea	r10, [r8+r11]
.L6:
	push	rbp
	sub	rax, r11
	mov	rbp, rsp
	push	rbx
	lea	rbx, -1[rax]
	cmp	rbx, 2
	jbe	.L8
	add	r8, r11
	vbroadcastss	xmm0, xmm2
	vmovups	xmm4, XMMWORD PTR [rcx+r8*4]
	vfmadd132ps	xmm0, xmm4, XMMWORD PTR [rdx+r8*4]
	vmovups	XMMWORD PTR [rcx+r8*4], xmm0
	test	al, 3
	je	.L29
	and	rax, -4
	add	r10, rax
.L8:
	lea	rax, 0[0+r10*4]
	lea	r8, 1[r10]
	vmovss	xmm0, DWORD PTR [rdx+rax]
	vfmadd213ss	xmm0, xmm2, DWORD PTR [rcx+rax]
	vmovss	DWORD PTR [rcx+rax], xmm0
	cmp	r8, r9
	jnb	.L29
	vmovss	xmm0, DWORD PTR 4[rdx+rax]
	vfmadd213ss	xmm0, xmm2, DWORD PTR 4[rcx+rax]
	add	r10, 2
	vmovss	DWORD PTR 4[rcx+rax], xmm0
	cmp	r10, r9
	jnb	.L29
	vmovss	xmm5, DWORD PTR 8[rcx+rax]
	vfmadd132ss	xmm2, xmm5, DWORD PTR 8[rdx+rax]
	vmovss	DWORD PTR 8[rcx+rax], xmm2
	vzeroupper
	mov	rbx, QWORD PTR -8[rbp]
	leave
	ret
	.p2align 4
	.p2align 3
.L29:
	vzeroupper
	mov	rbx, QWORD PTR -8[rbp]
	leave
	ret
	.p2align 4
	.p2align 3
.L26:
	vzeroupper
	ret
.L10:
	xor	r8d, r8d
	jmp	.L3
.L11:
	mov	r10, r8
	xor	r11d, r11d
	jmp	.L6
.L32:
	ret
	.p2align 4
	.globl	k_sum_u32_g3_512
	.def	k_sum_u32_g3_512;	.scl	2;	.type	32;	.endef
k_sum_u32_g3_512:
	test	rdx, rdx
	je	.L46
	lea	rax, -1[rdx]
	mov	r8, rcx
	mov	rcx, rdx
	cmp	rax, 14
	jbe	.L47
	shr	rdx, 4
	vpxor	xmm2, xmm2, xmm2
	sal	rdx, 6
	mov	rax, r8
	add	rdx, r8
	.p2align 6
	.p2align 4
	.p2align 3
.L38:
	vmovdqu32	zmm1, ZMMWORD PTR [rax]
	add	rax, 64
	vpsrld	zmm0, zmm1, 3
	vpxord	zmm0, zmm0, zmm1
	vpaddd	zmm2, zmm2, zmm0
	cmp	rdx, rax
	jne	.L38
	vextracti32x8	ymm1, zmm2, 0x1
	vpaddd	ymm1, ymm1, ymm2
	vextracti32x4	xmm0, ymm1, 0x1
	vpaddd	xmm0, xmm0, xmm1
	vpsrldq	xmm2, xmm0, 8
	vpaddd	xmm0, xmm0, xmm2
	vpsrldq	xmm2, xmm0, 4
	vpaddd	xmm0, xmm0, xmm2
	vmovd	eax, xmm0
	test	cl, 15
	je	.L59
	mov	r9, rcx
	and	r9, -16
.L37:
	mov	rdx, rcx
	sub	rdx, r9
	lea	r10, -1[rdx]
	cmp	r10, 6
	jbe	.L66
	vmovdqu	ymm2, YMMWORD PTR [r8+r9*4]
	vpsrld	ymm0, ymm2, 3
	vpxord	ymm0, ymm0, ymm2
	vpaddd	ymm0, ymm0, ymm1
	vextracti32x4	xmm1, ymm0, 0x1
	vpaddd	xmm0, xmm1, xmm0
	vpsrldq	xmm1, xmm0, 8
	vpaddd	xmm1, xmm0, xmm1
	vpsrldq	xmm2, xmm1, 4
	vpaddd	xmm1, xmm1, xmm2
	vmovd	eax, xmm1
	test	dl, 7
	je	.L59
	mov	r11, rdx
	and	r11, -8
	vmovdqa	xmm1, xmm0
	lea	r10, [r9+r11]
.L42:
	push	rbp
	sub	rdx, r11
	mov	rbp, rsp
	push	rbx
	lea	rbx, -1[rdx]
	cmp	rbx, 2
	jbe	.L44
	add	r9, r11
	vmovdqu	xmm2, XMMWORD PTR [r8+r9*4]
	vpsrld	xmm0, xmm2, 3
	vpxord	xmm0, xmm0, xmm2
	vpaddd	xmm0, xmm0, xmm1
	vpsrldq	xmm1, xmm0, 8
	vpaddd	xmm0, xmm0, xmm1
	vpsrldq	xmm1, xmm0, 4
	vpaddd	xmm0, xmm0, xmm1
	vmovd	eax, xmm0
	test	dl, 3
	je	.L62
	and	rdx, -4
	add	r10, rdx
.L44:
	mov	r9d, DWORD PTR [r8+r10*4]
	mov	edx, r9d
	shr	edx, 3
	xor	edx, r9d
	add	eax, edx
	lea	rdx, 1[r10]
	cmp	rdx, rcx
	jnb	.L62
	mov	r9d, DWORD PTR 4[r8+r10*4]
	mov	edx, r9d
	shr	edx, 3
	xor	edx, r9d
	add	eax, edx
	lea	rdx, 2[r10]
	cmp	rdx, rcx
	jnb	.L62
	mov	ecx, DWORD PTR 8[r8+r10*4]
	mov	edx, ecx
	shr	edx, 3
	xor	edx, ecx
	add	eax, edx
	vzeroupper
	mov	rbx, QWORD PTR -8[rbp]
	leave
	ret
	.p2align 4
	.p2align 3
.L62:
	vzeroupper
	mov	rbx, QWORD PTR -8[rbp]
	leave
	ret
	.p2align 4
	.p2align 3
.L59:
	vzeroupper
	ret
	.p2align 4
	.p2align 3
.L46:
	xor	eax, eax
	ret
.L47:
	vpxor	xmm1, xmm1, xmm1
	xor	r9d, r9d
	xor	eax, eax
	jmp	.L37
.L66:
	vmovd	xmm1, eax
	mov	r10, r9
	xor	r11d, r11d
	jmp	.L42
	.p2align 4
	.globl	k_count_u8_g3_512
	.def	k_count_u8_g3_512;	.scl	2;	.type	32;	.endef
k_count_u8_g3_512:
	test	r8, r8
	je	.L81
	lea	rax, -1[r8]
	mov	r9d, edx
	cmp	rax, 62
	jbe	.L82
	vpbroadcastb	zmm5, edx
	vpxor	xmm4, xmm4, xmm4
	mov	rdx, r8
	and	rdx, -64
	mov	rax, rcx
	lea	r10, [rdx+rcx]
	vpxor	xmm3, xmm3, xmm3
	vpternlogd	zmm4, zmm4, zmm4, 0xFF
	.p2align 4
	.p2align 3
.L70:
	vpcmpb	k1, zmm5, ZMMWORD PTR [rax], 0
	add	rax, 64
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
	cmp	r10, rax
	jne	.L70
	vextracti32x8	ymm1, zmm3, 0x1
	vpaddd	ymm1, ymm1, ymm3
	vextracti32x4	xmm0, ymm1, 0x1
	vpaddd	xmm0, xmm0, xmm1
	vpsrldq	xmm2, xmm0, 8
	vpaddd	xmm0, xmm0, xmm2
	vpsrldq	xmm2, xmm0, 4
	vpaddd	xmm0, xmm0, xmm2
	vmovd	eax, xmm0
	cmp	r8, rdx
	je	.L93
	vmovdqa	ymm3, ymm1
.L69:
	mov	r10, r8
	sub	r10, rdx
	push	rbp
	lea	r11, -1[r10]
	mov	rbp, rsp
	push	rdi
	push	rsi
	push	rbx
	cmp	r11, 30
	jbe	.L106
	vpbroadcastb	ymm0, r9d
	vpcmpeqb	k1, ymm0, YMMWORD PTR [rcx+rdx]
	vpcmpeqd	ymm0, ymm0, ymm0
	vpabsb	ymm1{k1}{z}, ymm0
	vpmovzxbw	ymm2, xmm1
	vextracti32x4	xmm1, ymm1, 0x1
	vpmovzxwd	ymm0, xmm2
	vextracti32x4	xmm2, ymm2, 0x1
	vpmovzxbw	ymm1, xmm1
	vpmovzxwd	ymm2, xmm2
	vpaddd	ymm0, ymm0, ymm2
	vpmovzxwd	ymm2, xmm1
	vextracti32x4	xmm1, ymm1, 0x1
	vpmovzxwd	ymm1, xmm1
	vpaddd	ymm0, ymm0, ymm3
	vpaddd	ymm1, ymm2, ymm1
	vpaddd	ymm0, ymm0, ymm1
	vextracti32x4	xmm1, ymm0, 0x1
	vpaddd	xmm0, xmm1, xmm0
	vpsrldq	xmm1, xmm0, 8
	vpaddd	xmm1, xmm0, xmm1
	vpsrldq	xmm2, xmm1, 4
	vpaddd	xmm1, xmm1, xmm2
	vmovd	eax, xmm1
	test	r10b, 31
	je	.L102
	mov	rbx, r10
	and	rbx, -32
	vmovdqa	xmm2, xmm0
	lea	r11, [rdx+rbx]
.L74:
	sub	r10, rbx
	lea	rsi, -1[r10]
	cmp	rsi, 14
	jbe	.L107
	lea	rax, [rcx+rdx]
	vpbroadcastb	xmm0, r9d
	vpcmpeqb	k1, xmm0, XMMWORD PTR [rax+rbx]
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
	test	r10b, 15
	je	.L102
	mov	rsi, r10
	and	rsi, -16
	vmovdqa	xmm3, xmm0
	vpsrldq	xmm0, xmm0, 8
	add	r11, rsi
	vpaddd	xmm3, xmm3, xmm0
.L77:
	sub	r10, rsi
	lea	rdi, -1[r10]
	cmp	rdi, 6
	jbe	.L79
	add	rdx, rcx
	movzx	eax, r9b
	add	rdx, rbx
	mov	ah, al
	vmovq	xmm0, QWORD PTR [rdx+rsi]
	vmovd	xmm4, eax
	vpshuflw	xmm1, xmm4, 0
	vpcmpeqb	xmm0, xmm0, xmm1
	vmovq	xmm1, QWORD PTR .LC3[rip]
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
	test	r10b, 7
	je	.L102
	and	r10, -8
	add	r11, r10
.L79:
	xor	edx, edx
	cmp	BYTE PTR [rcx+r11], r9b
	sete	dl
	add	eax, edx
	lea	rdx, 1[r11]
	cmp	rdx, r8
	jnb	.L102
	xor	edx, edx
	cmp	BYTE PTR 1[rcx+r11], r9b
	sete	dl
	add	eax, edx
	lea	rdx, 2[r11]
	cmp	rdx, r8
	jnb	.L102
	xor	edx, edx
	cmp	BYTE PTR 2[rcx+r11], r9b
	sete	dl
	add	eax, edx
	lea	rdx, 3[r11]
	cmp	rdx, r8
	jnb	.L102
	xor	edx, edx
	cmp	BYTE PTR 3[rcx+r11], r9b
	sete	dl
	add	eax, edx
	lea	rdx, 4[r11]
	cmp	rdx, r8
	jnb	.L102
	xor	edx, edx
	cmp	BYTE PTR 4[rcx+r11], r9b
	sete	dl
	add	eax, edx
	lea	rdx, 5[r11]
	cmp	rdx, r8
	jnb	.L102
	xor	edx, edx
	cmp	BYTE PTR 5[rcx+r11], r9b
	sete	dl
	add	eax, edx
	lea	rdx, 6[r11]
	cmp	rdx, r8
	jnb	.L102
	xor	edx, edx
	cmp	BYTE PTR 6[rcx+r11], r9b
	sete	dl
	add	eax, edx
	vzeroupper
	pop	rbx
	pop	rsi
	pop	rdi
	pop	rbp
	ret
	.p2align 4
	.p2align 3
.L102:
	vzeroupper
	pop	rbx
	pop	rsi
	pop	rdi
	pop	rbp
	ret
	.p2align 4
	.p2align 3
.L81:
	xor	eax, eax
	ret
.L82:
	vpxor	xmm3, xmm3, xmm3
	xor	edx, edx
	xor	eax, eax
	jmp	.L69
.L106:
	vmovd	xmm2, eax
	mov	r11, rdx
	xor	ebx, ebx
	jmp	.L74
.L107:
	vmovd	xmm3, eax
	xor	esi, esi
	jmp	.L77
.L93:
	vzeroupper
	ret
	.p2align 4
	.globl	k_blend_u8_g3_512
	.def	k_blend_u8_g3_512;	.scl	2;	.type	32;	.endef
k_blend_u8_g3_512:
	test	r9, r9
	je	.L145
	push	rbp
	mov	r11, rdx
	mov	rbp, rsp
	push	r13
	push	r12
	push	rdi
	push	rsi
	mov	esi, r8d
	push	rbx
	mov	rbx, r9
	movzx	eax, sil
	movzx	r8d, r8b
	mov	r9d, 255
	vmovd	xmm18, eax
	lea	rax, -1[rbx]
	sub	r9d, r8d
	cmp	rax, 62
	jbe	.L121
	vmovdqu8	zmm17, ZMMWORD PTR .LC5[rip]
	mov	r10d, 8388736
	vpbroadcastw	zmm16, xmm18
	vpbroadcastw	zmm5, r9d
	vpbroadcastd	zmm4, r10d
	mov	rdx, rbx
	and	rdx, -64
	xor	eax, eax
	.p2align 4
	.p2align 3
.L111:
	vmovdqu8	zmm2, ZMMWORD PTR [rcx+rax]
	vmovdqu8	zmm0, ZMMWORD PTR [r11+rax]
	vpmovzxbw	zmm3, ymm2
	vpmovzxbw	zmm1, ymm0
	vextracti64x4	ymm2, zmm2, 0x1
	vextracti64x4	ymm0, zmm0, 0x1
	vpmovzxbw	zmm2, ymm2
	vpmullw	zmm1, zmm1, zmm16
	vpmullw	zmm3, zmm3, zmm5
	vpmovzxbw	zmm0, ymm0
	vpmullw	zmm2, zmm2, zmm5
	vpmullw	zmm0, zmm0, zmm16
	vpaddw	zmm1, zmm1, zmm3
	vpaddw	zmm1, zmm1, zmm4
	vpsrlw	zmm1, zmm1, 8
	vpaddw	zmm0, zmm0, zmm2
	vpaddw	zmm0, zmm0, zmm4
	vpsrlw	zmm0, zmm0, 8
	vpermt2b	zmm1, zmm17, zmm0
	vmovdqu8	ZMMWORD PTR [rcx+rax], zmm1
	add	rax, 64
	cmp	rdx, rax
	jne	.L111
	cmp	rbx, rdx
	je	.L142
.L110:
	mov	rax, rbx
	sub	rax, rdx
	lea	r10, -1[rax]
	cmp	r10, 30
	jbe	.L122
	vmovdqu8	ymm0, YMMWORD PTR [r11+rdx]
	vmovdqu8	ymm2, YMMWORD PTR [rcx+rdx]
	vpbroadcastb	xmm3, esi
	vpbroadcastw	ymm4, r9d
	mov	r10d, 8388736
	vpmovzxbw	ymm3, xmm3
	vpbroadcastd	ymm5, r10d
	vpmovzxbw	ymm1, xmm0
	vextracti32x4	xmm0, ymm0, 0x1
	vpmullw	ymm1, ymm1, ymm3
	vpmovzxbw	ymm3, xmm2
	vpmovzxbw	ymm0, xmm0
	vpmullw	ymm3, ymm3, ymm4
	vextracti32x4	xmm2, ymm2, 0x1
	vpmovzxbw	ymm2, xmm2
	vpaddw	ymm1, ymm1, ymm5
	vpmullw	ymm2, ymm2, ymm4
	vpaddw	ymm1, ymm1, ymm3
	vpbroadcastb	xmm3, esi
	vpmovzxbw	ymm3, xmm3
	vpsrlw	ymm1, ymm1, 8
	vpmullw	ymm0, ymm0, ymm3
	vpaddw	ymm0, ymm0, ymm5
	vpaddw	ymm0, ymm0, ymm2
	vmovdqu8	ymm2, YMMWORD PTR .LC7[rip]
	vpsrlw	ymm0, ymm0, 8
	vpermt2b	ymm1, ymm2, ymm0
	vmovdqu8	YMMWORD PTR [rcx+rdx], ymm1
	test	al, 31
	je	.L142
	mov	rdi, rax
	and	rdi, -32
	lea	r10, [rdx+rdi]
.L115:
	sub	rax, rdi
	lea	r12, -1[rax]
	cmp	r12, 14
	jbe	.L123
	lea	r13, [rdx+rdi]
	vpbroadcastb	xmm1, esi
	vpbroadcastw	xmm4, r9d
	mov	esi, 8388736
	vmovdqu8	xmm0, XMMWORD PTR [r11+r13]
	vmovdqu8	xmm3, XMMWORD PTR [rcx+r13]
	vpmovzxbw	xmm5, xmm1
	vpsrldq	xmm1, xmm1, 8
	vpmovzxbw	xmm1, xmm1
	vpmovzxbw	xmm2, xmm0
	vpsrldq	xmm0, xmm0, 8
	vpmovzxbw	xmm0, xmm0
	vpmullw	xmm0, xmm0, xmm1
	vmovdqu8	xmm1, XMMWORD PTR .LC9[rip]
	vpmullw	xmm2, xmm2, xmm5
	vpmovzxbw	xmm16, xmm3
	vpsrldq	xmm3, xmm3, 8
	vpmovzxbw	xmm3, xmm3
	vpmullw	xmm16, xmm16, xmm4
	vpmullw	xmm3, xmm3, xmm4
	vpbroadcastd	xmm5, esi
	vpaddw	xmm2, xmm2, xmm5
	vpaddw	xmm0, xmm0, xmm5
	vpaddw	xmm2, xmm2, xmm16
	vpaddw	xmm0, xmm0, xmm3
	vpsrlw	xmm2, xmm2, 8
	vpsrlw	xmm0, xmm0, 8
	vpermi2b	xmm1, xmm2, xmm0
	vmovdqu8	XMMWORD PTR [rcx+r13], xmm1
	test	al, 15
	je	.L142
	mov	rsi, rax
	and	rsi, -16
	add	r10, rsi
.L117:
	sub	rax, rsi
	lea	r12, -1[rax]
	cmp	r12, 6
	jbe	.L119
	add	rdx, rdi
	vmovd	xmm3, r9d
	vpshuflw	xmm5, xmm18, 0
	add	rdx, rsi
	vpshuflw	xmm3, xmm3, 0
	vmovq	xmm2, QWORD PTR [rcx+rdx]
	vmovq	xmm0, QWORD PTR [r11+rdx]
	vpmovzxbw	xmm4, xmm2
	vpmovzxbw	xmm1, xmm0
	vpsrlq	xmm2, xmm2, 32
	vpsrlq	xmm0, xmm0, 32
	vpmovzxbw	xmm2, xmm2
	vpmovzxbw	xmm0, xmm0
	vpmullw	xmm4, xmm4, xmm3
	vpmullw	xmm1, xmm1, xmm5
	vpmullw	xmm2, xmm2, xmm3
	vpaddw	xmm1, xmm1, xmm4
	vpmullw	xmm0, xmm0, xmm5
	vmovq	xmm4, QWORD PTR .LC10[rip]
	vpaddw	xmm0, xmm0, xmm2
	vmovq	xmm2, QWORD PTR .LC11[rip]
	vpaddw	xmm1, xmm1, xmm4
	vpaddw	xmm0, xmm0, xmm4
	vpsrlw	xmm1, xmm1, 8
	vpsrlw	xmm0, xmm0, 8
	vpand	xmm1, xmm2, xmm1
	vpand	xmm2, xmm2, xmm0
	vpackuswb	xmm1, xmm1, xmm2
	vpshufd	xmm1, xmm1, 8
	vmovq	QWORD PTR [rcx+rdx], xmm1
	test	al, 7
	je	.L142
	and	rax, -8
	add	r10, rax
.L119:
	lea	rsi, [rcx+r10]
	movzx	edx, BYTE PTR [r11+r10]
	movzx	eax, BYTE PTR [rsi]
	imul	edx, r8d
	imul	eax, r9d
	lea	eax, 128[rdx+rax]
	mov	BYTE PTR [rsi], ah
	lea	rax, 1[r10]
	cmp	rax, rbx
	jnb	.L142
	lea	rsi, [rcx+rax]
	movzx	edx, BYTE PTR 1[r11+r10]
	movzx	eax, BYTE PTR [rsi]
	imul	edx, r8d
	imul	eax, r9d
	lea	eax, 128[rdx+rax]
	mov	BYTE PTR [rsi], ah
	lea	rax, 2[r10]
	cmp	rax, rbx
	jnb	.L142
	lea	rsi, [rcx+rax]
	movzx	edx, BYTE PTR 2[r11+r10]
	movzx	eax, BYTE PTR [rsi]
	imul	edx, r8d
	imul	eax, r9d
	lea	eax, 128[rdx+rax]
	mov	BYTE PTR [rsi], ah
	lea	rax, 3[r10]
	cmp	rax, rbx
	jnb	.L142
	lea	rsi, [rcx+rax]
	movzx	edx, BYTE PTR 3[r11+r10]
	movzx	eax, BYTE PTR [rsi]
	imul	edx, r8d
	imul	eax, r9d
	lea	eax, 128[rdx+rax]
	mov	BYTE PTR [rsi], ah
	lea	rax, 4[r10]
	cmp	rax, rbx
	jnb	.L142
	lea	rsi, [rcx+rax]
	movzx	eax, BYTE PTR 4[r11+r10]
	movzx	edx, BYTE PTR [rsi]
	imul	eax, r8d
	imul	edx, r9d
	lea	eax, 128[rdx+rax]
	mov	BYTE PTR [rsi], ah
	lea	rax, 5[r10]
	cmp	rax, rbx
	jnb	.L142
	lea	rsi, [rcx+rax]
	movzx	eax, BYTE PTR 5[r11+r10]
	add	r10, 6
	movzx	edx, BYTE PTR [rsi]
	imul	eax, r8d
	imul	edx, r9d
	lea	eax, 128[rdx+rax]
	mov	BYTE PTR [rsi], ah
	cmp	r10, rbx
	jnb	.L142
	add	rcx, r10
	movzx	edx, BYTE PTR [r11+r10]
	movzx	eax, BYTE PTR [rcx]
	imul	edx, r8d
	imul	eax, r9d
	lea	eax, 128[rdx+rax]
	mov	BYTE PTR [rcx], ah
	vzeroupper
	pop	rbx
	pop	rsi
	pop	rdi
	pop	r12
	pop	r13
	pop	rbp
	ret
	.p2align 4
	.p2align 3
.L142:
	vzeroupper
	pop	rbx
	pop	rsi
	pop	rdi
	pop	r12
	pop	r13
	pop	rbp
	ret
	.p2align 4
	.p2align 3
.L145:
	ret
.L121:
	xor	edx, edx
	jmp	.L110
.L122:
	mov	r10, rdx
	xor	edi, edi
	jmp	.L115
.L123:
	xor	esi, esi
	jmp	.L117
	.section .rdata,"dr"
	.align 8
.LC3:
	.byte	1
	.byte	1
	.byte	1
	.byte	1
	.byte	1
	.byte	1
	.byte	1
	.byte	1
	.align 64
.LC5:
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
	.set	.LC7,.LC5
	.set	.LC9,.LC5
	.align 8
.LC10:
	.word	128
	.word	128
	.word	128
	.word	128
	.align 8
.LC11:
	.word	255
	.word	255
	.word	255
	.word	255
	.ident	"GCC: (Rev13, Built by MSYS2 project) 15.2.0"
