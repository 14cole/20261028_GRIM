"""Importable stand-in for a worker that has no listener."""
class Null:
    def put_nowait(self, item):
        pass
