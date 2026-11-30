*** Begin Patch
*** Update File: CONFIG_REFERENCE.md
@@
 ## `Section: time_averaging_scripts`
 Climatology averaging. Add any of the scripts in `scripts/averaging/` directory but without the .`py` extension.
@@
 | `create_climo_files` | Compute climatologies from the time series. Overwriting is controlled by `cam_overwrite_climo` (not a `clobber` kwarg). |
 | `create_TEM_files` | *(optional)* Generate TEM diagnostic input files (for the `tem` plot). |
+| `average_ensemble` | *(optional)* Write equal-case-weight monthly ensemble climatologies after checking dates and grid coordinates. Configure it under the top-level `ensemble_average` key; see `docs/ensemble-averaging.md`. |
*** End Patch