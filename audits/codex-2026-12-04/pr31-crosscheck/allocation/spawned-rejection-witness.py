from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

def worker_failure():
    error = MemoryError("Outer refusal")
    error.dense_mesh_rejections = [dict(polynomial_degree=3, coarsening=4., frequency_ghz=1.,
                                       error_type='MemoryError', reason='Earlier Dense disk workspace refusal')]
    raise error

if __name__ == '__main__':
    with ProcessPoolExecutor(max_workers=1, mp_context=get_context('spawn')) as pool:
        try:
            pool.submit(worker_failure).result()
        except MemoryError as error:
            print(error, error.dense_mesh_rejections)
            assert error.dense_mesh_rejections[0]['reason'] == 'Earlier Dense disk workspace refusal'
        else:
            raise AssertionError('worker should raise')
