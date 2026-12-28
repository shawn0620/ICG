in vec4 a0; in vec4 a1; in vec4 r0; in vec4 r1; in vec4 inf;          // position+size at both shutter times, rotation quaternions, (shape, seed, flatness, stretch)
out vec4 vA0; out vec4 vA1; out vec4 vR0; out vec4 vR1; out vec4 vI; void main(){vA0=a0;vA1=a1;vR0=r0;vR1=r1;vI=inf;}
