# What the PPT tests missed

Every row below passed 154 tests on a changed copy. The original program does **not** contain these injected faults. The [campaign](campaign.csv) gives exact lines and test counts including detected changes. Recreate the specific edits with `mutate.edits()[id]` in the B5 scratch directory, using the pinned input. The last field is the replacement line, kept out of version control. No test or application sources are included here.

## Controls with observed differences

Run [witness.py](witness.py) as in the [instructions](README.md). These are deliberately small checks of the affected functions. They establish sensitivity at the indicated boundary. They do not establish that every path is reachable through a button.

| ID | Unchanged control | Changed copy |
|---|---|---|
| 5 | Refuse a disjoint second cut at 8.1 GHz and 0.1° when requesting 8 GHz at 0° | Allowed a second curve 20 dB higher |
| 66 | At or above, 100/75/25% for levels from [1,2,2,100] | Same values labeled at or below |
| 119 | Install an 8 GHz recipe on a MHz axis with both candidates. Choose 8,000 | Selected 0.008 |
| 152 | A qualified Red design selects A | Simulated catalog returned B, the Blue design |
| 159 | Default API P90 of nine ones and one 100 gives 1 | Default P91 gives 100. Explicit UI parameter may mask this |
| 173 | Shared automatic upper bound includes 25 dB for [−10,0,25] | Bound misses the peak |
| 175 | Lowest omitted sample of −100 and −80 is −100 | Warning no longer gives −100 |
| 208 | Signed 240° maps to −120° | −121° in phase API |
| 13 | Export one image to a new directory, find its manifest | TypeError during path construction |
| 15 | Rebuilt deck after order change still flagged as deck | Flag passed as false, risking incorrect export history |
| 26 | Group with one picture returns one | Simulated invalid extra access dropped the group |
| 86 | Failed preview makes export-on-close return false | True without a write, potentially losing the deck |
| 135 | API with no replace approval keeps existing bytes | Simulated writer replaces bytes on disk |
| 147 | Restore Left to 2 pt after one unreadable check | Reported success at 20 pt in a simulation |
| 197 | Save recipe then read it back | Own reader refused the written version |

Controls also matter for interpretation. The suite caught 190 (sector nearest rank replaced with interpolation, giving 28 instead of 4 m² on P75) and 199 (frequency source switched, ValueError). The 46 reshape change had no effect on the three-power mean. A passing mutation alone is not a defect count.

## Other plausible harms from inspecting the changes

- 59 can skip compatibility checks on the second grid. 56 and 143 can affect plot identity. 198 changes an angular alias by one degree. 178 changes the radian period in a seam check, though a later lookup may restore the missing look. 201 risks overcounting a repeated direction. 163 can displace an azimuth break. 209 and 213 can round fractional degree labels incorrectly. 57 and 180 perturb MHz formatting. 39 and 103 affect warnings about clipping or zero power.
- 27, 42, 87 and 97 return success on refusal paths. 151 drops the busy flag during export. 183 and 184 may admit unintended targets. 237 suppresses change notification on an actual list move. 153 can change recipe choices and 196 invalidation. 91 changes cleanup and 187 can remove recent **empty** cache directories. 225 threatens reserved output names. 210 can open the wrong page. 234 blocks clean close. These are static leads, not demonstrated losses.
- Lower groups include unsupported or dormant paths, harmless equivalents, explicit options normally supplied by the caller and test-platform gaps. In particular, 20 and 46 both change a single inferred NumPy dimension, 185 concerns the missing-field fallback and 4 changes the number of pywin32 retries on a machine with no pywin32.

## Complete list by triage group

### Wrong number, selection or attribution demonstrated

| ID | File and line | Function | Change |
|---:|---|---|---|
| 5 | plot_data.py 857 | `build_elevation_specs` | increment number |
| 66 | statistics.py 219 | `build_statistical_specs` | negate comparison |
| 119 | workflow.py 335 | `_install_report_setup` | change Mult |
| 152 | report.py 1441 | `_find_custom_layout` | negate comparison |
| 159 | statistics.py 180 | `build_statistical_specs` | increment number |
| 173 | workspace.py 169 | `_finite_common_y_limits` | replace max |
| 175 | workspace.py 210 | `_automatic_scale_warnings` | replace min |
| 208 | plot_data.py 619 | `_series_y` | increment number |

### Loss, false success or unreadable output demonstrated

| ID | File and line | Function | Change |
|---:|---|---|---|
| 13 | report.py 2163 | `export_report_images` | change Div |
| 15 | deck.py 259 | `_deck_changed` | toggle boolean |
| 26 | image_imprinter.py 314 | `_collect_picture_shapes` | increment number |
| 86 | deck.py 151 | `_export_deck_and_wait` | toggle boolean |
| 135 | report.py 2015 | `export_powerpoint_report` | toggle boolean |
| 147 | image_imprinter.py 217 | `restore_shape` | toggle boolean |
| 197 | workflow.py 28 | `write_report_recipe` | increment number |

### Check numeric meaning, scales, unit handling and identity next

| ID | File and line | Function | Change |
|---:|---|---|---|
| 39 | workspace.py 2707 | `_axis_clipping_warnings` | increment number |
| 56 | figure_capture.py 103 | `_shows_last_plot` | toggle boolean |
| 57 | workspace.py 3504 | `_format_frequency_value` | increment number |
| 59 | plot_data.py 304 | `_assert_metadata_compatible` | increment number |
| 103 | statistics.py 289 | `build_statistical_specs` | negate comparison |
| 143 | workflow.py 86 | `current_plot_report_setup` | negate comparison |
| 163 | plot_data.py 761 | `build_azimuth_specs` | change Sub |
| 178 | plot_data.py 1084 | `_common_azimuths_in_band` | increment number |
| 180 | workspace.py 3495 | `_format_frequency_value` | increment number |
| 198 | workspace.py 2090 | `_set_axis_combo` | increment number |
| 201 | workspace.py 3376 | `_physical_angle_sample_count` | negate comparison |
| 209 | report.py 728 | `_signed_degree_label` | increment number |
| 213 | report.py 723 | `_signed_degree_label` | increment number |

### Check publication, editing and recovery next

| ID | File and line | Function | Change |
|---:|---|---|---|
| 27 | deck.py 231 | `preview_deck` | toggle boolean |
| 42 | deck.py 175 | `add_plots_to_deck` | toggle boolean |
| 87 | workspace.py 2992 | `build_preview` | toggle boolean |
| 91 | report.py 2090 | `export_powerpoint_report` | toggle boolean |
| 97 | deck.py 234 | `preview_deck` | toggle boolean |
| 150 | image_imprinter.py 289 | `shape_is_picture_like` | toggle boolean |
| 151 | workspace.py 3241 | `_start_export` | toggle boolean |
| 153 | workflow.py 245 | `apply_report_setup` | negate comparison |
| 183 | image_imprinter.py 287 | `shape_is_picture_like` | toggle boolean |
| 184 | image_imprinter.py 291 | `shape_is_picture_like` | toggle boolean |
| 187 | workspace.py 135 | `_sweep_abandoned_preview_folders` | change Sub |
| 196 | workspace.py 785 | `set_dataset_catalog` | negate comparison |
| 210 | deck.py 241 | `preview_deck` | increment number |
| 225 | report.py 2112 | `_image_export_name` | change Add |
| 234 | deck.py 122 | `request_close` | toggle boolean |
| 237 | workspace.py 659 | `move_rows_to_insertion` | negate comparison |

### Axis choices, validation, notices and ranges

| ID | File and line | Function | Change |
|---:|---|---|---|
| 8 | statistics.py 51 | `_azimuth_range_text` | increment number |
| 10 | workspace.py 728 | `__init__` | increment number |
| 18 | workspace.py 2412 | `_use_data_x_bounds` | toggle boolean |
| 45 | workspace.py 263 | `_nice_tick_step` | change Sub |
| 52 | statistics.py 213 | `build_statistical_specs` | increment number |
| 68 | report.py 745 | `_default_polar_limits` | increment number |
| 75 | report.py 2147 | `export_report_images` | negate comparison |
| 76 | report.py 466 | `_normalized_slide_titles` | negate comparison |
| 77 | workspace.py 1936 | `_active_selection_notices` | toggle boolean |
| 83 | workspace.py 3501 | `_format_frequency_value` | increment number |
| 85 | workspace.py 265 | `_nice_tick_step` | replace floor |
| 88 | plot_data.py 1324 | `build_frequency_spec` | increment number |
| 96 | workspace.py 1119 | `_build_ui` | increment number |
| 107 | workspace.py 272 | `_nice_tick_step` | increment number |
| 109 | workspace.py 3110 | `_update_navigation` | increment number |
| 111 | plot_data.py 871 | `build_elevation_specs` | increment number |
| 117 | statistics.py 275 | `build_statistical_specs` | increment number |
| 122 | report.py 1056 | `render_plot_png` | increment number |
| 124 | workspace.py 2620 | `_validated_fixed_axis` | change Add |
| 128 | workspace.py 2757 | `_finalize_plots` | increment number |
| 136 | report.py 937 | `_fit_title` | toggle boolean |
| 146 | workspace.py 3025 | `_discard_preview` | toggle boolean |
| 160 | report.py 766 | `polar_degree_ticks` | increment number |
| 162 | statistics.py 209 | `build_statistical_specs` | increment number |
| 203 | workspace.py 271 | `_nice_tick_step` | increment number |
| 204 | workspace.py 2217 | `_sync_azimuth_band_axis` | negate comparison |
| 224 | workspace.py 2643 | `_axis_overrides` | negate comparison |
| 235 | statistics.py 50 | `_azimuth_range_text` | increment number |

### Office, picture handling and figure capture

| ID | File and line | Function | Change |
|---:|---|---|---|
| 3 | figure_capture.py 232 | `_same` | toggle boolean |
| 4 | powerpoint.py 11 | `load_pywin32` | increment number |
| 19 | figure_capture.py 132 | `_render` | toggle boolean |
| 28 | image_imprinter.py 331 | `selected_picture_shapes` | increment number |
| 35 | image_imprinter.py 259 | `get_ppt_app` | toggle boolean |
| 36 | report.py 93 | `scaled` | change Mult |
| 84 | report.py 963 | `_write_figure_png` | change Div |
| 92 | deck.py 195 | `add_figure_to_deck` | negate comparison |
| 98 | image_imprinter.py 325 | `_collect_picture_shapes` | increment number |
| 118 | figure_capture.py 149 | `_render` | increment number |
| 121 | powerpoint.py 29 | `load_pywin32` | increment number |
| 131 | report.py 95 | `scaled` | change Mult |
| 155 | report.py 2126 | `_check_image_export_path_lengths` | increment number |
| 170 | figure_capture.py 157 | `_render` | toggle boolean |
| 172 | image_imprinter.py 326 | `_collect_picture_shapes` | increment number |
| 200 | image_imprinter.py 250 | `_require_com` | negate comparison |
| 206 | image_imprinter.py 383 | `close` | toggle boolean |
| 218 | figure_capture.py 148 | `_render` | increment number |
| 219 | figure_capture.py 160 | `_render` | toggle boolean |
| 232 | image_imprinter.py 111 | `_shape_slide_index` | increment number |

### Appearance, layout, text and styling

| ID | File and line | Function | Change |
|---:|---|---|---|
| 2 | report.py 181 | `azimuth_3x2_geometry` | increment number |
| 9 | workspace.py 977 | `_build_ui` | increment number |
| 12 | report.py 1103 | `render_plot_png` | negate comparison |
| 40 | report.py 182 | `azimuth_3x2_geometry` | increment number |
| 41 | report.py 1138 | `render_plan_images` | increment number |
| 49 | workspace.py 1718 | `_load_series_style_controls` | toggle boolean |
| 63 | report.py 179 | `azimuth_3x2_geometry` | increment number |
| 65 | image_imprinter.py 440 | `_build_ui` | increment number |
| 80 | plot_data.py 668 | `build_azimuth_specs` | toggle boolean |
| 81 | workspace.py 1250 | `_build_ui` | increment number |
| 82 | workspace.py 1347 | `_build_ui` | increment number |
| 93 | image_imprinter.py 426 | `_build_ui` | increment number |
| 106 | workspace.py 521 | `render_slide` | toggle boolean |
| 120 | report.py 832 | `render_master_legend_png` | increment number |
| 132 | plot_data.py 1424 | `build_frequency_specs` | toggle boolean |
| 139 | workspace.py 1532 | `_axis_spin_box` | increment number |
| 140 | deck.py 64 | `_build_deck_controls` | increment number |
| 148 | image_imprinter.py 447 | `_build_ui` | increment number |
| 149 | report.py 268 | `from_values` | increment number |
| 158 | report.py 2017 | `export_powerpoint_report` | increment number |
| 167 | workspace.py 952 | `_build_ui` | increment number |
| 174 | workspace.py 961 | `_build_ui` | toggle boolean |
| 176 | workspace.py 1012 | `_build_ui` | toggle boolean |
| 181 | deck.py 51 | `_build_deck_controls` | increment number |
| 188 | report.py 170 | `azimuth_3x2_geometry` | change Mult |
| 189 | report.py 758 | `polar_degree_ticks` | increment number |
| 194 | report.py 150 | `azimuth_3x2_geometry` | increment number |
| 202 | workspace.py 1316 | `_build_ui` | increment number |
| 211 | plot_data.py 856 | `build_elevation_specs` | toggle boolean |
| 220 | workspace.py 1533 | `_axis_spin_box` | increment number |
| 228 | image_imprinter.py 400 | `__init__` | increment number |
| 231 | report.py 1540 | `_add_text` | increment number |

### Other behavior, API options and possibly equivalent edits

| ID | File and line | Function | Change |
|---:|---|---|---|
| 6 | workspace.py 3009 | `_show_plan` | increment number |
| 7 | statistics.py 190 | `build_statistical_specs` | toggle boolean |
| 20 | plot_data.py 384 | `_numeric_intersection` | increment number |
| 46 | statistics.py 247 | `build_statistical_specs` | increment number |
| 47 | plot_data.py 881 | `build_elevation_specs` | negate comparison |
| 48 | plot_data.py 683 | `build_azimuth_specs` | negate comparison |
| 67 | workflow.py 103 | `current_plot_report_setup` | toggle boolean |
| 114 | workspace.py 591 | `__init__` | toggle boolean |
| 154 | plot_data.py 470 | `_phase_capability` | negate comparison |
| 165 | report.py 707 | `_safe_asset_name` | increment number |
| 179 | statistics.py 139 | `uneven_azimuth_warnings` | toggle boolean |
| 185 | workflow.py 246 | `apply_report_setup` | toggle boolean |
| 214 | plot_data.py 507 | `get_plot_availability` | toggle boolean |
