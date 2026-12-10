	.file	"kernels.c"
	.intel_syntax noprefix
	.text
	.p2align 4
	.globl	"k_saxpy_h2_512"
	.def	"k_saxpy_h2_512";	.scl	2;	.type	32;	.endef
"k_saxpy_h2_512":
	test	r9, r9
	je	.L13
	lea	rax, -1[r9]
	cmp	rax, 14
	jbe	.L6
	mov	rax, r9
	shr	rax, 4
	vbroadcastss	zmm1, xmm2
	mov	r10, rax
	sal	r10, 6
	xor	r8d, r8d
	.p2align 5
	.p2align 4
	.p2align 3
.L4:
	vmovups	zmm0, ZMMWORD PTR [rdx+r8]
	vfmadd213ps	zmm0, zmm1, ZMMWORD PTR [rcx+r8]
	vmovups	ZMMWORD PTR [rcx+r8], zmm0
	add	r8, 64
	cmp	r8, r10
	jne	.L4
	sal	rax, 4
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
.L6:
	xor	eax, eax
	jmp	.L5
.L15:
	vzeroupper
	ret
	.p2align 4
	.globl	"k_sum_u32_h2_512"
	.def	"k_sum_u32_h2_512";	.scl	2;	.type	32;	.endef
"k_sum_u32_h2_512":
	test	rdx, rdx
	je	.L21
	lea	rax, -1[rdx]
	cmp	rax, 14
	jbe	.L22
	mov	rax, rdx
	shr	rax, 4
	vpxor	xmm2, xmm2, xmm2
	mov	r9, rax
	sal	r9, 6
	mov	r8, rcx
	add	r9, rcx
	.p2align 6
	.p2align 4
	.p2align 3
.L19:
	vmovdqu32	zmm1, ZMMWORD PTR [r8]
	add	r8, 64
	vpsrld	zmm0, zmm1, 3
	vpxord	zmm0, zmm0, zmm1
	vpaddd	zmm2, zmm2, zmm0
	cmp	r9, r8
	jne	.L19
	vextracti32x8	ymm0, zmm2, 0x1
	vpaddd	ymm0, ymm0, ymm2
	vextracti32x4	xmm1, ymm0, 0x1
	vpaddd	xmm0, xmm1, xmm0
	vpshufd	xmm1, xmm0, 238
	vpaddd	xmm1, xmm1, xmm0
	vpshufd	xmm0, xmm1, 85
	sal	rax, 4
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
.L16:
	mov	eax, r10d
	ret
	.p2align 4
	.p2align 3
.L21:
	xor	r10d, r10d
	mov	eax, r10d
	ret
.L22:
	xor	eax, eax
	xor	r10d, r10d
	jmp	.L20
.L26:
	vzeroupper
	jmp	.L16
	.p2align 4
	.globl	"k_count_u8_h2_512"
	.def	"k_count_u8_h2_512";	.scl	2;	.type	32;	.endef
"k_count_u8_h2_512":
	test	r8, r8
	je	.L32
	lea	rax, -1[r8]
	cmp	rax, 62
	jbe	.L33
	mov	rax, r8
	and	rax, -64
	vpxor	xmm4, xmm4, xmm4
	vpbroadcastb	zmm5, edx
	mov	r9, rcx
	lea	r10, [rax+rcx]
	vpxor	xmm3, xmm3, xmm3
	vpternlogd	zmm4, zmm4, zmm4, 0xFF
	.p2align 4
	.p2align 3
.L30:
	vpcmpb	k1, zmm5, ZMMWORD PTR [r9], 0
	add	r9, 64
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
	cmp	r10, r9
	jne	.L30
	vextracti32x8	ymm0, zmm3, 0x1
	vpaddd	ymm0, ymm0, ymm3
	vextracti32x4	xmm1, ymm0, 0x1
	vpaddd	xmm0, xmm1, xmm0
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
	.globl	"k_blend_u8_h2_512"
	.def	"k_blend_u8_h2_512";	.scl	2;	.type	32;	.endef
"k_blend_u8_h2_512":
	test	r9, r9
	je	.L52
	push	rbp
	mov	r11d, 255
	lea	rax, -1[r9]
	mov	r10, rdx
	mov	rbp, rsp
	push	rbx
	movzx	ebx, r8b
	sub	r11d, ebx
	cmp	rax, 62
	jbe	.L43
	vmovdqa64	zmm17, ZMMWORD PTR .LC2[rip]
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
.L41:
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
	jne	.L41
	cmp	r9, rax
	je	.L55
	vzeroupper
	.p2align 6
	.p2align 4
	.p2align 3
.L42:
	movzx	r8d, BYTE PTR [rcx+rax]
	movzx	edx, BYTE PTR [r10+rax]
	imul	r8d, r11d
	imul	edx, ebx
	lea	edx, 128[r8+rdx]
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
	.ident	"GCC: (MinGW-W64 x86_64-ucrt-posix-seh, built by Brecht Sanders, r3) 16.2.0"
