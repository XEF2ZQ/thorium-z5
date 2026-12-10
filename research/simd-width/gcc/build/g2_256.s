	.file	"kernels.c"
	.intel_syntax noprefix
	.text
	.p2align 4
	.globl	k_saxpy_g2_256
	.def	k_saxpy_g2_256;	.scl	2;	.type	32;	.endef
k_saxpy_g2_256:
	test	r9, r9
	je	.L17
	lea	rax, -1[r9]
	cmp	rax, 6
	jbe	.L7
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
	je	.L16
	mov	rax, r9
	and	rax, -8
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
	.p2align 4
	.p2align 3
.L16:
	vzeroupper
.L17:
	ret
.L7:
	xor	eax, eax
	jmp	.L6
	.p2align 4
	.globl	k_sum_u32_g2_256
	.def	k_sum_u32_g2_256;	.scl	2;	.type	32;	.endef
k_sum_u32_g2_256:
	test	rdx, rdx
	je	.L26
	lea	rax, -1[rdx]
	cmp	rax, 6
	jbe	.L27
	mov	r8, rdx
	shr	r8, 3
	vpxor	xmm2, xmm2, xmm2
	sal	r8, 5
	mov	rax, rcx
	add	r8, rcx
	.p2align 5
	.p2align 4
	.p2align 3
.L22:
	vmovdqu	ymm1, YMMWORD PTR [rax]
	add	rax, 32
	vpsrld	ymm0, ymm1, 3
	vpxord	ymm0, ymm0, ymm1
	vpaddd	ymm2, ymm2, ymm0
	cmp	r8, rax
	jne	.L22
	vextracti32x4	xmm0, ymm2, 0x1
	vpaddd	xmm0, xmm0, xmm2
	vpsrldq	xmm1, xmm0, 8
	vpaddd	xmm0, xmm0, xmm1
	vpsrldq	xmm1, xmm0, 4
	vpaddd	xmm0, xmm0, xmm1
	vmovd	r9d, xmm0
	test	dl, 7
	je	.L33
	mov	rax, rdx
	and	rax, -8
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
	mov	eax, r9d
	ret
	.p2align 4
	.p2align 3
.L26:
	xor	r9d, r9d
	mov	eax, r9d
	ret
	.p2align 4
	.p2align 3
.L33:
	mov	eax, r9d
	vzeroupper
	ret
.L27:
	xor	eax, eax
	xor	r9d, r9d
	jmp	.L25
	.p2align 4
	.globl	k_count_u8_g2_256
	.def	k_count_u8_g2_256;	.scl	2;	.type	32;	.endef
k_count_u8_g2_256:
	mov	r10d, edx
	test	r8, r8
	je	.L41
	lea	rax, -1[r8]
	cmp	rax, 30
	jbe	.L42
	mov	rax, r8
	and	rax, -32
	vpbroadcastb	ymm5, edx
	vpxor	xmm3, xmm3, xmm3
	mov	rdx, rcx
	lea	r9, [rax+rcx]
	vpcmpeqd	ymm4, ymm4, ymm4
	.p2align 4
	.p2align 3
.L37:
	vpcmpb	k1, ymm5, YMMWORD PTR [rdx], 0
	add	rdx, 32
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
	cmp	rdx, r9
	jne	.L37
	vextracti32x4	xmm0, ymm3, 0x1
	vpaddd	xmm0, xmm0, xmm3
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
	.globl	k_blend_u8_g2_256
	.def	k_blend_u8_g2_256;	.scl	2;	.type	32;	.endef
k_blend_u8_g2_256:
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
	cmp	rax, 30
	jbe	.L55
	vmovdqu8	ymm18, YMMWORD PTR .LC2[rip]
	vpbroadcastb	xmm17, r8d
	mov	r8d, 8388736
	mov	rax, r9
	and	rax, -32
	vpmovzxbw	ymm17, xmm17
	xor	edx, edx
	vpbroadcastw	ymm5, r11d
	vpbroadcastd	ymm4, r8d
	vmovdqa64	ymm16, ymm17
	.p2align 4
	.p2align 3
.L50:
	vmovdqu8	ymm0, YMMWORD PTR [r10+rdx]
	vmovdqu8	ymm2, YMMWORD PTR [rcx+rdx]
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
	vmovdqu8	YMMWORD PTR [rcx+rdx], ymm1
	add	rdx, 32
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
	.ident	"GCC: (Rev13, Built by MSYS2 project) 15.2.0"
