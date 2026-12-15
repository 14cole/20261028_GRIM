/* File-backed storage for one NumPy-owned complex128 array.
 * The original NumPy allocator is restored before returning to Python.
 * Only the array owns its view. No array flags are modified.
 */
#define PY_SSIZE_T_CLEAN
#define WIN32_LEAN_AND_MEAN
#define NPY_NO_DEPRECATED_API NPY_1_22_API_VERSION
#define NPY_TARGET_VERSION NPY_1_22_API_VERSION
#include <Python.h>
#include <windows.h>
#include <numpy/arrayobject.h>
#include <stdint.h>
#include <string.h>

typedef struct {
    PyDataMem_Handler policy;
    HANDLE file;
    size_t bytes;
    void *view;
    DWORD error;
} Storage;

static volatile LONG live_views;

static void *map_array(void *context, size_t bytes) {
    Storage *s = (Storage *)context;
    if (s->view || s->file == INVALID_HANDLE_VALUE || bytes != s->bytes) {
        return NULL;
    }
    HANDLE mapping = CreateFileMappingW(s->file, NULL, PAGE_READWRITE, 0, 0, NULL);
    if (!mapping) {
        s->error = GetLastError();
        return NULL;
    }
    s->view = MapViewOfFile(mapping, FILE_MAP_WRITE, 0, 0, bytes);
    if (!s->view) {
        s->error = GetLastError();
    } else {
        InterlockedIncrement(&live_views);
    }
    CloseHandle(mapping);
    return s->view;
}

static void *map_zeros(void *context, size_t n, size_t item) {
    if (!item || n > SIZE_MAX / item) {
        return NULL;
    }
    void *p = map_array(context, n * item);
    return p ? memset(p, 0, n * item) : NULL;
}

static void *fixed_size(void *context, void *p, size_t bytes) {
    Storage *s = (Storage *)context;
    return p == s->view && bytes == s->bytes ? p : NULL;
}

static void release_view(void *context, void *p, size_t bytes) {
    (void)bytes;
    Storage *s = (Storage *)context;
    if (p && p == s->view && UnmapViewOfFile(p)) {
        s->view = NULL;
        InterlockedDecrement(&live_views);
    }
}

static void close_policy(PyObject *capsule) {
    Storage *s = (Storage *)PyCapsule_GetPointer(capsule, "mem_handler");
    if (s) {
        PyMem_Free(s);
    }
}

static PyObject *allocate(PyObject *self, PyObject *args) {
    (void)self;
    PyObject *file;
    Py_ssize_t n;
    if (!PyArg_ParseTuple(args, "On", &file, &n)) {
        return NULL;
    }
    HANDLE handle = (HANDLE)PyLong_AsVoidPtr(file);
    if (PyErr_Occurred()) {
        return NULL;
    }
    if (n <= 0 || n > PY_SSIZE_T_MAX / 16 / n) {
        return PyErr_Format(PyExc_ValueError, "Invalid matrix dimension");
    }
    size_t bytes = 16 * (size_t)n * (size_t)n;
    LARGE_INTEGER size;
    if (!GetFileSizeEx(handle, &size) || size.QuadPart != (LONGLONG)bytes) {
        return PyErr_Format(PyExc_ValueError, "Scratch size does not match the matrix");
    }
    Storage *s = PyMem_Calloc(1, sizeof(Storage));
    if (!s) {
        return PyErr_NoMemory();
    }
    strcpy_s(s->policy.name, sizeof(s->policy.name), "ghost_reference_file");
    s->policy.version = 1;
    s->policy.allocator.ctx = s;
    s->policy.allocator.malloc = map_array;
    s->policy.allocator.calloc = map_zeros;
    s->policy.allocator.realloc = fixed_size;
    s->policy.allocator.free = release_view;
    s->file = handle;
    s->bytes = bytes;
    PyObject *policy = PyCapsule_New(&s->policy, "mem_handler", close_policy);
    if (!policy) {
        PyMem_Free(s);
        return NULL;
    }

    PyObject *previous = PyDataMem_SetHandler(policy);
    if (!previous) {
        Py_DECREF(policy);
        return NULL;
    }
    npy_intp shape[2] = {n, n};
    PyObject *matrix = PyArray_EMPTY(2, shape, NPY_CDOUBLE, 1);
    PyObject *error = matrix ? NULL : PyErr_GetRaisedException();
    PyObject *replaced = PyDataMem_SetHandler(previous);
    Py_DECREF(previous);
    s->file = INVALID_HANDLE_VALUE;
    DWORD win_error = s->error;
    Py_DECREF(policy);
    if (!replaced) {
        Py_XDECREF(matrix);
        Py_XDECREF(error);
        return NULL;
    }
    Py_DECREF(replaced);
    if (!matrix) {
        if (win_error) {
            Py_XDECREF(error);
            return PyErr_SetFromWindowsErr((int)win_error);
        }
        PyErr_SetRaisedException(error);
        return NULL;
    }
    return matrix;
}

static PyObject *count(PyObject *self, PyObject *args) {
    (void)self;
    (void)args;
    return PyLong_FromLong(InterlockedCompareExchange(&live_views, 0, 0));
}

static PyMethodDef methods[] = {
    {"empty", allocate, METH_VARARGS, "Allocate a file-backed, NumPy-owned Fortran array."},
    {"live", count, METH_NOARGS, "Number of mappings not yet released."},
    {NULL, NULL, 0, NULL}
};

static struct PyModuleDef module = {
    PyModuleDef_HEAD_INIT, "owned_storage", NULL, -1, methods
};

PyMODINIT_FUNC PyInit_owned_storage(void) {
    import_array();
    return PyModule_Create(&module);
}
