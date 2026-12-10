	.file	"kernels.c"
	.intel_syntax noprefix
	.text
	.p2align 4
	.globl	"k_saxpy_h3_256"
	.def	"k_saxpy_h3_256";	.scl	2;	.type	32;	.endef
"k_saxpy_h3_256":
	vbroadcastss	ymm2, xmm2
	test	r9, r9
	je	.L10
	lea	rax, -1[r9]
	cmp	rax, 6
	jbe	.L5
	mov	r10, r9
	shr	r10, 3
	mov	r8, r10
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
	lea	rax, 0[0+r10*8]
	cmp	r9, rax
	je	.L10
.L3:
	sub	r9, rax
	vpbroadcastq	zmm0, r9
	vpcmpuq	k1, zmm0, ZMMWORD PTR .LC0[rip], 6
	vmovups	ymm1{k1}{z}, YMMWORD PTR [rcx+rax*4]
	vmovups	ymm0{k1}{z}, YMMWORD PTR [rdx+rax*4]
	vfmadd132ps	ymm0{k1}{z}, ymm1, ymm2
	vmovups	YMMWORD PTR [rcx+rax*4]{k1}, ymm0
.L10:
	vzeroupper
	ret
.L5:
	xor	eax, eax
	jmp	.L3
	.p2align 4
	.globl	"k_sum_u32_h3_256"
	.def	"k_sum_u32_h3_256";	.scl	2;	.type	32;	.endef
"k_sum_u32_h3_256":
	test	rdx, rdx
	je	.L18
	lea	rax, -1[rdx]
	vpxor	xmm1, xmm1, xmm1
	cmp	rax, 6
	jbe	.L19
	mov	r9, rdx
	shr	r9, 3
	mov	r8, r9
	sal	r8, 5
	mov	rax, rcx
	add	r8, rcx
	.p2align 5
	.p2align 4
	.p2align 3
.L15:
	vmovdqu	ymm2, YMMWORD PTR [rax]
	add	rax, 32
	vpsrld	ymm0, ymm2, 3
	vpxord	ymm0, ymm0, ymm2
	vpaddd	ymm1, ymm1, ymm0
	cmp	r8, rax
	jne	.L15
	lea	rax, 0[0+r9*8]
	cmp	rdx, rax
	je	.L17
.L14:
	sub	rdx, rax
	vpbroadcastq	zmm0, rdx
	vpcmpuq	k1, zmm0, ZMMWORD PTR .LC0[rip], 6
	vmovdqu32	ymm2{k1}{z}, YMMWORD PTR [rcx+rax*4]
	vpsrld	ymm0, ymm2, 3
	vpxord	ymm0, ymm0, ymm2
	vpaddd	ymm1{k1}, ymm1, ymm0
.L17:
	vextracti32x4	xmm0, ymm1, 0x1
	vpaddd	xmm0, xmm0, xmm1
	vpshufd	xmm1, xmm0, 238
	vpaddd	xmm1, xmm1, xmm0
	vpshufd	xmm0, xmm1, 85
	vpaddd	xmm0, xmm0, xmm1
	vmovd	eax, xmm0
	vzeroupper
	ret
	.p2align 4
	.p2align 3
.L18:
	xor	eax, eax
	ret
.L19:
	xor	eax, eax
	jmp	.L14
	.p2align 4
	.globl	"k_count_u8_h3_256"
	.def	"k_count_u8_h3_256";	.scl	2;	.type	32;	.endef
"k_count_u8_h3_256":
	vpbroadcastb	ymm4, edx
	test	r8, r8
	je	.L28
	vpxord	xmm16, xmm16, xmm16
	lea	rax, -1[r8]
	vpxor	xmm3, xmm3, xmm3
	vpternlogd	ymm16, ymm16, ymm16, 0xFF
	cmp	rax, 30
	jbe	.L29
	mov	r9, r8
	and	r9, -32
	mov	rax, rcx
	lea	rdx, [rcx+r9]
	.p2align 4
	.p2align 3
.L25:
	vpcmpb	k1, ymm4, YMMWORD PTR [rax], 0
	add	rax, 32
	vpabsb	ymm0{k1}{z}, ymm16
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
	cmp	r8, r9
	je	.L27
.L24:
	sub	r8, r9
	xor	edx, edx
	xor	r10d, r10d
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
	vpabsb	ymm0{k2}{z}, ymm16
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
.L27:
	vextracti32x4	xmm0, ymm3, 0x1
	vpaddd	xmm0, xmm0, xmm3
	vpshufd	xmm1, xmm0, 238
	vpaddd	xmm1, xmm1, xmm0
	vpshufd	xmm0, xmm1, 85
	vpaddd	xmm0, xmm0, xmm1
	vmovd	eax, xmm0
	vzeroupper
	ret
	.p2align 4
	.p2align 3
.L28:
	xor	eax, eax
	vzeroupper
	ret
.L29:
	xor	r9d, r9d
	jmp	.L24
	.p2align 4
	.globl	"k_blend_u8_h3_256"
	.def	"k_blend_u8_h3_256";	.scl	2;	.type	32;	.endef
"k_blend_u8_h3_256":
	mov	r10, rdx
	vpbroadcastb	ymm16, r8d
	test	r9, r9
	je	.L41
	mov	eax, 8388736
	not	r8d
	vpbroadcastd	ymm18, eax
	movzx	r8d, r8b
	lea	rax, -1[r9]
	vpbroadcastw	ymm4, r8d
	cmp	rax, 30
	jbe	.L36
	vmovdqa64	ymm17, YMMWORD PTR .LC4[rip]
	vpmovzxbw	ymm19, xmm16
	vmovdqa64	ymm20, ymm16
	mov	r8, r9
	and	r8, -32
	xor	eax, eax
	vmovdqa32	ymm5, ymm18
	vmovdqa64	ymm16, ymm19
	.p2align 4
	.p2align 3
.L35:
	vmovdqu	ymm0, YMMWORD PTR [r10+rax]
	vmovdqu	ymm2, YMMWORD PTR [rcx+rax]
	vpmovzxbw	ymm1, xmm0
	vextracti32x4	xmm0, ymm0, 0x1
	vpmovzxbw	ymm3, xmm2
	vpmovzxbw	ymm0, xmm0
	vpmullw	ymm1, ymm1, ymm19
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
	vmovdqu	YMMWORD PTR [rcx+rax], ymm1
	add	rax, 32
	cmp	rax, r8
	jne	.L35
	cmp	r9, r8
	je	.L42
.L34:
	sub	r9, r8
	add	rcx, r8
	xor	edx, edx
	xor	r11d, r11d
	mov	rax, r9
	mov	r9d, 32
	vpmovzxbw	ymm1, xmm20
	vextracti32x4	xmm20, ymm20, 0x1
	cmp	r9, rax
	vpmovzxbw	ymm20, xmm20
	sbb	r11, rdx
	cmovc	rax, r9
	vpbroadcastb	ymm0, eax
	vpcmpub	k1, ymm0, YMMWORD PTR .LC2[rip], 6
	vmovdqu8	ymm0{k1}{z}, YMMWORD PTR [r10+r8]
	vpmovzxbw	ymm3, xmm0
	vpmullw	ymm3, ymm3, ymm1
	vextracti32x4	xmm1, ymm0, 0x1
	vmovdqu8	ymm0{k1}{z}, YMMWORD PTR [rcx]
	vpmovzxbw	ymm1, xmm1
	vpmullw	ymm1, ymm1, ymm20
	vpaddw	ymm3, ymm3, ymm18
	vpaddw	ymm18, ymm1, ymm18
	vpmovzxbw	ymm2, xmm0
	vextracti32x4	xmm0, ymm0, 0x1
	vpmovzxbw	ymm0, xmm0
	vpmullw	ymm2, ymm2, ymm4
	vpmullw	ymm0, ymm0, ymm4
	vpaddw	ymm2, ymm2, ymm3
	vpaddw	ymm0, ymm0, ymm18
	vpsrlw	ymm2, ymm2, 8
	vpsrlw	ymm0, ymm0, 8
	vpermi2b	ymm17, ymm2, ymm0
	vmovdqu8	YMMWORD PTR [rcx]{k1}, ymm17
.L42:
	vzeroupper
.L41:
	ret
.L36:
	vmovdqa64	ymm17, YMMWORD PTR .LC4[rip]
	xor	r8d, r8d
	vmovdqa64	ymm20, ymm16
	jmp	.L34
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
	.ident	"GCC: (MinGW-W64 x86_64-ucrt-posix-seh, built by Brecht Sanders, r3) 16.2.0"
