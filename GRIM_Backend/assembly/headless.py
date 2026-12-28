"""Run a saved Assembly recipe, or put a vehicle together in a script, without Qt.

The Assembly tab already separates its state from its widgets: recipes,
``FeatureAssemblyValues`` and ``FeatureAssemblyFormModel`` are Qt-free, and the
panel's load path only copies recipe values into controls.  This module is the
missing entry point, so a combined platform can be built from a recipe by a
script, a batch sweep or CI with the same validation the tab performs.

The operator review gate is preserved rather than bypassed.  A plan that the
tab would make an operator acknowledge is refused here too unless
``acknowledge_warnings`` is set, and the acknowledgment is bound to that
plan's sha256 exactly as the tab binds it.

``Vehicle`` starts from the files instead: a body, and responses with the CSVs of their points,
as **+ Add part** takes them in the tab. ``GRIM_Backend/assembly/example`` shows it.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import tempfile
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Callable, Sequence

from GRIM_Backend.assembly.model import (
    WORKLOAD_REVIEW_WARNING_PREFIX,
    UNIT_CHOICES,
    FeatureAssemblyFormModel,
    _features_only_grim_output_path,
    _normalized_grim_output_path,
    _vehicle_that_owns_the_parts,
    assembly_build_confirmation_required,
    coerce_feature_workflow,
    estimate_validated_assembly_plan_workload,
    format_assembly_work_estimate,
    solved_mesh,
)
from GRIM_Backend.assembly.gaps import response_traits
from GRIM_Backend.assembly.pieces import piece_name
from GRIM_Backend.assembly.recipe import read_feature_assembly_recipe, write_feature_assembly_recipe
from GRIM_Backend.assembly.values import MIRROR_AXES, FeatureAssemblyValues, kept_turn_text, normalize_response_settings
from GRIM_Backend.assembly.vehicle_builder import VehicleBuilderMixin
from GRIM_Backend.geometry.surface import is_surface_file


@dataclass(frozen=True)
class PreparedRecipe:
    """One validated recipe, ready to publish or report on."""

    recipe_path: Path
    name: str
    variant: str
    model: FeatureAssemblyFormModel
    service: Any
    plan: Any
    source_warnings: tuple[str, ...]
    validation_warnings: tuple[str, ...]
    review_required: bool
    # The validation_warnings that ask for nothing and change nothing.
    record_notes: tuple[str, ...] = ()

    @property
    def plan_sha256(self) -> str:
        return str(getattr(self.plan, "prepared_plan_sha256", "")).strip()

    @property
    def workload_text(self) -> str:
        estimate = estimate_validated_assembly_plan_workload(self.plan)
        return format_assembly_work_estimate(estimate)


def load_service(backend_path: str | os.PathLike[str] | None = None) -> Any:
    """Import the module that checks and builds a vehicle, with the GHOST backend that it uses."""

    from GRIM_Backend.integrations.ghost import require_ghost

    require_ghost(backend_path)
    from GRIM_Backend.assembly.calculation import workflow

    return workflow


def prepare_recipe(
    recipe_path: str | os.PathLike[str],
    *,
    backend_path: str | os.PathLike[str] | None = None,
    service: Any = None,
    cancel_check: Callable[[], bool] | None = None,
    progress_callback: Callable[[int, int, str], None] | None = None,
) -> PreparedRecipe:
    """Load, validate and authoritatively prepare one recipe. Publishes nothing."""

    loaded = read_feature_assembly_recipe(recipe_path)
    if loaded.wings_left_out:
        raise ValueError(
            f"{Path(loaded.path).name} was saved with a wing part ({', '.join(loaded.wings_left_out)}). A wing "
            "belongs in the body's mesh. Open the vehicle in the Assembly tab, check it and save it again."
        )
    model = FeatureAssemblyFormModel(loaded.values)
    adapter = coerce_feature_workflow(
        load_service(backend_path) if service is None else service
    )
    if loaded.values.point_locations_csv or loaded.values.line_locations_csv:
        # The tab reads the placement CSVs when it loads a recipe.
        model.discover_dataset_ids(adapter)
    model.validate()
    output = _normalized_grim_output_path(model.values.output_grim, base_dir=model.values.base_dir)
    if (other := _vehicle_that_owns_the_parts(output)) is not None:
        raise ValueError(
            f"{_features_only_grim_output_path(output).name} holds the parts of {other.name}, and this build "
            f"would replace them. Give {output.name} another name in the recipe."
        )
    plan = model.prepare_preview(
        adapter,
        cancel_check=cancel_check,
        progress_callback=progress_callback,
    )
    warnings = tuple(
        str(value).strip()
        for value in (getattr(plan, "validation_warnings", ()) or ())
        if str(value).strip()
    )
    values = model.values
    # Mirror the tab's gate: manifest/certification policies and any workload
    # threshold crossing require an explicit acknowledgment.
    strict = bool(values.require_feature_manifests or values.require_body_mesh_certification)
    review = bool(
        strict
        or any(
            message.startswith(WORKLOAD_REVIEW_WARNING_PREFIX)
            for message in warnings
        )
        or assembly_build_confirmation_required(
            estimate_validated_assembly_plan_workload(plan)
        )
    )
    return PreparedRecipe(
        recipe_path=Path(loaded.path),
        name=str(loaded.name),
        variant=str(loaded.variant),
        model=model,
        service=adapter,
        plan=plan,
        # A placement left out by a name that the CSV no longer has is built again.
        source_warnings=(*(loaded.source_warnings or ()),
                         *(() if loaded.kept_turn_deg is None else (kept_turn_text(loaded.kept_turn_deg),)),
                         *getattr(model, "membership_advisories", ())),
        validation_warnings=warnings,
        review_required=review and bool(warnings),
        # A strict profile asks for everything to be read and accepted.
        record_notes=() if strict else tuple(
            str(value).strip() for value in getattr(plan, "record_notes", ()) or ()),
    )


def run_recipe(
    recipe_path: str | os.PathLike[str],
    *,
    backend_path: str | os.PathLike[str] | None = None,
    service: Any = None,
    acknowledge_warnings: bool = False,
    cancel_check: Callable[[], bool] | None = None,
    progress_callback: Callable[[int, int, str], None] | None = None,
) -> Any:
    """Prepare and publish one recipe, returning the build dispatch."""

    prepared = prepare_recipe(
        recipe_path,
        backend_path=backend_path,
        service=service,
        cancel_check=cancel_check,
        progress_callback=progress_callback,
    )
    if prepared.review_required and not acknowledge_warnings:
        raise RuntimeError(
            "This plan raises "
            f"{len(prepared.validation_warnings)} validation warning(s) that "
            "the Assembly tab would require an operator to review:\n  "
            + "\n  ".join(prepared.validation_warnings)
            + "\nRe-run with acknowledge_warnings=True (--acknowledge-warnings) "
            "to accept them for this output."
        )
    return prepared.model.assemble_validated(
        prepared.service,
        acknowledged_plan_sha256=(
            prepared.plan_sha256 if prepared.review_required else None
        ),
        cancel_check=cancel_check,
        progress_callback=progress_callback,
    )


class _Parts(VehicleBuilderMixin):
    """The steps behind + Add part, with what they need of the tab around them."""

    def __init__(self, values, service, folder):
        self.model, self._service = FeatureAssemblyFormModel(values), service
        self._draft_path, self._selected_part, self.said = Path(folder) / "draft", ("body", ""), ""

    def _ensure_vehicle_editable(self):
        pass

    _pull_values = _parts_changed = _ensure_vehicle_editable

    def _adopt_vehicle_edit(self, edit):
        self.model.__dict__.update(edit.model.__dict__)

    def show_part(self, kind, name=""):
        self._selected_part = kind, name

    def _announce(self, text):
        self.said = text

    def _change_part_settings(self, kind, **changes):
        settings, name = getattr(self.model.values, f"{kind}_response_settings"), self._selected_part[1]
        settings.update(normalize_response_settings({name: {**settings.get(name, {}), **changes}}, kind))


class Vehicle:
    """A vehicle put together in a script, from the files that the Assembly tab takes.

    ``response`` is the body, ``mesh`` its surface, and ``units`` are those of the points. A mesh may
    have others, ``mesh_units``. The mesh of a PO Solver result is found beside it, and a round body
    from GHOST needs none. Other settings of the tab are in ``values``.
    """

    def __init__(self, response, mesh="", *, units="inches", mesh_units="", flip_normals=False, shadow=True,
                 name="Vehicle feature assembly", variant="Baseline"):
        for unit in (units, mesh_units or units):
            if unit not in (known := [each for _label, each in UNIT_CHOICES]):
                raise ValueError(f"Units are {', '.join(known)}, not {unit!r}.")
        if is_surface_file(response):
            raise ValueError(f"{Path(response).name} is a mesh. The response of the body comes first, then its mesh: "
                             f"Vehicle(\"body.grim\", \"{Path(response).name}\").")
        self.name, self.variant = name, variant
        self._drafts = tempfile.TemporaryDirectory(prefix="grim_vehicle_")
        values = FeatureAssemblyValues(
            base_grim=self._file(response), surface_mesh=self._file(mesh), coordinate_units=units,
            surface_units=(mesh_units or units) if mesh else "", flip_surface_normals=flip_normals, shadow=shadow)
        solved = None if mesh else solved_mesh(values.base_grim)
        if solved:
            values.surface_mesh, values.surface_units = solved["mesh"], solved["units"]
            values.flip_surface_normals = flip_normals or solved["flip_normals"]
        self._parts = _Parts(values, load_service(), self._drafts.name)

    @property
    def values(self) -> FeatureAssemblyValues:
        return self._parts.model.values

    def add_3d_part(self, response, points_csv="", *, name="", mirror=False, onto_surface=False,
                    stand_up=False) -> str:
        """Add a 3-D part: a copy at each point of the CSV. Without a CSV it stays where it was solved.

        ``mirror`` is "x", "y" or "z", the axis across which to add the other side. ``stand_up`` turns a
        round part that GHOST solved lying on its side, see **Stand it up** in the tab. Returns what was
        added, in words.
        """

        if not points_csv and (mirror or onto_surface or stand_up):
            raise ValueError("Without a CSV of points the part stays where it was solved. mirror, onto_surface and "
                             "stand_up are for copies at points.")
        self._parts.add_part(dict(
            response=self._file(response), points_csv=self._file(points_csv), without_gap="", mirror=self._axis(mirror),
            name=name or piece_name(response), onto_surface=onto_surface, stand_up=stand_up))
        lies = points_csv and not stand_up and "on its side" in response_traits(self._file(response))
        return self._parts.said + (
            " GHOST solved this part lying on its side. With stand_up=True it is stood up." if lies else "")

    def add_line(self, response, points_csv, *, name="", without_gap="", mirror=False, flip_drawing=False,
                 correct_slant=False, onto_surface=False) -> str:
        """Add a line expansion: a 2-D response along the lines of a CSV. Returns what was added, in words.

        ``response`` is the difference, or with ``without_gap`` the first of the two that GRIM subtracts.
        ``correct_slant`` is **Correct slanted looks**, for a feature of bare metal.
        """

        self._parts.add_line(dict(
            response=self._file(response), points_csv=self._file(points_csv), without_gap=self._file(without_gap),
            name=name or Path(points_csv).stem.replace("_", " "), mirror=self._axis(mirror), flip_drawing=flip_drawing,
            onto_surface=onto_surface))
        said = self._parts.said
        self._parts._change_part_settings("line", slant_correction=correct_slant)
        return said

    @staticmethod
    def _axis(mirror):
        if mirror and mirror not in MIRROR_AXES:
            raise ValueError(f'mirror is "x", "y" or "z", the axis to mirror across, not {mirror!r}.')
        return mirror or False

    @staticmethod
    def _file(path) -> str:
        if not path:
            return ""
        source = Path(path).expanduser().resolve()
        if not source.is_file():
            raise FileNotFoundError(f"{source} was not found.")
        return str(source)

    def save(self, path, *, output="") -> Path:
        """Save the vehicle as a file that **File → Open** in the tab, or ``run`` here, reads."""

        target = Path(path).expanduser().resolve()
        stem = target.name.removesuffix(".json").removesuffix(".assembly")
        values = replace(self.values, output_grim=str(
            Path(output).expanduser().resolve() if output else target.with_name(stem + ".grim")))
        for kind in ("point", "line"):
            if source := getattr(values, f"{kind}_locations_csv"):
                copy = target.with_name(f"{stem}.assembly.{kind}s.csv")
                shutil.copyfile(source, copy)
                setattr(values, f"{kind}_locations_csv", str(copy))
        return write_feature_assembly_recipe(values, target, name=self.name, variant=self.variant)

    def build(self, output, **options) -> Any:
        """Build the vehicle into ``output`` and save it beside that as ``.assembly.json``.

        ``options`` are those of ``run_recipe``. Returns its result, with the paths of the vehicle and
        of the file with the parts alone.
        """

        output = Path(output).expanduser().resolve()
        output = output if output.suffix.lower() == ".grim" else output.with_name(output.name + ".grim")
        return run_recipe(self.save(output.with_suffix(".assembly.json"), output=output), **options)


def _emit(prepared: PreparedRecipe, *, stream=None) -> None:
    print(f"recipe   : {prepared.recipe_path}", file=stream)
    print(f"name     : {prepared.name} / {prepared.variant}", file=stream)
    print(f"output   : {prepared.model.values.output_grim}", file=stream)
    print(f"plan     : {prepared.plan_sha256 or '(unreported)'}", file=stream)
    workload = prepared.workload_text.strip()
    if workload:
        print(f"workload : {workload}", file=stream)
    checks = [text for text in prepared.validation_warnings if text not in prepared.record_notes]
    for label, messages in (
        ("warning (source)", prepared.source_warnings),
        ("warning (plan)", checks),
        ("note", prepared.record_notes),
    ):
        for message in messages:
            print(f"{label}: {message}", file=stream)
    print(
        "review   : "
        + ("acknowledgment required" if prepared.review_required else "not required"),
        file=stream,
    )


def _progress_printer(quiet: bool):
    if quiet:
        return None
    last = [-1]

    def report(done: int, total: int, message: str = "") -> None:
        total = max(1, int(total))
        percent = int(round(100.0 * int(done) / total))
        if percent == last[0]:
            return
        last[0] = percent
        print(f"\r  {percent:3d}%  {message[:60]:<60}", end="", file=sys.stderr, flush=True)

    return report


def _finish_progress(quiet: bool) -> None:
    if not quiet:
        print("", file=sys.stderr, flush=True)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="grim-assembly",
        description=__doc__.splitlines()[0],
    )
    parser.add_argument(
        "--backend", default=None,
        help="GHOST backend folder; defaults to the bundled tools/GHOST/ghost_backend.",
    )
    parser.add_argument("--quiet", action="store_true", help="Suppress progress output.")
    parser.add_argument("--json", action="store_true", help="Emit one JSON object instead of text.")
    sub = parser.add_subparsers(dest="command", required=True)

    check = sub.add_parser(
        "validate",
        help="Load, validate and prepare a recipe without publishing anything.",
    )
    check.add_argument("recipe", help="Path to a saved .json Assembly recipe.")

    run = sub.add_parser("run", help="Validate, then publish the combined platform.")
    run.add_argument("recipe", help="Path to a saved .json Assembly recipe.")
    run.add_argument(
        "--acknowledge-warnings", action="store_true",
        help="Accept plan warnings the Assembly tab would gate on an operator review.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        # A name that the console can't show must not end a run whose file is saved.
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")
    progress = _progress_printer(args.quiet)
    try:
        prepared = prepare_recipe(
            args.recipe, backend_path=args.backend, progress_callback=progress
        )
        _finish_progress(args.quiet)
        if args.command == "validate":
            if args.json:
                print(json.dumps({
                    "recipe": str(prepared.recipe_path),
                    "name": prepared.name,
                    "variant": prepared.variant,
                    "output_grim": str(prepared.model.values.output_grim),
                    "plan_sha256": prepared.plan_sha256,
                    "source_warnings": list(prepared.source_warnings),
                    "validation_warnings": list(prepared.validation_warnings),
                    "record_notes": list(prepared.record_notes),
                    "review_required": prepared.review_required,
                }, indent=2))
            else:
                _emit(prepared)
            return 0

        if prepared.review_required and not args.acknowledge_warnings:
            _emit(prepared)
            print(
                "\nRefusing to publish: re-run with --acknowledge-warnings to "
                "accept the warnings above for this output.",
                file=sys.stderr,
            )
            return 2
        dispatch = prepared.model.assemble_validated(
            prepared.service,
            acknowledged_plan_sha256=(
                prepared.plan_sha256 if prepared.review_required else None
            ),
            progress_callback=progress,
        )
        _finish_progress(args.quiet)
        if args.json:
            print(json.dumps({
                "recipe": str(prepared.recipe_path),
                "output_path": str(dispatch.output_path),
                "features_only_output_path": str(dispatch.features_only_output_path),
                "features_only_output_published": bool(
                    dispatch.features_only_output_published
                ),
                "reused_validated_plan": bool(dispatch.reused_validated_plan),
                "plan_sha256": prepared.plan_sha256,
                "source_warnings": list(prepared.source_warnings),
                "validation_warnings": list(prepared.validation_warnings),
            }, indent=2))
        else:
            _emit(prepared)
            print(f"published: {dispatch.output_path}")
            if dispatch.features_only_output_published:
                print(f"parts    : {dispatch.features_only_output_path}")
        return 0
    except InterruptedError as exc:
        print(f"canceled: {exc}", file=sys.stderr)
        return 130
    except Exception as exc:  # actionable message, not a traceback
        _finish_progress(args.quiet)
        print(f"{type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
