"""Small driver API adapter for running the compositing shaders on the RTX GPU."""
import ctypes as C,os
from pathlib import Path
import numpy as np
P=C.c_void_p
dir_handle=os.add_dll_directory(str(Path(os.environ['CUDA_PATH'])/'bin'))
cu=C.WinDLL('nvcuda.dll')
rt=C.WinDLL('nvrtc64_120_0.dll')
def check(code):
    if code:
        s=C.c_char_p()
        cu.cuGetErrorString(code,C.byref(s))
        raise RuntimeError(code,s.value)
check(cu.cuInit(0))
ctx=P()
check(cu.cuCtxCreate_v2(C.byref(ctx),0,0))
def compile_program(fn):
    code=Path(fn).read_bytes()
    prog=P()
    assert not rt.nvrtcCreateProgram(C.byref(prog),code,b'mv.cu',0,None,None)
    flags=(C.c_char_p*3)(b'--gpu-architecture=compute_89',b'--use_fast_math',b'--std=c++17')
    code=rt.nvrtcCompileProgram(prog,len(flags),flags)
    buf=C.c_size_t()
    rt.nvrtcGetProgramLogSize(prog,C.byref(buf))
    log=C.create_string_buffer(buf.value)
    rt.nvrtcGetProgramLog(prog,log)
    if code:raise RuntimeError(log.value.decode(errors='replace'))
    rt.nvrtcGetPTXSize(prog,C.byref(buf))
    ptx=C.create_string_buffer(buf.value)
    rt.nvrtcGetPTX(prog,ptx)
    rt.nvrtcDestroyProgram(C.byref(prog))
    mod=P()
    check(cu.cuModuleLoadData(C.byref(mod),ptx))
    return mod
class Buffer:
    def __init__(self,size):
        self.ptr=P()
        self.size=size
        check(cu.cuMemAlloc_v2(C.byref(self.ptr),C.c_size_t(size)))
    def put(self,a):
        a=np.ascontiguousarray(a)
        assert self.size>=a.nbytes
        check(cu.cuMemcpyHtoD_v2(self.ptr,P(a.ctypes.data),C.c_size_t(a.nbytes)))
        return self
    def get(self,a):
        assert self.size>=a.nbytes and a.flags['C_CONTIGUOUS']
        check(cu.cuMemcpyDtoH_v2(P(a.ctypes.data),self.ptr,C.c_size_t(a.nbytes)))
        return a
    def __del__(self):
        if self.ptr and cu:cu.cuMemFree_v2(self.ptr)
class Engine:
    def __init__(self,file):
        self.mod=compile_program(file)
        self.fn={}
    def run(self,name,*args,grid=(120,68),block=(16,16)):
        if name not in self.fn:
            h=P()
            check(cu.cuModuleGetFunction(C.byref(h),self.mod,name.encode()))
            self.fn[name]=h
        vals=[a.ptr if type(a) is Buffer else a if isinstance(a,P) else C.c_int(a) if type(a) is int else C.c_float(a) for a in args]
        argv=(P*len(vals))(*[C.addressof(a) for a in vals])
        check(cu.cuLaunchKernel(self.fn[name],grid[0],grid[1],1,block[0],block[1],1,0,None,argv,None))

