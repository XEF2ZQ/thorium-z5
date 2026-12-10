#include <stdio.h>
#include <stddef.h>
void k_saxpy_w512(float *restrict, const float *restrict, float, size_t);
void k_saxpy_w256(float *restrict, const float *restrict, float, size_t);
int main(void){ static float a[300],b[300],c[300]; int bad=0;
 for(size_t n=0;n<=200;n++){ for(int i=0;i<300;i++){a[i]=c[i]=(float)i*0.25f; b[i]=(float)(i%7);} 
  k_saxpy_w512(a,b,1.5f,n); k_saxpy_w256(c,b,1.5f,n); for(int i=0;i<300;i++) if(a[i]!=c[i]) bad++; }
 printf("mismatches=%d\n",bad); return bad!=0; }
