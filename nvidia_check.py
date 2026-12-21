"""Manual, local, no-install feasibility check for Windows. Independent of GHOST.
Uses only Python's standard library and the system NVIDIA driver.
No downloads, compilation, context creation, benchmarks, telemetry or file writes.
"""
import ctypes as ct
import json
import sys

class DriverError(Exception):
    pass

def inspect_driver(lib):
    i=ct.c_int
    u=ct.c_uint
    ip=ct.POINTER(i)
    def call(name,types,*args):
        fn=getattr(lib,name)
        fn.argtypes=types
        fn.restype=i
        status=fn(*args)
        if status!=0:raise DriverError(name,status)
    count,version=i(),i()
    call('cuInit',[u],0)
    call('cuDriverGetVersion',[ip],ct.byref(version))
    call('cuDeviceGetCount',[ip],ct.byref(count))
    if count.value<0 or count.value>128:raise DriverError('device_count',-1)
    cards=[]
    for ordinal in range(count.value):
        device=i()
        call('cuDeviceGet',[ip,i],ct.byref(device),ordinal)
        name=ct.create_string_buffer(256)
        call('cuDeviceGetName',[ct.POINTER(ct.c_char),i,i],name,len(name),device.value)
        total=ct.c_size_t()
        call('cuDeviceTotalMem_v2',[ct.POINTER(ct.c_size_t),i],ct.byref(total),device.value)
        capability=[]
        for attr in (75,76): # CU_DEVICE_ATTRIBUTE_COMPUTE_CAPABILITY_MAJOR and MINOR
            part=i()
            call('cuDeviceGetAttribute',[ip,i,i],ct.byref(part),attr,device.value)
            capability.append(part.value)
        cards.append(dict(model=name.value.decode('utf-8','replace'),vram_bytes=total.value,
                          compute_capability=capability))
    return dict(status='inventory_only' if cards else 'no_device',devices=cards,
                driver_api_version=version.value)

def check(platform=sys.platform,architecture=ct.sizeof(ct.c_void_p),loader=None):
    if platform!='win32' or architecture!=8:return dict(status='requires_windows_x64')
    try:
        open_library=loader if loader is not None else ct.WinDLL
        # LOAD_LIBRARY_SEARCH_SYSTEM32 only. Never search the user's working folder.
        return inspect_driver(open_library('nvcuda.dll',winmode=0x00000800))
    except (OSError,AttributeError):
        return dict(status='driver_api_unavailable')
    except DriverError as exc:
        return dict(status='driver_error',operation=exc.args[0],code=exc.args[1])
if __name__=='__main__':
    print(json.dumps(check(),allow_nan=False))
