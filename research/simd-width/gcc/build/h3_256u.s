	.file	"kernels.c"
	.intel_syntax noprefix
	.text
	.p2align 4
	.globl	"k_saxpy_h3_256u"
	.def	"k_saxpy_h3_256u";	.scl	2;	.type	32;	.endef
"k_saxpy_h3_256u":
	vbroadcastss	ymm3, xmm2
	test	r9, r9
	je	.L11
	lea	rax, -1[r9]
	cmp	rax, 6
	jbe	.L6
	mov	r8, r9
	shr	r8, 3
	vmovaps	ymm1, ymm3
	mov	r10, r8
	sal	r10, 5
	xor	eax, eax
	.p2align 5
	.p2align 4
	.p2align 3
.L4:
	vmovups	ymm0, YMMWORD PTR [rdx+rax]
	vfmadd213ps	ymm0, ymm1, YMMWORD PTR [rcx+rax]
	vmovups	YMMWORD PTR [rcx+rax], ymm0
	add	rax, 32
	cmp	rax, r10
	jne	.L4
	lea	rax, 0[0+r8*8]
	cmp	r9, rax
	je	.L11
.L3:
	mov	r8, r9
	sub	r8, rax
	lea	r10, -1[r8]
	cmp	r10, 2
	jbe	.L5
	vmovups	xmm4, XMMWORD PTR [rcx+rax*4]
	vfmadd132ps	xmm3, xmm4, XMMWORD PTR [rdx+rax*4]
	mov	r10, r8
	and	r10, -4
	and	r8d, 3
	vmovups	XMMWORD PTR [rcx+rax*4], xmm3
	je	.L11
	add	rax, r10
.L5:
	lea	r8, 0[0+rax*4]
	lea	r10, 1[rax]
	vmovss	xmm0, DWORD PTR [rdx+r8]
	vfmadd213ss	xmm0, xmm2, DWORD PTR [rcx+r8]
	vmovss	DWORD PTR [rcx+r8], xmm0
	cmp	r10, r9
	jnb	.L11
	vmovss	xmm0, DWORD PTR 4[rdx+r8]
	vfmadd213ss	xmm0, xmm2, DWORD PTR 4[rcx+r8]
	add	rax, 2
	vmovss	DWORD PTR 4[rcx+r8], xmm0
	cmp	rax, r9
	jnb	.L11
	vmovss	xmm5, DWORD PTR 8[rcx+r8]
	vfmadd132ss	xmm2, xmm5, DWORD PTR 8[rdx+r8]
	vmovss	DWORD PTR 8[rcx+r8], xmm2
.L11:
	vzeroupper
	ret
.L6:
	xor	eax, eax
	jmp	.L3
	.p2align 4
	.globl	"k_sum_u32_h3_256u"
	.def	"k_sum_u32_h3_256u";	.scl	2;	.type	32;	.endef
"k_sum_u32_h3_256u":
	mov	r9, rcx
	test	rdx, rdx
	je	.L18
	lea	rax, -1[rdx]
	vpxor	xmm2, xmm2, xmm2
	cmp	rax, 6
	jbe	.L19
	mov	r8, rdx
	shr	r8, 3
	mov	rax, rcx
	mov	rcx, r8
	sal	rcx, 5
	add	rcx, r9
	.p2align 5
	.p2align 4
	.p2align 3
.L16:
	vmovdqu	ymm1, YMMWORD PTR [rax]
	add	rax, 32
	vpsrld	ymm0, ymm1, 3
	vpxord	ymm0, ymm0, ymm1
	vpaddd	ymm2, ymm2, ymm0
	cmp	rcx, rax
	jne	.L16
	vextracti32x4	xmm1, ymm2, 0x1
	lea	rax, 0[0+r8*8]
	vpaddd	xmm1, xmm1, xmm2
	vpshufd	xmm2, xmm1, 238
	vpaddd	xmm2, xmm2, xmm1
	vpshufd	xmm0, xmm2, 85
	vpaddd	xmm0, xmm0, xmm2
	vmovd	ecx, xmm0
	cmp	rdx, rax
	je	.L21
	vzeroupper
.L15:
	mov	r8, rdx
	sub	r8, rax
	lea	rcx, -1[r8]
	cmp	rcx, 2
	jbe	.L17
	vmovdqu	xmm2, XMMWORD PTR [r9+rax*4]
	mov	r10, r8
	and	r10, -4
	and	r8d, 3
	vpsrld	xmm0, xmm2, 3
	vpxord	xmm0, xmm0, xmm2
	vpaddd	xmm0, xmm0, xmm1
	vpshufd	xmm1, xmm0, 238
	vpaddd	xmm1, xmm1, xmm0
	vpshufd	xmm0, xmm1, 85
	vpaddd	xmm0, xmm0, xmm1
	vmovd	ecx, xmm0
	je	.L13
	add	rax, r10
.L17:
	vmovd	xmm1, DWORD PTR [r9+rax*4]
	vpsrld	xmm2, xmm1, 3
	vpxord	xmm1, xmm2, xmm1
	lea	r8, 1[rax]
	vpaddd	xmm0, xmm0, xmm1
	vmovd	ecx, xmm0
	cmp	r8, rdx
	jnb	.L13
	vmovd	xmm1, DWORD PTR 4[r9+rax*4]
	vpsrld	xmm2, xmm1, 3
	vpxord	xmm1, xmm2, xmm1
	lea	r8, 2[rax]
	vpaddd	xmm0, xmm0, xmm1
	vmovd	ecx, xmm0
	cmp	r8, rdx
	jnb	.L13
	vmovd	xmm1, DWORD PTR 8[r9+rax*4]
	vpsrld	xmm2, xmm1, 3
	vpxord	xmm1, xmm2, xmm1
	vpaddd	xmm0, xmm0, xmm1
	vmovd	ecx, xmm0
.L13:
	mov	eax, ecx
	ret
	.p2align 4
	.p2align 3
.L18:
	xor	ecx, ecx
	mov	eax, ecx
	ret
	.p2align 4
	.p2align 3
.L21:
	mov	eax, ecx
	vzeroupper
	ret
.L19:
	vmovdqa	xmm1, xmm2
	xor	eax, eax
	vpxor	xmm0, xmm0, xmm0
	jmp	.L15
	.p2align 4
	.globl	"k_count_u8_h3_256u"
	.def	"k_count_u8_h3_256u";	.scl	2;	.type	32;	.endef
"k_count_u8_h3_256u":
	test	r8, r8
	je	.L29
	vpxord	xmm17, xmm17, xmm17
	lea	rax, -1[r8]
	mov	r9d, edx
	vpbroadcastb	ymm16, edx
	vpternlogd	ymm17, ymm17, ymm17, 0xFF
	vpxor	xmm3, xmm3, xmm3
	cmp	rax, 30
	jbe	.L30
	mov	r11, r8
	and	r11, -32
	mov	rax, rcx
	lea	rdx, [r11+rcx]
	.p2align 4
	.p2align 3
.L25:
	vpcmpb	k1, ymm16, YMMWORD PTR [rax], 0
	add	rax, 32
	vpabsb	ymm0{k1}{z}, ymm17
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
	jne	.L25
	vextracti32x4	xmm0, ymm3, 0x1
	vpaddd	xmm0, xmm0, xmm3
	vpshufd	xmm1, xmm0, 238
	vpaddd	xmm1, xmm1, xmm0
	vpshufd	xmm2, xmm1, 85
	vpaddd	xmm1, xmm2, xmm1
	vmovd	eax, xmm1
	cmp	r8, r11
	je	.L32
	vmovdqa	xmm2, xmm0
	vzeroupper
.L24:
	push	rbp
	mov	rdx, r8
	sub	rdx, r11
	mov	rbp, rsp
	lea	r10, -1[rdx]
	sub	rsp, 16
	mov	QWORD PTR -16[rbp], rbx
	cmp	r10, 14
	jbe	.L43
	vpcmpeqb	k1, xmm16, XMMWORD PTR [rcx+r11]
	mov	rbx, rdx
	and	rbx, -16
	vpabsb	xmm1{k1}{z}, xmm17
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
	vpshufd	xmm1, xmm0, 238
	vpaddd	xmm1, xmm1, xmm0
	vpshufd	xmm2, xmm1, 85
	vpaddd	xmm1, xmm2, xmm1
	vmovd	eax, xmm1
	test	dl, 15
	je	.L22
	mov	QWORD PTR -8[rbp], rsi
	vmovdqa	xmm3, xmm0
	lea	r10, [r11+rbx]
	vpsrldq	xmm0, xmm0, 8
	vpaddd	xmm3, xmm3, xmm0
.L27:
	sub	rdx, rbx
	lea	rsi, -1[rdx]
	cmp	rsi, 6
	jbe	.L28
	add	r11, rcx
	movzx	eax, r9b
	vmovq	xmm0, QWORD PTR [r11+rbx]
	mov	ah, al
	mov	r11, rdx
	and	r11, -8
	vmovd	xmm4, eax
	and	edx, 7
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
	je	.L42
	add	r10, r11
.L28:
	xor	edx, edx
	cmp	BYTE PTR [rcx+r10], r9b
	sete	dl
	add	eax, edx
	lea	rdx, 1[r10]
	cmp	rdx, r8
	jnb	.L42
	xor	edx, edx
	cmp	BYTE PTR 1[rcx+r10], r9b
	sete	dl
	add	eax, edx
	lea	rdx, 2[r10]
	cmp	rdx, r8
	jnb	.L42
	xor	edx, edx
	cmp	BYTE PTR 2[rcx+r10], r9b
	sete	dl
	add	eax, edx
	lea	rdx, 3[r10]
	cmp	rdx, r8
	jnb	.L42
	xor	edx, edx
	cmp	BYTE PTR 3[rcx+r10], r9b
	sete	dl
	add	eax, edx
	lea	rdx, 4[r10]
	cmp	rdx, r8
	jnb	.L42
	xor	edx, edx
	cmp	BYTE PTR 4[rcx+r10], r9b
	sete	dl
	add	eax, edx
	lea	rdx, 5[r10]
	cmp	rdx, r8
	jnb	.L42
	xor	edx, edx
	cmp	BYTE PTR 5[rcx+r10], r9b
	sete	dl
	add	r10, 6
	add	eax, edx
	cmp	r10, r8
	jnb	.L42
	xor	edx, edx
	cmp	BYTE PTR [rcx+r10], r9b
	mov	rsi, QWORD PTR -8[rbp]
	mov	rbx, QWORD PTR -16[rbp]
	leave
	sete	dl
	add	eax, edx
	ret
	.p2align 4
	.p2align 3
.L42:
	mov	rsi, QWORD PTR -8[rbp]
.L22:
	mov	rbx, QWORD PTR -16[rbp]
	leave
	ret
	.p2align 4
	.p2align 3
.L29:
	xor	eax, eax
	ret
.L30:
	vmovdqa	xmm2, xmm3
	xor	r11d, r11d
	xor	eax, eax
	jmp	.L24
.L43:
	mov	QWORD PTR -8[rbp], rsi
	vmovd	xmm3, eax
	mov	r10, r11
	xor	ebx, ebx
	jmp	.L27
.L32:
	vzeroupper
	ret
	.p2align 4
	.globl	"k_blend_u8_h3_256u"
	.def	"k_blend_u8_h3_256u";	.scl	2;	.type	32;	.endef
"k_blend_u8_h3_256u":
	test	r9, r9
	je	.L66
	push	rbp
	mov	eax, 8388736
	mov	r11d, 255
	mov	rbp, rsp
	push	r12
	push	rdi
	push	rsi
	movzx	esi, r8b
	push	rbx
	vpbroadcastd	ymm20, eax
	lea	rax, -1[r9]
	sub	rsp, 16
	movzx	r8d, sil
	vpbroadcastb	xmm19, esi
	and	rsp, -32
	sub	r11d, r8d
	vmovaps	XMMWORD PTR [rsp], xmm6
	vpbroadcastw	ymm3, r11d
	cmp	rax, 30
	jbe	.L50
	vmovdqa64	ymm21, YMMWORD PTR .LC4[rip]
	vpmovzxbw	ymm18, xmm19
	mov	r10, r9
	and	r10, -32
	vmovdqa64	ymm16, ymm3
	xor	eax, eax
	vmovdqa64	ymm17, ymm18
	.p2align 4
	.p2align 3
.L47:
	vmovdqu	ymm0, YMMWORD PTR [rdx+rax]
	vmovdqu	ymm2, YMMWORD PTR [rcx+rax]
	vpmovzxbw	ymm1, xmm0
	vextracti32x4	xmm0, ymm0, 0x1
	vpmovzxbw	ymm4, xmm2
	vpmovzxbw	ymm0, xmm0
	vpmullw	ymm1, ymm1, ymm18
	vextracti32x4	xmm2, ymm2, 0x1
	vpmullw	ymm0, ymm0, ymm17
	vpmullw	ymm4, ymm4, ymm16
	vpmovzxbw	ymm2, xmm2
	vpmullw	ymm2, ymm2, ymm16
	vpaddw	ymm1, ymm1, ymm20
	vpaddw	ymm0, ymm0, ymm20
	vpaddw	ymm1, ymm1, ymm4
	vpsrlw	ymm1, ymm1, 8
	vpaddw	ymm0, ymm0, ymm2
	vpsrlw	ymm0, ymm0, 8
	vpermt2b	ymm1, ymm21, ymm0
	vmovdqu	YMMWORD PTR [rcx+rax], ymm1
	add	rax, 32
	cmp	r10, rax
	jne	.L47
	cmp	r9, r10
	je	.L63
.L46:
	mov	rbx, r9
	sub	rbx, r10
	lea	rax, -1[rbx]
	cmp	rax, 14
	jbe	.L51
	vmovdqu	xmm0, XMMWORD PTR [rdx+r10]
	vmovdqu	xmm2, XMMWORD PTR [rcx+r10]
	vpmovzxbw	xmm5, xmm19
	vpsrldq	xmm19, xmm19, 8
	mov	rdi, rbx
	and	rdi, -16
	vpmovzxbw	xmm19, xmm19
	vpmovzxbw	xmm1, xmm0
	vpsrldq	xmm0, xmm0, 8
	vpmovzxbw	xmm0, xmm0
	vpmullw	xmm1, xmm1, xmm5
	vpmullw	xmm0, xmm0, xmm19
	vpmovzxbw	xmm5, xmm2
	vpsrldq	xmm2, xmm2, 8
	vpmovzxbw	xmm2, xmm2
	vpmullw	xmm5, xmm5, xmm3
	vpmullw	xmm2, xmm2, xmm3
	vpaddw	xmm0, xmm0, xmm20
	vpaddw	xmm1, xmm1, xmm20
	vpaddw	xmm1, xmm1, xmm5
	vpaddw	xmm0, xmm0, xmm2
	vmovdqa	xmm2, XMMWORD PTR .LC6[rip]
	vpsrlw	xmm1, xmm1, 8
	vpsrlw	xmm0, xmm0, 8
	vpermt2b	xmm1, xmm2, xmm0
	vmovdqu	XMMWORD PTR [rcx+r10], xmm1
	test	bl, 15
	je	.L63
	lea	rax, [r10+rdi]
.L48:
	sub	rbx, rdi
	lea	r12, -1[rbx]
	cmp	r12, 6
	jbe	.L49
	add	r10, rdi
	vmovd	xmm6, esi
	vmovq	xmm4, QWORD PTR [rcx+r10]
	vmovq	xmm0, QWORD PTR [rdx+r10]
	vpshuflw	xmm2, xmm6, 0
	vmovdqa	xmm6, xmm3
	vpmovzxbw	xmm1, xmm0
	vpmovzxbw	xmm5, xmm4
	vpsrlq	xmm0, xmm0, 32
	vpmovzxbw	xmm0, xmm0
	vpmullw	xmm5, xmm5, xmm3
	vpmullw	xmm1, xmm1, xmm2
	vpaddw	xmm1, xmm1, xmm5
	vpmullw	xmm0, xmm0, xmm2
	vmovq	xmm5, QWORD PTR .LC7[rip]
	vmovq	xmm2, QWORD PTR .LC8[rip]
	vpsrlq	xmm3, xmm4, 32
	vpmovzxbw	xmm3, xmm3
	vpmullw	xmm3, xmm3, xmm6
	vpaddw	xmm0, xmm0, xmm3
	vpaddw	xmm1, xmm1, xmm5
	vpaddw	xmm0, xmm0, xmm5
	vpsrlw	xmm1, xmm1, 8
	vpsrlw	xmm0, xmm0, 8
	vpand	xmm1, xmm2, xmm1
	vpand	xmm2, xmm2, xmm0
	vpackuswb	xmm1, xmm1, xmm2
	vpshufd	xmm1, xmm1, 8
	vmovq	QWORD PTR [rcx+r10], xmm1
	mov	r10, rbx
	and	r10, -8
	and	ebx, 7
	je	.L63
	add	rax, r10
.L49:
	movzx	r10d, BYTE PTR [rcx+rax]
	movzx	ebx, BYTE PTR [rdx+rax]
	imul	r10d, r11d
	imul	ebx, r8d
	lea	ebx, 128[rbx+r10]
	lea	r10, 1[rax]
	mov	BYTE PTR [rcx+rax], bh
	cmp	r10, r9
	jnb	.L63
	lea	rsi, [rcx+r10]
	movzx	ebx, BYTE PTR 1[rdx+rax]
	movzx	r10d, BYTE PTR [rsi]
	imul	ebx, r8d
	imul	r10d, r11d
	lea	ebx, 128[rbx+r10]
	lea	r10, 2[rax]
	mov	BYTE PTR [rsi], bh
	cmp	r10, r9
	jnb	.L63
	lea	rsi, [rcx+r10]
	movzx	ebx, BYTE PTR 2[rdx+rax]
	movzx	r10d, BYTE PTR [rsi]
	imul	ebx, r8d
	imul	r10d, r11d
	lea	ebx, 128[rbx+r10]
	lea	r10, 3[rax]
	mov	BYTE PTR [rsi], bh
	cmp	r10, r9
	jnb	.L63
	lea	rsi, [rcx+r10]
	movzx	r10d, BYTE PTR 3[rdx+rax]
	movzx	ebx, BYTE PTR [rsi]
	imul	r10d, r8d
	imul	ebx, r11d
	lea	ebx, 128[rbx+r10]
	lea	r10, 4[rax]
	mov	BYTE PTR [rsi], bh
	cmp	r10, r9
	jnb	.L63
	lea	rsi, [rcx+r10]
	movzx	r10d, BYTE PTR 4[rdx+rax]
	movzx	ebx, BYTE PTR [rsi]
	imul	r10d, r8d
	imul	ebx, r11d
	lea	ebx, 128[rbx+r10]
	lea	r10, 5[rax]
	mov	BYTE PTR [rsi], bh
	cmp	r10, r9
	jnb	.L63
	lea	rsi, [rcx+r10]
	movzx	r10d, BYTE PTR 5[rdx+rax]
	add	rax, 6
	movzx	ebx, BYTE PTR [rsi]
	imul	r10d, r8d
	imul	ebx, r11d
	lea	ebx, 128[rbx+r10]
	mov	BYTE PTR [rsi], bh
	cmp	rax, r9
	jnb	.L63
	add	rcx, rax
	movzx	edx, BYTE PTR [rdx+rax]
	movzx	eax, BYTE PTR [rcx]
	imul	edx, r8d
	imul	eax, r11d
	lea	eax, 128[rdx+rax]
	mov	BYTE PTR [rcx], ah
	vzeroupper
	jmp	.L64
	.p2align 4
	.p2align 3
.L63:
	vzeroupper
.L64:
	vmovaps	xmm6, XMMWORD PTR [rsp]
	lea	rsp, -32[rbp]
	pop	rbx
	pop	rsi
	pop	rdi
	pop	r12
	pop	rbp
	ret
	.p2align 4
	.p2align 3
.L66:
	ret
.L50:
	xor	r10d, r10d
	jmp	.L46
.L51:
	mov	rax, r10
	xor	edi, edi
	jmp	.L48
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
	.ident	"GCC: (MinGW-W64 x86_64-ucrt-posix-seh, built by Brecht Sanders, r3) 16.2.0"
