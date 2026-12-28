// Binned-SAH BVH builder, multi-threaded, called from Python through ctypes.
//   build_static: city triangles          -> 3 vec4 per triangle
//   build_rich  : characters, props, debris -> 12 vec4 per triangle (two shutter positions, normals, local coordinates)
#include <vector>
#include <algorithm>
#include <cstring>
#include <cmath>
#include <atomic>
#include <omp.h>
struct V { float x, y, z; };
struct Box { float lo[3], hi[3];
    void clear(){ for(int i=0;i<3;i++){ lo[i]=1e30f; hi[i]=-1e30f; } }
    void add(const float*p){ for(int i=0;i<3;i++){ lo[i]=std::min(lo[i],p[i]); hi[i]=std::max(hi[i],p[i]); } }
    void add(const Box&b){ for(int i=0;i<3;i++){ lo[i]=std::min(lo[i],b.lo[i]); hi[i]=std::max(hi[i],b.hi[i]); } }
    float area()const{ float a=hi[0]-lo[0],b=hi[1]-lo[1],c=hi[2]-lo[2]; return a<0?0:a*b+b*c+c*a; } };
// two children per node: 4 vec4 = (lo0,child0)(hi0,child1)(lo1,count0)(hi1,count1); count>0 marks a leaf
struct Node { float lo0[3]; int c0; float hi0[3]; int c1; float lo1[3]; int n0; float hi1[3]; int n1; };
struct Ref { Box b; float c[3]; int id; };
static const int BINS = 16, LEAF = 4;
struct Builder {
    std::vector<Ref> r; Node* out; std::atomic<int> used;
    // splits [a,b) and returns the middle, or -1 for a leaf
    int split(int a, int b, const Box& box) {
        int n = b - a; if (n <= 2) return -1;
        Box cb; cb.clear(); for (int i = a; i < b; i++) cb.add(r[i].c);
        float best = 1e30f; int ax = -1, bi = 0;
        for (int k = 0; k < 3; k++) {
            float w = cb.hi[k] - cb.lo[k]; if (w < 1e-9f) continue;
            Box bb[BINS]; int cnt[BINS] = {0}; for (auto& q : bb) q.clear(); float s = BINS / w;
            for (int i = a; i < b; i++) { int j = std::min(BINS - 1, int((r[i].c[k] - cb.lo[k]) * s)); bb[j].add(r[i].b); cnt[j]++; }
            float ra[BINS]; int rn[BINS]; Box q; q.clear(); int m = 0;
            for (int j = BINS - 1; j > 0; j--) { q.add(bb[j]); m += cnt[j]; ra[j] = q.area(); rn[j] = m; }
            q.clear(); m = 0;
            for (int j = 0; j < BINS - 1; j++) { q.add(bb[j]); m += cnt[j]; if (!m || !rn[j+1]) continue; float c = q.area() * m + ra[j+1] * rn[j+1]; if (c < best) { best = c; ax = k; bi = j; } }
        }
        if (ax < 0) return n <= LEAF ? -1 : (a + b) / 2;
        if (n <= LEAF && best >= box.area() * (n - .8f)) return -1;
        float w = cb.hi[ax] - cb.lo[ax], s = BINS / w, l = cb.lo[ax];
        auto it = std::partition(r.begin() + a, r.begin() + b, [&](const Ref& q) { return std::min(BINS - 1, int((q.c[ax] - l) * s)) <= bi; });
        int m = int(it - r.begin()); return (m == a || m == b) ? (a + b) / 2 : m;
    }
    Box bounds(int a, int b) { Box q; q.clear(); for (int i = a; i < b; i++) q.add(r[i].b); return q; }
    void node(int id, int a, int m, int b) {
        Box L = bounds(a, m), R = bounds(m, b); Node& N = out[id];
        memcpy(N.lo0, L.lo, 12); memcpy(N.hi0, L.hi, 12); memcpy(N.lo1, R.lo, 12); memcpy(N.hi1, R.hi, 12);
        auto child = [&](int a, int b, const Box& q, int& c, int& n) {
            int m = split(a, b, q); if (m < 0) { c = a; n = b - a; return; }
            c = used++; n = 0; int id = c;
            if (b - a > 3000) {
                #pragma omp task firstprivate(id, a, m, b)
                node(id, a, m, b);
            } else node(id, a, m, b);
        };
        child(a, m, L, N.c0, N.n0); child(m, b, R, N.c1, N.n1);
    }
    int run(int n, Node* o) {
        out = o; used = 1; if (n < 2) { memset(o, 0, sizeof(Node)); for(int k=0;k<3;k++){o->lo0[k]=o->lo1[k]=1e20f;o->hi0[k]=o->hi1[k]=1e20f;} if(n==1){Box q=r[0].b;memcpy(o->lo0,q.lo,12);memcpy(o->hi0,q.hi,12);} o->n0 = 1; o->n1 = 1; return 1; }
        Box q = bounds(0, n); int m = split(0, n, q); if (m < 0) m = n / 2;
        #pragma omp parallel num_threads(10)
        #pragma omp single
        node(0, 0, m, n);
        return used;
    }
};
extern "C" {
__declspec(dllexport) int build_static(int n, const float* P, const float* M, const float* S, float* nodes, float* tris) {
    Builder B; B.r.resize(n);
    #pragma omp parallel for
    for (int i = 0; i < n; i++) { Ref& q = B.r[i]; q.id = i; q.b.clear(); for (int k = 0; k < 3; k++) q.b.add(P + i * 9 + k * 3); for (int k = 0; k < 3; k++) q.c[k] = .5f * (q.b.lo[k] + q.b.hi[k]); }
    int c = B.run(n, (Node*)nodes);
    #pragma omp parallel for
    for (int i = 0; i < n; i++) { int j = B.r[i].id; const float* p = P + j * 9; float* t = tris + i * 12;
        for (int k = 0; k < 3; k++) { t[k] = p[k]; t[4 + k] = p[3 + k] - p[k]; t[8 + k] = p[6 + k] - p[k]; } t[3] = M[j]; t[7] = S[j]; t[11] = 0; }
    return c;
}
// V: n*3 vertices of 12 floats: p0 p1 normal local
__declspec(dllexport) int build_rich(int n, const float* V, const float* M, float* nodes, float* tris) {
    Builder B; B.r.resize(n);
    #pragma omp parallel for
    for (int i = 0; i < n; i++) { Ref& q = B.r[i]; q.id = i; q.b.clear(); const float* v = V + i * 36; for (int k = 0; k < 3; k++) { q.b.add(v + k * 12); q.b.add(v + k * 12 + 3); } for (int k = 0; k < 3; k++) q.c[k] = .5f * (q.b.lo[k] + q.b.hi[k]); }
    int c = B.run(n, (Node*)nodes);
    #pragma omp parallel for
    for (int i = 0; i < n; i++) { int j = B.r[i].id; const float* v = V + j * 36; float* t = tris + i * 48; const float *a = v, *b = v + 12, *d = v + 24;
        for (int k = 0; k < 3; k++) { t[k] = a[k]; t[4+k] = b[k]-a[k]; t[8+k] = d[k]-a[k];
            float da = a[3+k]-a[k], db = b[3+k]-b[k], dc = d[3+k]-d[k]; t[12+k] = da; t[16+k] = db-da; t[20+k] = dc-da;
            t[24+k] = a[6+k]; t[28+k] = b[6+k]; t[32+k] = d[6+k]; t[36+k] = a[9+k]; t[40+k] = b[9+k]; t[44+k] = d[9+k]; }
        t[3] = M[j]; for (int k = 7; k < 48; k += 4) t[k] = 0; }
    return c;
}
}
