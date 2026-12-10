	.file	"kernels.c"
	.intel_syntax noprefix
	.text
	.p2align 4
	.globl	"k_saxpy_h2_256"
	.def	"k_saxpy_h2_256";	.scl	2;	.type	32;	.endef
"k_saxpy_h2_256":
	test	r9, r9
	je	.L13
	lea	rax, -1[r9]
	cmp	rax, 6
	jbe	.L6
	mov	r8, r9
	shr	r8, 3
	vbroadcastss	ymm1, xmm2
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
	je	.L15
	vzeroupper
	.p2align 5
	.p2align 4
	.p2align 3
.L5:
	vmovss	xmm0, DWORD PTR [rdx+rax*4]
	vfmadd213ss	xmm0, xmm2, DWORD PTR [rcx+rax*4]
	vmovss	DWORD PTR [rcx+rax*4], xmm0
	inc	rax
	cmp	rax, r9
	jb	.L5
.L13:
	ret
	.p2align 4
	.p2align 3
.L15:
	vzeroupper
	ret
.L6:
	xor	eax, eax
	jmp	.L5
	.p2align 4
	.globl	"k_sum_u32_h2_256"
	.def	"k_sum_u32_h2_256";	.scl	2;	.type	32;	.endef
"k_sum_u32_h2_256":
	test	rdx, rdx
	je	.L21
	lea	rax, -1[rdx]
	cmp	rax, 6
	jbe	.L22
	mov	r8, rdx
	shr	r8, 3
	vpxor	xmm2, xmm2, xmm2
	mov	r9, r8
	sal	r9, 5
	mov	rax, rcx
	add	r9, rcx
	.p2align 5
	.p2align 4
	.p2align 3
.L19:
	vmovdqu	ymm1, YMMWORD PTR [rax]
	add	rax, 32
	vpsrld	ymm0, ymm1, 3
	vpxord	ymm0, ymm0, ymm1
	vpaddd	ymm2, ymm2, ymm0
	cmp	r9, rax
	jne	.L19
	vextracti32x4	xmm0, ymm2, 0x1
	lea	rax, 0[0+r8*8]
	vpaddd	xmm0, xmm0, xmm2
	vpshufd	xmm1, xmm0, 238
	vpaddd	xmm1, xmm1, xmm0
	vpshufd	xmm0, xmm1, 85
	vpaddd	xmm0, xmm0, xmm1
	vmovd	r10d, xmm0
	cmp	rdx, rax
	je	.L26
	vzeroupper
	.p2align 5
	.p2align 4
	.p2align 3
.L20:
	mov	r9d, DWORD PTR [rcx+rax*4]
	inc	rax
	mov	r8d, r9d
	shr	r8d, 3
	xor	r8d, r9d
	add	r10d, r8d
	cmp	rax, rdx
	jb	.L20
	mov	eax, r10d
	ret
	.p2align 4
	.p2align 3
.L21:
	xor	r10d, r10d
	mov	eax, r10d
	ret
	.p2align 4
	.p2align 3
.L26:
	mov	eax, r10d
	vzeroupper
	ret
.L22:
	xor	eax, eax
	xor	r10d, r10d
	jmp	.L20
	.p2align 4
	.globl	"k_count_u8_h2_256"
	.def	"k_count_u8_h2_256";	.scl	2;	.type	32;	.endef
"k_count_u8_h2_256":
	test	r8, r8
	je	.L32
	lea	rax, -1[r8]
	cmp	rax, 30
	jbe	.L33
	mov	rax, r8
	and	rax, -32
	vpbroadcastb	ymm5, edx
	mov	r9, rcx
	lea	r10, [rax+rcx]
	vpxor	xmm3, xmm3, xmm3
	vpcmpeqd	ymm4, ymm4, ymm4
	.p2align 4
	.p2align 3
.L30:
	vpcmpb	k1, ymm5, YMMWORD PTR [r9], 0
	add	r9, 32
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
	cmp	r9, r10
	jne	.L30
	vextracti32x4	xmm0, ymm3, 0x1
	vpaddd	xmm0, xmm0, xmm3
	vpshufd	xmm1, xmm0, 238
	vpaddd	xmm1, xmm1, xmm0
	vpshufd	xmm0, xmm1, 85
	vpaddd	xmm0, xmm0, xmm1
	vmovd	r9d, xmm0
	cmp	rax, r8
	je	.L37
	vzeroupper
	.p2align 5
	.p2align 4
	.p2align 3
.L31:
	xor	r10d, r10d
	cmp	BYTE PTR [rcx+rax], dl
	sete	r10b
	inc	rax
	add	r9d, r10d
	cmp	rax, r8
	jb	.L31
.L27:
	mov	eax, r9d
	ret
	.p2align 4
	.p2align 3
.L32:
	xor	r9d, r9d
	mov	eax, r9d
	ret
.L33:
	xor	eax, eax
	xor	r9d, r9d
	jmp	.L31
.L37:
	vzeroupper
	jmp	.L27
	.p2align 4
	.globl	"k_blend_u8_h2_256"
	.def	"k_blend_u8_h2_256";	.scl	2;	.type	32;	.endef
"k_blend_u8_h2_256":
	test	r9, r9
	je	.L52
	push	rbp
	vpbroadcastb	xmm16, r8d
	lea	rax, -1[r9]
	movzx	r8d, r8b
	mov	rbp, rsp
	push	rbx
	mov	ebx, 255
	mov	r11, rdx
	sub	ebx, r8d
	cmp	rax, 30
	jbe	.L43
	vmovdqa64	ymm18, YMMWORD PTR .LC2[rip]
	vpmovzxbw	ymm17, xmm16
	mov	r10d, 8388736
	mov	rax, r9
	and	rax, -32
	vpbroadcastw	ymm5, ebx
	xor	edx, edx
	vpbroadcastd	ymm4, r10d
	vmovdqa64	ymm16, ymm17
	.p2align 4
	.p2align 3
.L41:
	vmovdqu	ymm0, YMMWORD PTR [r11+rdx]
	vmovdqu	ymm2, YMMWORD PTR [rcx+rdx]
	vpmovzxbw	ymm1, xmm0
	vextracti32x4	xmm0, ymm0, 0x1
	vpmovzxbw	ymm3, xmm2
	vpmovzxbw	ymm0, xmm0
	vpmullw	ymm1, ymm1, ymm17
	vextracti32x4	xmm2, ymm2, 0x1
	vpmullw	ymm0, ymm0, ymm16
	vpmullw	ymm3, ymm3, ymm5
	vpmovzxbw	ymm2, xmm2
	vpmullw	ymm2, ymm2, ymm5
	vpaddw	ymm1, ymm1, ymm4
	vpaddw	ymm0, ymm0, ymm4
	vpaddw	ymm1, ymm1, ymm3
	vpsrlw	ymm1, ymm1, 8
	vpaddw	ymm0, ymm0, ymm2
	vpsrlw	ymm0, ymm0, 8
	vpermt2b	ymm1, ymm18, ymm0
	vmovdqu	YMMWORD PTR [rcx+rdx], ymm1
	add	rdx, 32
	cmp	rax, rdx
	jne	.L41
	cmp	r9, rax
	je	.L55
	vzeroupper
	.p2align 6
	.p2align 4
	.p2align 3
.L42:
	movzx	r10d, BYTE PTR [rcx+rax]
	movzx	edx, BYTE PTR [r11+rax]
	imul	r10d, ebx
	imul	edx, r8d
	lea	edx, 128[r10+rdx]
	mov	BYTE PTR [rcx+rax], dh
	inc	rax
	cmp	rax, r9
	jb	.L42
.L50:
	mov	rbx, QWORD PTR -8[rbp]
	leave
	ret
	.p2align 4
	.p2align 3
.L52:
	ret
.L43:
	xor	eax, eax
	jmp	.L42
.L55:
	vzeroupper
	jmp	.L50
	.section .rdata,"dr"
	.align 32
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
	.ident	"GCC: (MinGW-W64 x86_64-ucrt-posix-seh, built by Brecht Sanders, r3) 16.2.0"
