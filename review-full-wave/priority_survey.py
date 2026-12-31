"""External experiment for the PO tab at 27fbd6c3. No installed code is changed."""

from GRIM_Backend.po import workspace as ui


class SelectedSurvey(ui.MeshSurvey):
    """Schedule the selected method first and never park a large MeshShape."""

    def __init__(self, *files, full, held=False):
        self.full = full
        self.generation = 0
        self.active = None
        self.phase = "read"
        super().__init__(*files, held=held)

    def select(self, full):
        if full != self.full:
            self.full = full
            self.generation += 1
            # Native remeshing polls this flag. A new trial clears it only
            # after the previous worker has left, even on a fast round trip.
            self._halt.value = 1

    def _stopped(self):
        return super()._stopped() or (
            self.active is not None and self.active != self.generation
        )

    def _read(self, mesh):
        try:
            super()._read(mesh)
        finally:
            self._shape = None
            self.phase = "idle"

    def _try_looks(self):
        # Called by the common reader or by a later PO request.
        self.active = self.generation
        try:
            if self.full or self._stopped():
                return
            if self._shape is None:
                self.phase = "reload"
                if not self.is_of(*self.files):
                    raise InterruptedError
                triangles, _, _ = ui.read_surface_blocks(self.files[0])
                if not self.is_of(*self.files) or self._stopped():
                    raise InterruptedError
                self._shape = ui.estimate_advice.shape_of(
                    triangles, cancel_check=self._stopped
                )
                del triangles
            self.phase = "po"
            if not self._stopped():
                super()._try_looks()
        finally:
            self._shape = None
            self.active = None
            self.phase = "idle"

    def request_po(self):
        if (
            not self.full
            and not self.problem
            and not self.running()
            and not self._stopped()
            and len(self.speeds) < 4
        ):
            self._start(self._try_looks)
            return True
        return False

    def ask_full_wave(self, *wanted):
        if not self.full or self.problem or self._stop.is_set():
            return None
        if not self.running():
            self._halt.value = 0
        return super().ask_full_wave(*wanted)

    def _try_full_wave(self):
        self.active = self.generation
        self.phase = "full"
        try:
            if self.full and not self._stopped():
                super()._try_full_wave()
        finally:
            self.active = None
            self.phase = "idle"

    def hold(self):
        super().hold()
        self._halt.value = 1


class SelectedWorkspace(ui.PoSolverWorkspace):
    """Use the real tab, including its Qt timer, job queue and stale-file checks."""

    survey_type = SelectedSurvey

    def _surveyed(self, survey, kind, *paths, **kwargs):
        # At this revision the only other call is the two-file area survey.
        if len(paths) == 1:

            def kind(mesh):
                return self.survey_type(
                    mesh, full=self.full_wave.isChecked(), held=self._thread is not None
                )

        return super()._surveyed(survey, kind, *paths, **kwargs)

    def _method_changed(self):
        if self._survey is not None:
            self._survey.select(self.full_wave.isChecked())
        super()._method_changed()

    def _tell_the_looks(self):
        survey = self._survey
        if survey is not None:
            if not survey.is_of(*survey.files) and self.isVisible():
                self._look_at_files()
                return
            survey.select(self.full_wave.isChecked())
            if survey.request_po() or survey.running():
                self._look.start()
        super()._tell_the_looks()
