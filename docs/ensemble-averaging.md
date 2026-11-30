# Equal-weight ensemble climatologies

`config_noresm_template_obs.yaml` has an optional `ensemble_average` section. Enable it by listing the member case names, the ensemble output name and single nickname, and the common start/end years.

Configure each member under `diag_cam_climo` as a normal ADF test case. Use a distinct `cam_case_name` and explicitly specify that member's `cam_hist_loc`, `cam_ts_loc`, and `cam_climo_loc`. Other per-case settings such as history stream and years can also be lists. ADF's existing YAML expansion is preserved: `$`-prefixed expressions such as `${case}`, `${nick}`, `${user}`, and `${diag_cam_climo.cam_case_name}` remain valid and are expanded by ADF rather than treated as literal ensemble values.

ADF creates the first time-series files using each configured history and time-series path, then `average_ensemble` looks up each member by case name and resolves its files from that member's own `cam_ts_loc`. Use the same start/end years for ensemble members. The ensemble script checks exact time and grid coordinates, gives each experiment equal weight, and skips only variables unavailable or incompatible for a member. Monthly ensemble climatologies are written in `ensemble_average/<name>/` beneath the first selected member's climatology directory.
