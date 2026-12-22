from pathlib import Path
from ghost_backend.twod.assembly.native import far
def install(tag='single'):
    path=(Path('generated')/(tag+'.so')).resolve()
    assert tag in {'single','rebuilt','inline','uniform','packed','scatter'} and path.is_file()
    original=far.library_path
    for f in (far.library,far.flux_library,far.tile_library,far.scatter_library,far._dll):f.cache_clear()
    far.library_path=lambda key:path if key=='far' else original(key)
    assert far.library() and far.flux_library() and far.tile_library()
    return far
