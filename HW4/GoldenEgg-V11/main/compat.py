"""Make the shaders behave the same on every GPU driver.

Imported before anything creates a GL object. It does three things:
 * uniforms and attributes that a driver optimised away are ignored instead of raising;
 * pow() with a negative base is undefined in GLSL (NVIDIA returns NaN, Mesa does not),
   so squares are written as products and every other power clamps its base at zero;
 * no fragment shader may write NaN: one bad pixel spreads through the mipmaps as a black blot.
"""
import re
import moderngl as gl

_va = gl.Context.vertex_array
def _vertex_array(self, *a, **k):
    k.setdefault('skip_errors', True)
    return _va(self, *a, **k)
gl.Context.vertex_array = _vertex_array


class _Nil:
    value = None
    def write(self, *_): pass


_get, _set = gl.Program.__getitem__, gl.Program.__setitem__
def _getitem(self, k):
    m = self.get(k, None)
    return m if m is not None else _Nil()
def _setitem(self, k, v):
    if self.get(k, None) is not None: _set(self, k, v)
gl.Program.__getitem__, gl.Program.__setitem__ = _getitem, _setitem


HELPERS = ''.join(
    '%(t)s sq_(%(t)s x){return x*x;}\n'
    '%(t)s pw_(%(t)s x,%(t)s y){return pow(max(x,%(t)s(0.)),y);}\n' % dict(t=t) for t in ('float', 'vec2', 'vec3', 'vec4'))


def _split_pow(src):
    """Rewrite every pow(a,b) call, innermost ones included."""
    out, i = [], 0
    for m in re.finditer(r'(?<![A-Za-z0-9_])pow\(', src):
        if m.start() < i: continue                       # inside a call already handled
        depth, j, comma = 1, m.end(), None
        while depth:
            c = src[j]
            if c == '(': depth += 1
            elif c == ')': depth -= 1
            elif c == ',' and depth == 1: comma = j
            j += 1
        a, b = _split_pow(src[m.end():comma]), _split_pow(src[comma + 1:j - 1])
        out.append(src[i:m.start()])
        out.append('sq_(%s)' % a if b.strip() in ('2.', '2.0') else 'pw_(%s,%s)' % (a, b))
        i = j
    out.append(src[i:])
    return ''.join(out)


def fix(src, fragment=False):
    if src is None: return None
    src = _split_pow(src)
    head, _, body = src.lstrip().partition('\n')         # the #version line must stay first
    while body.startswith('#extension'):                 # and so must any extension line right after it
        line, _, body = body.partition('\n')
        head += '\n' + line
    if fragment:
        outs = re.findall(r'(?:^|;)\s*(?:layout\s*\([^)]*\)\s*)?out\s+(float|vec[234])\s+([A-Za-z0-9_,\s]+?)\s*;', body, re.M)
        names = [(t, n.strip()) for t, group in outs for n in group.split(',')]
        if names:
            body, count = re.subn(r'void\s+main\s*\(\s*(?:void)?\s*\)', 'void shade_()', body)
            if count == 1:
                checks = ''.join(
                    'if(isnan(%s)||isinf(%s))%s=0.;' % (n, n, n) if t == 'float' else
                    '%s=mix(%s,%s(0.),bvec%s(ivec%s(isnan(%s))|ivec%s(isinf(%s))));' % ((n, n, t, t[3], t[3], n, t[3], n))
                    for t, n in names)
                body += '\nvoid main(){shade_();%s}\n' % checks
            else:
                body = src.lstrip().partition('\n')[2][len(head.partition('\n')[2]):].lstrip('\r\n')
    return head + '\n' + HELPERS + body


_program = gl.Context.program
def _patched_program(self, **k):
    for key in ('vertex_shader', 'geometry_shader', 'fragment_shader'):
        if k.get(key): k[key] = fix(k[key], key == 'fragment_shader')
    return _program(self, **k)
gl.Context.program = _patched_program
