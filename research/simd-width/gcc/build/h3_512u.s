	.file	"kernels.c"
	.intel_syntax noprefix
	.text
	.p2align 4
	.globl	"k_saxpy_h3_512u"
	.def	"k_saxpy_h3_512u";	.scl	2;	.type	32;	.endef
"k_saxpy_h3_512u":
	test	r9, r9
	je	.L15
	lea	rax, -1[r9]
	vbroadcastss	zmm3, xmm2
	cmp	rax, 14
	jbe	.L7
	mov	r8, r9
	shr	r8, 4
	vmovaps	zmm1, zmm3
	mov	r10, r8
	sal	r10, 6
	xor	eax, eax
	.p2align 5
	.p2align 4
	.p2align 3
.L4:
	vmovups	zmm0, ZMMWORD PTR [rdx+rax]
	vfmadd213ps	zmm0, zmm1, ZMMWORD PTR [rcx+rax]
	vmovups	ZMMWORD PTR [rcx+rax], zmm0
	add	rax, 64
	cmp	rax, r10
	jne	.L4
	mov	rax, r8
	sal	rax, 4
	cmp	r9, rax
	je	.L15
.L3:
	mov	r8, r9
	sub	r8, rax
	lea	r10, -1[r8]
	cmp	r10, 6
	jbe	.L8
	vmovups	ymm4, YMMWORD PTR [rcx+rax*4]
	vmovaps	ymm0, ymm3
	vfmadd132ps	ymm0, ymm4, YMMWORD PTR [rdx+rax*4]
	mov	r11, r8
	and	r11, -8
	vmovups	YMMWORD PTR [rcx+rax*4], ymm0
	test	r8b, 7
	je	.L15
	lea	r10, [rax+r11]
.L5:
	push	rbp
	sub	r8, r11
	mov	rbp, rsp
	push	rbx
	lea	rbx, -1[r8]
	cmp	rbx, 2
	jbe	.L6
	add	rax, r11
	vmovups	xmm5, XMMWORD PTR [rcx+rax*4]
	vfmadd132ps	xmm3, xmm5, XMMWORD PTR [rdx+rax*4]
	vmovups	XMMWORD PTR [rcx+rax*4], xmm3
	mov	rax, r8
	and	rax, -4
	and	r8d, 3
	je	.L13
	add	r10, rax
.L6:
	lea	rax, 0[0+r10*4]
	lea	r8, 1[r10]
	vmovss	xmm0, DWORD PTR [rdx+rax]
	vfmadd213ss	xmm0, xmm2, DWORD PTR [rcx+rax]
	vmovss	DWORD PTR [rcx+rax], xmm0
	cmp	r8, r9
	jnb	.L13
	vmovss	xmm0, DWORD PTR 4[rdx+rax]
	vfmadd213ss	xmm0, xmm2, DWORD PTR 4[rcx+rax]
	add	r10, 2
	vmovss	DWORD PTR 4[rcx+rax], xmm0
	cmp	r10, r9
	jnb	.L13
	vmovss	xmm5, DWORD PTR 8[rcx+rax]
	vfmadd132ss	xmm2, xmm5, DWORD PTR 8[rdx+rax]
	vmovss	DWORD PTR 8[rcx+rax], xmm2
.L13:
	vzeroupper
	mov	rbx, QWORD PTR -8[rbp]
	leave
	ret
.L7:
	xor	eax, eax
	jmp	.L3
.L8:
	mov	r10, rax
	xor	r11d, r11d
	jmp	.L5
.L15:
	vzeroupper
	ret
	.p2align 4
	.globl	"k_sum_u32_h3_512u"
	.def	"k_sum_u32_h3_512u";	.scl	2;	.type	32;	.endef
"k_sum_u32_h3_512u":
	mov	r9, rcx
	mov	r8, rdx
	test	rdx, rdx
	je	.L25
	lea	rax, -1[rdx]
	vpxor	xmm2, xmm2, xmm2
	cmp	rax, 14
	jbe	.L26
	mov	rcx, rdx
	shr	rcx, 4
	mov	rdx, rcx
	sal	rdx, 6
	mov	rax, r9
	add	rdx, r9
	.p2align 6
	.p2align 4
	.p2align 3
.L21:
	vmovdqu32	zmm1, ZMMWORD PTR [rax]
	add	rax, 64
	vpsrld	zmm0, zmm1, 3
	vpxord	zmm0, zmm0, zmm1
	vpaddd	zmm2, zmm2, zmm0
	cmp	rdx, rax
	jne	.L21
	vextracti32x8	ymm1, zmm2, 0x1
	mov	rax, rcx
	sal	rax, 4
	vpaddd	ymm1, ymm1, ymm2
	vextracti32x4	xmm0, ymm1, 0x1
	vpaddd	xmm0, xmm0, xmm1
	vpshufd	xmm2, xmm0, 238
	vpaddd	xmm2, xmm2, xmm0
	vpshufd	xmm0, xmm2, 85
	vpaddd	xmm0, xmm0, xmm2
	vmovd	r10d, xmm0
	cmp	r8, rax
	je	.L32
.L20:
	mov	rdx, r8
	sub	rdx, rax
	lea	rcx, -1[rdx]
	cmp	rcx, 6
	jbe	.L33
	vmovdqu	ymm2, YMMWORD PTR [r9+rax*4]
	mov	r11, rdx
	and	r11, -8
	vpsrld	ymm0, ymm2, 3
	vpxord	ymm0, ymm0, ymm2
	vpaddd	ymm0, ymm0, ymm1
	vextracti32x4	xmm1, ymm0, 0x1
	vpaddd	xmm1, xmm1, xmm0
	vpshufd	xmm2, xmm1, 238
	vpaddd	xmm2, xmm2, xmm1
	vpshufd	xmm0, xmm2, 85
	vpaddd	xmm0, xmm0, xmm2
	vmovd	r10d, xmm0
	test	dl, 7
	je	.L32
	lea	rcx, [rax+r11]
.L23:
	sub	rdx, r11
	lea	r10, -1[rdx]
	cmp	r10, 2
	jbe	.L24
	add	rax, r11
	vmovdqu	xmm2, XMMWORD PTR [r9+rax*4]
	mov	rax, rdx
	and	rax, -4
	and	edx, 3
	vpsrld	xmm0, xmm2, 3
	vpxord	xmm0, xmm0, xmm2
	vpaddd	xmm0, xmm0, xmm1
	vpshufd	xmm1, xmm0, 238
	vpaddd	xmm1, xmm1, xmm0
	vpshufd	xmm0, xmm1, 85
	vpaddd	xmm0, xmm0, xmm1
	vmovd	r10d, xmm0
	je	.L32
	add	rcx, rax
.L24:
	vmovd	xmm1, DWORD PTR [r9+rcx*4]
	vpsrld	xmm2, xmm1, 3
	vpxord	xmm1, xmm2, xmm1
	lea	rax, 1[rcx]
	vpaddd	xmm0, xmm0, xmm1
	vmovd	r10d, xmm0
	cmp	rax, r8
	jnb	.L32
	vmovd	xmm1, DWORD PTR 4[r9+rcx*4]
	vpsrld	xmm2, xmm1, 3
	vpxord	xmm1, xmm2, xmm1
	lea	rax, 2[rcx]
	vpaddd	xmm0, xmm0, xmm1
	vmovd	r10d, xmm0
	cmp	rax, r8
	jnb	.L32
	vmovd	xmm1, DWORD PTR 8[r9+rcx*4]
	vpsrld	xmm2, xmm1, 3
	vpxord	xmm1, xmm2, xmm1
	vpaddd	xmm0, xmm0, xmm1
	vmovd	r10d, xmm0
	vzeroupper
	mov	eax, r10d
	ret
	.p2align 4
	.p2align 3
.L32:
	mov	eax, r10d
	vzeroupper
	ret
	.p2align 4
	.p2align 3
.L25:
	xor	r10d, r10d
	mov	eax, r10d
	ret
.L26:
	vpxor	xmm0, xmm0, xmm0
	vmovdqa	ymm1, ymm2
	xor	eax, eax
	vmovd	r10d, xmm0
	jmp	.L20
.L33:
	vmovd	xmm1, r10d
	mov	rcx, rax
	xor	r11d, r11d
	jmp	.L23
	.p2align 4
	.globl	"k_count_u8_h3_512u"
	.def	"k_count_u8_h3_512u";	.scl	2;	.type	32;	.endef
"k_count_u8_h3_512u":
	test	r8, r8
	je	.L43
	push	rbp
	vpxor	xmm5, xmm5, xmm5
	lea	rax, -1[r8]
	vpbroadcastb	zmm4, edx
	mov	rbp, rsp
	mov	r9, rcx
	sub	rsp, 24
	mov	r10d, edx
	mov	QWORD PTR -16[rbp], rsi
	vpternlogd	zmm5, zmm5, zmm5, 0xFF
	vpxor	xmm3, xmm3, xmm3
	cmp	rax, 62
	jbe	.L44
	mov	rsi, r8
	and	rsi, -64
	vmovdqa64	zmm17, zmm4
	vmovdqa64	zmm16, zmm5
	mov	rax, rcx
	lea	rdx, [rsi+rcx]
	.p2align 4
	.p2align 3
.L37:
	vpcmpb	k1, zmm17, ZMMWORD PTR [rax], 0
	add	rax, 64
	vpabsb	zmm0{k1}{z}, zmm16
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
	jne	.L37
	vextracti32x8	ymm0, zmm3, 0x1
	vpaddd	ymm0, ymm0, ymm3
	vextracti32x4	xmm2, ymm0, 0x1
	vpaddd	xmm2, xmm2, xmm0
	vpshufd	xmm1, xmm2, 238
	vpaddd	xmm1, xmm1, xmm2
	vpshufd	xmm2, xmm1, 85
	vpaddd	xmm1, xmm2, xmm1
	vmovd	eax, xmm1
	cmp	r8, rsi
	je	.L34
	vmovdqa	ymm3, ymm0
.L36:
	mov	rcx, r8
	sub	rcx, rsi
	lea	rdx, -1[rcx]
	cmp	rdx, 30
	jbe	.L58
	vpcmpb	k1, ymm4, YMMWORD PTR [r9+rsi], 0
	mov	r11, rcx
	and	r11, -32
	vpabsb	ymm1{k1}{z}, ymm5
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
	vpshufd	xmm1, xmm0, 238
	vpaddd	xmm1, xmm1, xmm0
	vpshufd	xmm2, xmm1, 85
	vpaddd	xmm1, xmm2, xmm1
	vmovd	eax, xmm1
	test	cl, 31
	je	.L34
	mov	QWORD PTR -24[rbp], rbx
	lea	rdx, [rsi+r11]
	vmovdqa	xmm2, xmm0
.L39:
	sub	rcx, r11
	lea	rbx, -1[rcx]
	cmp	rbx, 14
	jbe	.L59
	lea	rax, [r9+rsi]
	mov	rbx, rcx
	and	rbx, -16
	vpcmpeqb	k1, xmm4, XMMWORD PTR [rax+r11]
	vpabsb	xmm1{k1}{z}, xmm5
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
	test	cl, 15
	je	.L50
	mov	QWORD PTR -8[rbp], rdi
	vmovdqa	xmm3, xmm0
	add	rdx, rbx
	vpsrldq	xmm0, xmm0, 8
	vpaddd	xmm3, xmm3, xmm0
.L41:
	sub	rcx, rbx
	lea	rdi, -1[rcx]
	cmp	rdi, 6
	jbe	.L42
	lea	rax, [r9+rsi]
	add	rax, r11
	mov	r11, rcx
	and	r11, -8
	and	ecx, 7
	vmovq	xmm0, QWORD PTR [rax+rbx]
	movzx	eax, r10b
	mov	ah, al
	vmovd	xmm5, eax
	vpshuflw	xmm1, xmm5, 0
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
	je	.L57
	add	rdx, r11
.L42:
	xor	ecx, ecx
	cmp	BYTE PTR [r9+rdx], r10b
	sete	cl
	add	eax, ecx
	lea	rcx, 1[rdx]
	cmp	rcx, r8
	jnb	.L57
	xor	ecx, ecx
	cmp	BYTE PTR 1[r9+rdx], r10b
	sete	cl
	add	eax, ecx
	lea	rcx, 2[rdx]
	cmp	rcx, r8
	jnb	.L57
	xor	ecx, ecx
	cmp	BYTE PTR 2[r9+rdx], r10b
	sete	cl
	add	eax, ecx
	lea	rcx, 3[rdx]
	cmp	rcx, r8
	jnb	.L57
	xor	ecx, ecx
	cmp	BYTE PTR 3[r9+rdx], r10b
	sete	cl
	add	eax, ecx
	lea	rcx, 4[rdx]
	cmp	rcx, r8
	jnb	.L57
	xor	ecx, ecx
	cmp	BYTE PTR 4[r9+rdx], r10b
	sete	cl
	add	eax, ecx
	lea	rcx, 5[rdx]
	cmp	rcx, r8
	jnb	.L57
	xor	ecx, ecx
	cmp	BYTE PTR 5[r9+rdx], r10b
	sete	cl
	add	rdx, 6
	add	eax, ecx
	cmp	rdx, r8
	jnb	.L57
	cmp	BYTE PTR [r9+rdx], r10b
	mov	rbx, QWORD PTR -24[rbp]
	mov	rdi, QWORD PTR -8[rbp]
	sete	dl
	movzx	edx, dl
	add	eax, edx
	vzeroupper
	mov	rsi, QWORD PTR -16[rbp]
	leave
	ret
	.p2align 4
	.p2align 3
.L57:
	mov	rbx, QWORD PTR -24[rbp]
	mov	rdi, QWORD PTR -8[rbp]
.L34:
	vzeroupper
	mov	rsi, QWORD PTR -16[rbp]
	leave
	ret
	.p2align 4
	.p2align 3
.L43:
	xor	eax, eax
	vzeroupper
	ret
.L44:
	xor	esi, esi
	xor	eax, eax
	jmp	.L36
.L58:
	mov	QWORD PTR -24[rbp], rbx
	vmovd	xmm2, eax
	mov	rdx, rsi
	xor	r11d, r11d
	jmp	.L39
.L59:
	mov	QWORD PTR -8[rbp], rdi
	vmovd	xmm3, eax
	xor	ebx, ebx
	jmp	.L41
.L50:
	mov	rbx, QWORD PTR -24[rbp]
	jmp	.L34
	.p2align 4
	.globl	"k_blend_u8_h3_512u"
	.def	"k_blend_u8_h3_512u";	.scl	2;	.type	32;	.endef
"k_blend_u8_h3_512u":
	test	r9, r9
	je	.L85
	movzx	eax, r8b
	mov	r11d, 255
	mov	r8, r9
	mov	r10, rdx
	movzx	r9d, al
	vpbroadcastw	zmm2, eax
	vpbroadcastb	xmm19, eax
	mov	edx, 8388736
	sub	r11d, r9d
	lea	rax, -1[r8]
	vpbroadcastd	zmm20, edx
	vpbroadcastw	zmm3, r11d
	cmp	rax, 62
	jbe	.L67
	vmovdqa64	zmm21, ZMMWORD PTR .LC5[rip]
	vmovdqa64	zmm18, zmm2
	vmovdqa64	zmm17, zmm3
	mov	rdx, r8
	and	rdx, -64
	xor	eax, eax
	.p2align 4
	.p2align 3
.L63:
	vmovdqu8	zmm4, ZMMWORD PTR [rcx+rax]
	vmovdqu8	zmm0, ZMMWORD PTR [r10+rax]
	vpmovzxbw	zmm5, ymm4
	vpmovzxbw	zmm1, ymm0
	vextracti64x4	ymm4, zmm4, 0x1
	vextracti64x4	ymm0, zmm0, 0x1
	vpmovzxbw	zmm4, ymm4
	vpmullw	zmm1, zmm1, zmm18
	vpmullw	zmm5, zmm5, zmm17
	vpmovzxbw	zmm0, ymm0
	vpmullw	zmm4, zmm4, zmm17
	vpmullw	zmm0, zmm0, zmm18
	vpaddw	zmm1, zmm1, zmm5
	vpaddw	zmm1, zmm1, zmm20
	vpsrlw	zmm1, zmm1, 8
	vpaddw	zmm0, zmm0, zmm4
	vpaddw	zmm0, zmm0, zmm20
	vpsrlw	zmm0, zmm0, 8
	vpermt2b	zmm1, zmm21, zmm0
	vmovdqu8	ZMMWORD PTR [rcx+rax], zmm1
	add	rax, 64
	cmp	rdx, rax
	jne	.L63
	cmp	r8, rdx
	je	.L87
.L62:
	push	rbp
	mov	rax, r8
	sub	rax, rdx
	mov	rbp, rsp
	sub	rsp, 32
	mov	QWORD PTR -32[rbp], rbx
	lea	rbx, -1[rax]
	mov	QWORD PTR -24[rbp], rsi
	cmp	rbx, 30
	jbe	.L68
	vmovdqu	ymm0, YMMWORD PTR [r10+rdx]
	vmovdqu	ymm4, YMMWORD PTR [rcx+rdx]
	vpmovzxbw	ymm5, xmm19
	mov	rsi, rax
	and	rsi, -32
	vpmovzxbw	ymm1, xmm0
	vextracti32x4	xmm0, ymm0, 0x1
	vpmullw	ymm1, ymm1, ymm5
	vpmovzxbw	ymm5, xmm4
	vpmovzxbw	ymm0, xmm0
	vpmullw	ymm5, ymm5, ymm3
	vextracti32x4	xmm4, ymm4, 0x1
	vpmovzxbw	ymm4, xmm4
	vpaddw	ymm1, ymm1, ymm20
	vpmullw	ymm4, ymm4, ymm3
	vpaddw	ymm1, ymm1, ymm5
	vpmovzxbw	ymm5, xmm19
	vpmullw	ymm0, ymm0, ymm5
	vpsrlw	ymm1, ymm1, 8
	vpaddw	ymm0, ymm0, ymm20
	vpaddw	ymm0, ymm0, ymm4
	vmovdqa	ymm4, YMMWORD PTR .LC7[rip]
	vpsrlw	ymm0, ymm0, 8
	vpermt2b	ymm1, ymm4, ymm0
	vmovdqu	YMMWORD PTR [rcx+rdx], ymm1
	test	al, 31
	je	.L74
	mov	QWORD PTR -16[rbp], rdi
	mov	QWORD PTR -8[rbp], r12
	lea	rbx, [rdx+rsi]
.L64:
	sub	rax, rsi
	lea	rdi, -1[rax]
	cmp	rdi, 14
	jbe	.L69
	lea	r12, [rdx+rsi]
	vpmovzxbw	xmm16, xmm19
	vpsrldq	xmm19, xmm19, 8
	vpmovzxbw	xmm19, xmm19
	vmovdqu	xmm0, XMMWORD PTR [r10+r12]
	vmovdqu	xmm4, XMMWORD PTR [rcx+r12]
	mov	rdi, rax
	and	rdi, -16
	vpmovzxbw	xmm1, xmm0
	vpsrldq	xmm0, xmm0, 8
	vpmovzxbw	xmm0, xmm0
	vpmullw	xmm1, xmm1, xmm16
	vpmullw	xmm0, xmm0, xmm19
	vpmovzxbw	xmm16, xmm4
	vpsrldq	xmm4, xmm4, 8
	vpmovzxbw	xmm4, xmm4
	vpmullw	xmm16, xmm16, xmm3
	vpmullw	xmm4, xmm4, xmm3
	vpaddw	xmm0, xmm0, xmm20
	vpaddw	xmm1, xmm1, xmm20
	vpaddw	xmm1, xmm1, xmm16
	vpaddw	xmm0, xmm0, xmm4
	vmovdqa	xmm4, XMMWORD PTR .LC9[rip]
	vpsrlw	xmm1, xmm1, 8
	vpsrlw	xmm0, xmm0, 8
	vpermt2b	xmm1, xmm4, xmm0
	vmovdqu	XMMWORD PTR [rcx+r12], xmm1
	test	al, 15
	je	.L82
	add	rbx, rdi
.L65:
	sub	rax, rdi
	lea	r12, -1[rax]
	cmp	r12, 6
	jbe	.L66
	add	rdx, rsi
	add	rdx, rdi
	vmovq	xmm4, QWORD PTR [rcx+rdx]
	vmovq	xmm0, QWORD PTR [r10+rdx]
	vpmovzxbw	xmm5, xmm4
	vpmovzxbw	xmm1, xmm0
	vpsrlq	xmm0, xmm0, 32
	vpsrlq	xmm4, xmm4, 32
	vpmovzxbw	xmm0, xmm0
	vpmullw	xmm1, xmm1, xmm2
	vpmullw	xmm5, xmm5, xmm3
	vpaddw	xmm1, xmm1, xmm5
	vpmullw	xmm0, xmm0, xmm2
	vmovq	xmm5, QWORD PTR .LC10[rip]
	vmovq	xmm2, QWORD PTR .LC11[rip]
	vpmovzxbw	xmm4, xmm4
	vpmullw	xmm4, xmm4, xmm3
	vpaddw	xmm0, xmm0, xmm4
	vpaddw	xmm1, xmm1, xmm5
	vpaddw	xmm0, xmm0, xmm5
	vpsrlw	xmm1, xmm1, 8
	vpsrlw	xmm0, xmm0, 8
	vpand	xmm1, xmm2, xmm1
	vpand	xmm2, xmm2, xmm0
	vpackuswb	xmm1, xmm1, xmm2
	vpshufd	xmm1, xmm1, 8
	vmovq	QWORD PTR [rcx+rdx], xmm1
	mov	rdx, rax
	and	rdx, -8
	test	al, 7
	je	.L82
	add	rbx, rdx
.L66:
	movzx	eax, BYTE PTR [rcx+rbx]
	movzx	edx, BYTE PTR [r10+rbx]
	imul	eax, r11d
	imul	edx, r9d
	lea	eax, 128[rdx+rax]
	mov	BYTE PTR [rcx+rbx], ah
	lea	rax, 1[rbx]
	cmp	rax, r8
	jnb	.L82
	lea	rsi, [rcx+rax]
	movzx	edx, BYTE PTR 1[r10+rbx]
	movzx	eax, BYTE PTR [rsi]
	imul	edx, r9d
	imul	eax, r11d
	lea	eax, 128[rdx+rax]
	mov	BYTE PTR [rsi], ah
	lea	rax, 2[rbx]
	cmp	rax, r8
	jnb	.L82
	lea	rsi, [rcx+rax]
	movzx	edx, BYTE PTR 2[r10+rbx]
	movzx	eax, BYTE PTR [rsi]
	imul	edx, r9d
	imul	eax, r11d
	lea	eax, 128[rdx+rax]
	mov	BYTE PTR [rsi], ah
	lea	rax, 3[rbx]
	cmp	rax, r8
	jnb	.L82
	lea	rsi, [rcx+rax]
	movzx	edx, BYTE PTR 3[r10+rbx]
	movzx	eax, BYTE PTR [rsi]
	imul	edx, r9d
	imul	eax, r11d
	lea	eax, 128[rdx+rax]
	mov	BYTE PTR [rsi], ah
	lea	rax, 4[rbx]
	cmp	rax, r8
	jnb	.L82
	lea	rsi, [rcx+rax]
	movzx	eax, BYTE PTR 4[r10+rbx]
	movzx	edx, BYTE PTR [rsi]
	imul	eax, r9d
	imul	edx, r11d
	lea	eax, 128[rdx+rax]
	mov	BYTE PTR [rsi], ah
	lea	rax, 5[rbx]
	cmp	rax, r8
	jnb	.L82
	lea	rsi, [rcx+rax]
	movzx	eax, BYTE PTR 5[r10+rbx]
	add	rbx, 6
	movzx	edx, BYTE PTR [rsi]
	imul	eax, r9d
	imul	edx, r11d
	lea	eax, 128[rdx+rax]
	mov	BYTE PTR [rsi], ah
	cmp	rbx, r8
	jnb	.L82
	movzx	eax, BYTE PTR [rcx+rbx]
	movzx	edx, BYTE PTR [r10+rbx]
	imul	eax, r11d
	imul	edx, r9d
	lea	eax, 128[rdx+rax]
	mov	BYTE PTR [rcx+rbx], ah
	vzeroupper
	mov	rdi, QWORD PTR -16[rbp]
	mov	r12, QWORD PTR -8[rbp]
	mov	rbx, QWORD PTR -32[rbp]
	mov	rsi, QWORD PTR -24[rbp]
	leave
	ret
	.p2align 4
	.p2align 3
.L82:
	vzeroupper
	mov	rdi, QWORD PTR -16[rbp]
	mov	r12, QWORD PTR -8[rbp]
.L83:
	mov	rbx, QWORD PTR -32[rbp]
	mov	rsi, QWORD PTR -24[rbp]
	leave
	ret
.L67:
	xor	edx, edx
	jmp	.L62
.L68:
	mov	QWORD PTR -16[rbp], rdi
	mov	QWORD PTR -8[rbp], r12
	mov	rbx, rdx
	xor	esi, esi
	jmp	.L64
.L69:
	xor	edi, edi
	jmp	.L65
.L74:
	vzeroupper
	jmp	.L83
	.p2align 4
	.p2align 3
.L85:
	ret
.L87:
	vzeroupper
	ret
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
	.ident	"GCC: (MinGW-W64 x86_64-ucrt-posix-seh, built by Brecht Sanders, r3) 16.2.0"
