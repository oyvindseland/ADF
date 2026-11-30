#!/usr/bin/env python
"""Create equal-weight ensemble-mean climatologies from configured CAM cases.

Each configured experiment is processed independently by ADF's normal time-series
creation step. Its time-series location is obtained from the case-specific
``cam_ts_loc`` configuration. The script checks exact timestamps and grid
coordinates, averages cases with equal weight, and computes monthly climatologies
for the configured period. A variable absent from any member is skipped alone.
"""

from pathlib import Path
import warnings

import xarray as xr


def _get_case_streams(adf, case_index):
    """Return the configured history streams for a test case."""
    streams = adf.hist_string["test_hist_str"][case_index]
    if isinstance(streams, str):
        streams = [streams]
    return [stream for stream in streams if stream]


def _open_case_variable(adf, case_name, variable, hist_stream):
    """Open a variable using this member's configured time-series location."""
    case_names = adf.get_cam_info("cam_case_name", required=True)
    ts_locations = adf.get_cam_info("cam_ts_loc", required=True)
    case_index = case_names.index(case_name)
    ts_location = Path(ts_locations[case_index])
    if not ts_location.is_dir():
        warnings.warn(
            f"{variable}: time-series directory for experiment '{case_name}' "
            f"does not exist: {ts_location}"
        )
        return None

    files = adf.data.get_timeseries_file(
        case_name, variable, hist_str=hist_stream
    )
    if not files:
        return None
    return xr.open_mfdataset(files, decode_times=True, combine="by_coords")


def _same_dates_and_grid(reference, candidate, variable):
    """Return whether two datasets have exactly matching time and grid coords."""
    if "time" not in reference.coords or "time" not in candidate.coords:
        warnings.warn(f"{variable}: missing time coordinate; skipping variable")
        return False
    if not reference.time.equals(candidate.time):
        warnings.warn(f"{variable}: experiment dates differ; skipping variable")
        return False

    ref_coords = {name for name in reference.coords if name != "time"}
    candidate_coords = {name for name in candidate.coords if name != "time"}
    if ref_coords != candidate_coords:
        warnings.warn(f"{variable}: experiment grid coordinates differ; skipping variable")
        return False
    for name in ref_coords:
        if not reference[name].equals(candidate[name]):
            warnings.warn(
                f"{variable}: experiment grid coordinate '{name}' differs; skipping variable"
            )
            return False
    return True


def average_ensemble(adf):
    """Write equal-case-weight monthly climatologies for the optional ensemble."""
    config = adf.read_config_var("ensemble_average")
    if not config or not config.get("enabled", False):
        return

    case_names = adf.get_cam_info("cam_case_name", required=True)
    ts_locations = adf.get_cam_info("cam_ts_loc", required=True)
    selected = config.get("case_names") or []
    if len(selected) < 2:
        raise ValueError("ensemble_average.case_names must list at least two cases")
    if len(set(selected)) != len(selected):
        raise ValueError("ensemble_average.case_names must contain unique case names")
    unknown = sorted(set(selected) - set(case_names))
    if unknown:
        raise ValueError(f"Unknown ensemble cases: {', '.join(unknown)}")

    for case_name in selected:
        case_index = case_names.index(case_name)
        if case_index >= len(ts_locations) or not ts_locations[case_index]:
            raise ValueError(
                f"No cam_ts_loc is configured for ensemble experiment '{case_name}'"
            )

    start_year = config.get("start_year")
    end_year = config.get("end_year")
    if start_year is None or end_year is None or int(start_year) > int(end_year):
        raise ValueError("ensemble_average requires valid start_year and end_year")

    case_indices = [case_names.index(name) for name in selected]
    streams_by_case = [_get_case_streams(adf, index) for index in case_indices]
    common_streams = [stream for stream in streams_by_case[0]
                      if all(stream in streams for streams in streams_by_case[1:])]
    if not common_streams:
        warnings.warn("No common history stream across ensemble cases; no ensemble means created")
        return

    average_name = config.get("name", "ensemble_mean")
    average_nickname = config.get("nickname", average_name)
    variables = adf.diag_var_list
    climo_locations = adf.get_cam_info("cam_climo_loc", required=True)
    output_dir = Path(climo_locations[case_indices[0]]) / "ensemble_average" / average_name
    output_dir.mkdir(parents=True, exist_ok=True)

    for hist_stream in common_streams:
        for variable in variables:
            datasets = []
            missing_case = None
            for case_name in selected:
                dataset = _open_case_variable(adf, case_name, variable, hist_stream)
                if dataset is None or variable not in dataset:
                    if dataset is not None:
                        dataset.close()
                    missing_case = case_name
                    break
                datasets.append(dataset)

            if missing_case is not None:
                for dataset in datasets:
                    dataset.close()
                warnings.warn(
                    f"{variable}: unavailable for experiment '{missing_case}'; skipping this variable"
                )
                continue

            try:
                reference = datasets[0]
                valid = all(
                    _same_dates_and_grid(reference, candidate, variable)
                    for candidate in datasets[1:]
                )
                if not valid:
                    continue

                arrays = [dataset[variable] for dataset in datasets]
                aligned = xr.align(*arrays, join="exact", copy=False)
                combined = xr.concat(aligned, dim="experiment").mean(
                    dim="experiment", skipna=False, keep_attrs=True
                )
                in_period = combined.where(
                    (combined.time.dt.year >= int(start_year))
                    & (combined.time.dt.year <= int(end_year)),
                    drop=True,
                )
                if in_period.sizes.get("time", 0) == 0:
                    warnings.warn(
                        f"{variable}: no dates in {start_year}-{end_year}; skipping variable"
                    )
                    continue

                climatology = in_period.groupby("time.month").mean("time", keep_attrs=True)
                climatology = climatology.rename({"month": "time"})
                climatology.attrs.update({
                    "ensemble_average": average_name,
                    "ensemble_nickname": average_nickname,
                    "ensemble_cases": ", ".join(selected),
                    "ensemble_weighting": "equal weight per experiment",
                    "climatology_years": f"{start_year}-{end_year}",
                })
                output_file = output_dir / (
                    f"{average_name}_{hist_stream}_{variable}_climo.nc"
                )
                climatology.to_netcdf(output_file)
                print(f"Created ensemble climatology: {output_file}")
            finally:
                for dataset in datasets:
                    dataset.close()


def average_ensemble_cases(adf):
    """ADF averaging-script entry point."""
    average_ensemble(adf)
