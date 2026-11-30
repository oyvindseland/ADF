# Equal-weight ensemble climatologies

Use `config_noresm_template_obs.yaml` for a single observation comparison. Use `config_noresm_template_ensemble_obs.yaml` when averaging any number of distinct experiments.

List every member under `ensemble_average.case_names` and provide a corresponding entry for each case in every list-valued field under `diag_cam_climo`. The lists must have matching lengths and order. Configure each member's own `cam_case_name`, `cam_hist_loc`, `cam_ts_loc`, and `cam_climo_loc`; set the same requested date range for all members. Add or remove entries in all relevant lists to change the ensemble size. A single `nick` value names the ensemble output. Existing `${...}` ADF substitutions remain available for scalar config strings.

ADF creates each member's time-series and climatology first, then `average_ensemble` reads the member-specific time-series locations. It gives each experiment equal weight, requires matching dates and grid coordinates, and skips only variables unavailable or incompatible in a member.
