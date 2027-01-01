"""The older NumPy and SciPy wheel checks shared by Windows and Linux."""

MODULES = """
blocked volume spectrum grid_symmetry grid_data projected bonds subcell hybrid
sheet_cells recurrence homogeneous loop_tree grid_waves resistive_loops
axis_cycle remainder transmission_loops mean_field weak_dispatch volume_reuse
volume_start grid_boundary illumination volume_images direction_batches last_product
""".split()


def load_tests(loader,tests,pattern):
    return loader.loadTestsFromNames([f'checks.test_{s}' for s in MODULES])
