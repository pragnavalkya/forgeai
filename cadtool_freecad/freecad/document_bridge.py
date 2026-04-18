class DocumentBridge:
    def __init__(self, freecad_module=None):
        if freecad_module is None:
            import FreeCAD
            freecad_module = FreeCAD
        self._fc = freecad_module

    @property
    def active_document(self):
        return self._fc.ActiveDocument

    def is_open(self) -> bool:
        return self._fc.ActiveDocument is not None

    def get_objects(self) -> list:
        if not self.is_open():
            return []
        return list(self._fc.ActiveDocument.Objects)

    def get_object(self, name: str):
        if not self.is_open():
            return None
        return self._fc.ActiveDocument.getObject(name)

    def undo(self) -> None:
        if self.is_open():
            self._fc.ActiveDocument.undo()

    def redo(self) -> None:
        if self.is_open():
            self._fc.ActiveDocument.redo()

    def recompute(self) -> None:
        if self.is_open():
            self._fc.ActiveDocument.recompute()
