from __future__ import annotations

from copy import deepcopy
from time import perf_counter
from typing import Type, Literal, Callable

import numpy as np
from river.base import DriftDetector
from river.forest import ARFClassifier
from sklearn.ensemble import RandomForestClassifier

from protree import TPrototypes, TDataBatch, TTarget
from protree.explainers import TExplainer, APete


class RaceP(DriftDetector):
    """RACE-P: Real-time Analysis of Concept Evolution with Prototypes"""

    def __init__(self, model: RandomForestClassifier | ARFClassifier, prototype_selector: Type[TExplainer] = APete,
                 prototype_selector_kwargs: dict | None = None,
                 measure: Literal[
                     "mutual_information", "rand_index", "completeness", "fowlkes_mallows", "centroid_displacement",
                     "minimal_distance"] = "centroid_displacement", strategy: Literal["class", "total"] = "total",
                 distance: Literal["l2", "tree"] = "l2", assign_to: Literal["class", "prototype"] = "prototype",
                 grace_period: int = 20, const: float = 3.0) -> None:
        super().__init__()
        self.assign_to = assign_to
        self.grace_period = grace_period
        self.const = const
        self.distance = distance
        self.measure = measure
        self.model = model
        self.prototype_selector = prototype_selector
        self.prototype_selector_kwargs = prototype_selector_kwargs or {}
        self.strategy = strategy
        self.metric_value: float | dict[int | str, float] | None = None

        self._iter_counter: int = 0
        self._drift_detected: bool = False
        self._direction: str | None = None

        self._init_state()

    def _init_state(self) -> None:
        self.x_blocks: tuple[TDataBatch, TDataBatch] = (None, None)
        self.y_blocks: tuple[TTarget, TTarget] = (None, None)

        self._reference_window: list[float] | list[dict[int | str, float]] = []
        self._reference_mean: float | dict[int | str, float] | None = None
        self._reference_std: float | dict[int | str, float] | None = None

        self.explainers: tuple[TExplainer | None, TExplainer | None] = (None, None)
        self.prototypes: tuple[TPrototypes, TPrototypes] = ({}, {})

    def update(self, x: TDataBatch, y: TTarget) -> None:
        self._update_block(x, y)
        self._drift_detected = False
        self._update_explainers()
        self._find_prototypes()
        if self._iter_counter >= 1:
            self.metric_value = self._compute_metric()
            if (self.grace_period // 2) <= self._iter_counter < self.grace_period:
                self._update_metric_stats(self.metric_value)
            elif self.grace_period <= self._iter_counter:
                self._test(self.metric_value)
        self._iter_counter += 1

    def _update_block(self, x: TDataBatch, y: TTarget) -> None:
        self.x_blocks = (self.x_blocks[1], x)
        self.y_blocks = (self.y_blocks[1], y)

    def _update_explainers(self) -> None:
        # Explainers never modify their model, so the previous one is moved, not copied. The model itself needs a
        # snapshot only if the previous explainer is used again in the next block. PRI uses just the current one,
        # before the model learns further, so for PRI the copy (most of the runtime) would change nothing.
        model = self.model if self.measure == "prototype_reassignment_impact" else deepcopy(self.model)
        self.explainers = (self.explainers[1], self.prototype_selector(model, **self.prototype_selector_kwargs))

    def _find_prototypes(self) -> None:
        self.prototypes = (
            deepcopy(self.prototypes[1]),
            self.explainers[1].select_prototypes(self.x_blocks[1], self.y_blocks[1])
        )

    def _update_metric_stats(self, metric: float | dict[str | int, float]) -> None:
        self._reference_window.append(metric)

        if self._iter_counter == self.grace_period - 1:
            if isinstance(metric, float):
                self._reference_mean = np.mean(self._reference_window)
                self._reference_std = np.std(self._reference_window)
            elif isinstance(metric, dict):
                self._reference_mean = {key: np.mean([m[key] for m in self._reference_window]) for key in metric}
                self._reference_std = {key: np.std([m[key] for m in self._reference_window]) for key in metric}

    def _reset(self):
        super()._reset()
        self._init_state()

    def _test_value(self, value: float, key: int | str | None = None) -> bool:
        if key is not None:
            if self._direction == "increase":
                return value > (self._reference_mean[key] + self.const * self._reference_std[key])
            else:
                return value < (self._reference_mean[key] - self.const * self._reference_std[key])

        if self._direction == "increase":
            return value > (self._reference_mean + self.const * self._reference_std)
        else:
            return value < (self._reference_mean - self.const * self._reference_std)

    def _test(self, metric: float | dict[int | str, float]) -> None:
        # strategy: class
        if isinstance(metric, dict):
            for key in metric:
                if self._test_value(metric[key], key=key):
                    self._drift_detected = True
                    break

        # strategy: total
        elif isinstance(metric, float):
            if self._test_value(metric, key=None):
                self._drift_detected = True

    def _compute_metric(self) -> float | dict[int | str, float]:
        if self.measure in ["mutual_information", "rand_index", "completeness", "fowlkes_mallows"]:
            import protree.metrics.compare

            self._direction = "decrease"

            metric = getattr(protree.metrics.compare, self.measure)
            return self._compute_cluster_metric(metric)

        elif self.measure == "prototype_reassignment_impact":
            from protree.metrics.compare import prototype_reassignment_impact

            self._direction = "increase"
            if self.distance == "tree":
                return prototype_reassignment_impact(*self.prototypes, self.x_blocks[1], self.y_blocks[1],
                                                     explainer=self.explainers[1])
            return prototype_reassignment_impact(*self.prototypes, self.x_blocks[1], self.y_blocks[1])

        elif self.measure == "minimal_distance":
            self._direction = "increase"

            if self.strategy == "class":
                from protree.metrics.compare import classwise_mean_minimal_distance

                return self._compute_spatial_metric(classwise_mean_minimal_distance)

            elif self.strategy == "total":
                from protree.metrics.compare import mean_minimal_distance

                return self._compute_spatial_metric(mean_minimal_distance)

        elif self.measure == "centroid_displacement":
            self._direction = "increase"

            if self.strategy == "class":
                from protree.metrics.compare import centroids_displacements

                return self._compute_spatial_metric(centroids_displacements)

            elif self.strategy == "total":
                from protree.metrics.compare import mean_centroid_displacement

                return self._compute_spatial_metric(mean_centroid_displacement)

    def _build_cluster_kwargs(self) -> dict:
        kwargs = {
            "a": self.prototypes[0],
            "b": self.prototypes[1],
            "x": self.x_blocks[1],
            "assign_to": self.assign_to
        }

        if self.distance == "tree":
            kwargs["explainer_a"] = self.explainers[0]
            kwargs["explainer_b"] = self.explainers[1]

        return kwargs

    def _compute_cluster_metric(self, metric: Callable[..., float]) -> float | dict[int | str, float]:
        return metric(**self._build_cluster_kwargs())

    def _compute_spatial_metric(self, metric: Callable[..., float | dict[int | str, float]]) -> float | dict[int | str, float]:
        return metric(*self.prototypes)


class RaceCP(RaceP):
    """RACE-P + criticism: RACE-P (its PRI and alarms are unchanged) that also computes MMD-critic criticisms with the
    tree kernel (protree.criticism) on every chunk. Side outputs, read after ``update``:

    - ``criticism_value``: weighted over classes, mean |witness| of the current chunk's criticisms against the
      previous chunk's prototypes (how badly the last explanation fits the new data at its worst points);
    - ``criticism5_value``: as ``criticism_value`` but over a fixed FIXED_CRITICISMS criticisms per class, so it does not
      follow the previous prototype count (variant Bf, post-hoc after crit_v1);
    - ``mmd_value``: weighted over classes, MMD^2 between the current chunk and the previous prototypes;
    - ``criticisms``: the current chunk's criticisms against its own prototypes (the explanation shown with the
      prototypes), as indices into the chunk, per class. One criticism per prototype of the class (at least one);
    - ``change_criticisms``: the criticisms behind ``criticism_value`` (the current chunk against the previous
      prototypes), as indices into the chunk, per class; empty on the first chunk. Recorded so that an explanation
      aimed at the change can be evaluated (added after the explanation-quality check of variant C, 2026-12-27);
    - ``part_timings``: seconds spent in each part, so each way of using criticisms can be timed on its own.

    Thresholds for the side measures are applied offline from the recorded traces (same rule as RACE-P)."""

    FIXED_CRITICISMS = 5

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        if self.distance != "tree":
            raise ValueError("RaceCP uses the tree kernel for criticisms; pass distance='tree'")
        self.criticism_value: float | None = None
        self.criticism5_value: float | None = None
        self.mmd_value: float | None = None
        self.criticisms: dict[int | str, list[int]] = {}
        self.change_criticisms: dict[int | str, list[int]] = {}
        self.part_timings: dict[str, float] = {}

    def _find_prototypes(self) -> None:
        t0 = perf_counter()
        super()._find_prototypes()
        self.part_timings["select_s"] = perf_counter() - t0

    def _compute_metric(self) -> float | dict[int | str, float]:
        t0 = perf_counter()
        value = super()._compute_metric()
        self.part_timings["pri_s"] = perf_counter() - t0
        return value

    def _prototype_leaves(self, prototypes: TPrototypes, n_trees: int) -> dict[int | str, np.ndarray]:
        from protree.utils import parse_prototypes

        out = {}
        for cls, frame in parse_prototypes(prototypes).items():
            rows = frame.to_dict("records")
            out[cls] = (np.asarray(self.explainers[1].model.get_leave_indices(rows)) if rows
                        else np.empty((0, n_trees), dtype=np.int64))
        return out

    def update(self, x: TDataBatch, y: TTarget) -> None:
        from protree.criticism import mmd2, select_criticisms, witness

        self.part_timings = {}
        self.criticism_value = self.criticism5_value = self.mmd_value = None
        self.change_criticisms = {}
        super().update(x, y)
        timings = self.part_timings

        t0 = perf_counter()
        leaves = np.asarray(self.explainers[1].model.get_leave_indices(list(x)))
        labels = np.asarray(list(y.values.squeeze(1)) if hasattr(y, "values") else list(y))
        classes = {cls: np.flatnonzero(labels == cls) for cls in dict.fromkeys(labels.tolist())}
        n_trees = leaves.shape[1]
        timings["leaves_s"] = perf_counter() - t0

        def criticise(protos: dict, cls, m: int | None = None) -> tuple[np.ndarray, list[int]]:
            idx = classes[cls]
            p = protos.get(cls, np.empty((0, n_trees), dtype=np.int64))
            w = witness(leaves[idx], leaves[idx], p)
            return w, select_criticisms(leaves[idx], w, max(1, len(p)) if m is None else m)

        def criticism_measure(protos: dict, m: int | None = None, keep: dict | None = None) -> float:
            value = 0.0
            for cls, idx in classes.items():
                w, chosen = criticise(protos, cls, m)
                value += len(idx) / len(labels) * (float(np.mean(np.abs(w[chosen]))) if chosen else 0.0)
                if keep is not None:
                    keep[cls] = [int(idx[i]) for i in chosen]
            return value

        if self._iter_counter >= 2:  # a previous chunk, hence previous prototypes, exists (as for PRI)
            t0 = perf_counter()
            previous = self._prototype_leaves(self.prototypes[0], n_trees)
            self.criticism_value = criticism_measure(previous, keep=self.change_criticisms)
            timings["criticism_s"] = perf_counter() - t0

            t0 = perf_counter()
            self.criticism5_value = criticism_measure(self._prototype_leaves(self.prototypes[0], n_trees),
                                                      self.FIXED_CRITICISMS)
            timings["criticism5_s"] = perf_counter() - t0

            t0 = perf_counter()
            self.mmd_value = float(sum(
                len(idx) / len(labels) * mmd2(leaves[idx], previous.get(cls, np.empty((0, n_trees), dtype=np.int64)))
                for cls, idx in classes.items()))
            timings["mmd_s"] = perf_counter() - t0

        t0 = perf_counter()
        current = self._prototype_leaves(self.prototypes[1], n_trees)
        self.criticisms = {cls: [int(classes[cls][i]) for i in criticise(current, cls)[1]] for cls in classes}
        timings["explain_s"] = perf_counter() - t0
